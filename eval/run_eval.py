"""Compare stars-only, keyword baseline, and opinion-level AI.

Metrics that need human gold labels are written as 待测 when those columns
are empty. This script does not invent scores and does not call a model.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.baselines import keyword_hits, negation_leak_false_hits, stars_only
from playbook.analysis_text import check_evidence

PENDING = "待测"


def load_sheet(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def gold_is_empty(rows: list[dict]) -> bool:
    for row in rows:
        for column in ("gold_annotator_a", "gold_annotator_b", "gold_adjudicated"):
            if (row.get(column) or "").strip():
                return False
    return True


def evidence_on_draft(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    checked = 0
    failed = 0
    failures = []
    for review in payload["reviews"]:
        for opinion in review["opinions"]:
            checked += 1
            result = check_evidence(review["text"], opinion["evidence"], opinion["start"], opinion["end"])
            if not result.ok:
                failed += 1
                failures.append({"reviewId": review["reviewId"], "reason": result.reason})
    return {
        "dataset": "eval/hard_examples_20_extractions.json",
        "scope": "draft extraction offsets, not a model test and not human gold",
        "checked": checked,
        "failed": failed,
        "measured": f"{checked - failed}/{checked}",
        "failures": failures,
    }


def evaluate(root: Path | None = None) -> dict:
    root = root or ROOT
    rows = load_sheet(root / "eval" / "annotation_sheet.csv")
    empty_gold = gold_is_empty(rows)
    star_labels = Counter()
    keyword_hit_count = 0
    negation_false_hits = 0
    example = None
    for row in rows:
        label = stars_only(row["star"])
        star_labels[label] += 1
        hits = keyword_hits(row["content"])
        keyword_hit_count += len(hits)
        false_hits = negation_leak_false_hits(row["content"])
        negation_false_hits += len(false_hits)
        if example is None and false_hits:
            example = {
                "review_id": row["review_id"],
                "content": row["content"],
                "stars_only": label,
                "keyword_hits": hits,
                "opinion_level_ai": PENDING,
            }
    draft = evidence_on_draft(root / "eval" / "hard_examples_20_extractions.json")
    pending = PENDING
    quality = [
        {
            "method": "stars only",
            "metric": "whole-review sentiment accuracy vs gold",
            "metric_zh": "相对金标的整条倾向准确率",
            "target": "—",
            "measured": pending if empty_gold else pending,
            "note": "金标列为空，未计算。" if empty_gold else "金标解析未在本运行中实现为自动分数。",
        },
        {
            "method": "keywords",
            "metric": "aspect F1 vs gold",
            "metric_zh": "方面 F1",
            "target": "≥ 0.80",
            "measured": pending,
            "note": "关键词规则只是对照基线，不做否定处理。金标列为空，未计算。",
        },
        {
            "method": "keywords",
            "metric": "polarity accuracy on mixed reviews vs gold",
            "metric_zh": "混合评论的倾向准确率",
            "target": "≥ 0.85",
            "measured": pending,
            "note": "金标列为空，未计算。",
        },
        {
            "method": "opinion-level AI",
            "metric": "evidence found in source text",
            "metric_zh": "证据可在原文中找到",
            "target": "100%",
            "measured": draft["measured"] if draft["checked"] else pending,
            "note": "只检查 20 条抽取草稿的偏移。不是模型测试，也不是人工金标。标注表上没有观点预测。",
        },
        {
            "method": "opinion-level AI",
            "metric": "live run on the annotation sheet",
            "metric_zh": "标注表上的模型运行",
            "target": "—",
            "measured": pending,
            "note": "未配置模型。提示词状态：尚未测试 / not tested。无密钥回放缓存不覆盖这张标注表。",
        },
        {
            "method": "opinion-level AI",
            "metric": "Cohen's kappa",
            "metric_zh": "人工标注一致性（Cohen’s κ）",
            "target": "≥ 0.70",
            "measured": pending,
            "note": "需要两名标注者。金标列为空，未计算。",
        },
        {
            "method": "opinion-level AI",
            "metric": "aspect F1",
            "metric_zh": "方面识别 F1",
            "target": "≥ 0.80",
            "measured": pending,
            "note": "金标列为空，未计算。",
        },
        {
            "method": "opinion-level AI",
            "metric": "polarity accuracy on mixed reviews",
            "metric_zh": "混合评论的倾向准确率",
            "target": "≥ 0.85",
            "measured": pending,
            "note": "金标列为空，未计算。",
        },
        {
            "method": "opinion-level AI",
            "metric": "safety recall",
            "metric_zh": "安全问题召回率",
            "target": "≥ 0.95",
            "measured": pending,
            "note": "金标列为空，未计算。",
        },
    ]
    # The stars row is 待测 whenever gold is empty. If gold is later filled,
    # this script still writes 待测 until a gold parser is run. Do not guess.
    for item in quality:
        if item["metric"] != "evidence found in source text":
            item["measured"] = pending
    hard = sum(1 for row in rows if row["hard_case"] == "yes")
    return {
        "gold_columns_empty": empty_gold,
        "models_tested_note": "尚未测试 / not tested",
        "model_calls": 0,
        "quality": quality,
        "draft_evidence": draft,
        "counts": {
            "sheet_rows": len(rows),
            "hard_rows": hard,
            "hard_ratio": hard / len(rows) if rows else 0,
            "gold_cells_filled": 0 if empty_gold else None,
            "stars_only_labels": dict(star_labels),
            "keyword_hit_count": keyword_hit_count,
            "keyword_negation_false_hit_count": negation_false_hits,
        },
        "worked_example": example,
    }


def render_markdown(result: dict) -> str:
    lines = [
        "# 评测结果",
        "",
        "由 `python3 eval/run_eval.py` 生成。没有调用模型。",
        "",
        "关键词规则只作为对照基线，不会处理否定。观点级方法才是本仓库的分析单位。",
        "",
        f"已测试模型：{result['models_tested_note']}",
        "",
        "需要人工金标的指标，在金标列为空时写 **待测**。下表没有编造分数。",
        "",
        "| 方法 | 指标 | 目标 | 实测 | 说明 |",
        "|---|---|---|---|---|",
    ]
    for item in result["quality"]:
        lines.append(
            f"| {item['method']} | {item['metric_zh']} | {item['target']} | {item['measured']} | {item['note']} |"
        )
    counts = result["counts"]
    lines.extend(
        [
            "",
            "## 运行计数",
            "",
            "这些是脚本实际数出来的数量，不是质量分。",
            "",
            f"- 标注表行数：{counts['sheet_rows']}",
            f"- 难例行数：{counts['hard_rows']}",
            f"- 难例占比：{counts['hard_ratio']:.4f}",
            f"- 已填写的金标单元格：{counts['gold_cells_filled']}",
            f"- 星级基线标签计数：{json.dumps(counts['stars_only_labels'], ensure_ascii=False)}",
            f"- 关键词命中条数：{counts['keyword_hit_count']}",
            f"- 关键词在“不漏 / doesn't leak”一类句子上仍命中漏水：{counts['keyword_negation_false_hit_count']}",
            f"- 观点级模型调用次数：{result['model_calls']}",
            "",
            "## 三种方法对照的一条样例",
            "",
        ]
    )
    example = result["worked_example"]
    if example is None:
        lines.append("标注表里没有否定漏水的句子，未列出样例。")
    else:
        lines.append(f"- review_id：{example['review_id']}")
        lines.append(f"- 正文：{example['content']}")
        lines.append(f"- 只看星级：{example['stars_only']}（整条一个标签，没有方面）")
        lines.append(f"- 关键词基线：{json.dumps(example['keyword_hits'], ensure_ascii=False)}")
        lines.append(f"- 观点级 AI：{example['opinion_level_ai']}")
    draft = result["draft_evidence"]
    lines.extend(
        [
            "",
            "## 草稿偏移检查",
            "",
            f"数据集：{draft['dataset']}",
            f"范围：{draft['scope']}",
            f"通过/检查：{draft['measured']}",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    result = evaluate(ROOT)
    markdown = render_markdown(result)
    (ROOT / "eval" / "results.md").write_text(markdown, encoding="utf-8")
    (ROOT / "eval" / "results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(markdown)


if __name__ == "__main__":
    main()
