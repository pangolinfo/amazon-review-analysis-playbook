"""Compare stars-only, keyword baseline, and opinion-level AI.

Scores that need gold for the whole annotation sheet stay 待测. This script
does not parse that sheet into those scores and does not call a model.
Saved owner outputs are compared only on H01-H20 and on the three verify
reviews. That section is labeled with its scope.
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
from eval.scoped_compare import compare_saved_outputs, render_scoped_markdown
from playbook.analysis_text import check_evidence
from playbook.llm import models_tested_note

PENDING = "待测"
GOLD_COLUMNS = ("gold_annotator_a", "gold_annotator_b", "gold_adjudicated")


def load_sheet(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def gold_is_empty(rows: list[dict]) -> bool:
    for row in rows:
        for column in GOLD_COLUMNS:
            if (row.get(column) or "").strip():
                return False
    return True


def gold_fill_counts(rows: list[dict]) -> dict:
    columns = (*GOLD_COLUMNS, "adjudicated_by", "adjudication_note")
    return {
        column: sum(1 for row in rows if (row.get(column) or "").strip())
        for column in columns
    }


def annotator_string_counts(rows: list[dict]) -> dict:
    exact = 0
    differ = 0
    for row in rows:
        left = row.get("gold_annotator_a") or ""
        right = row.get("gold_annotator_b") or ""
        if not left.strip() and not right.strip():
            continue
        if left == right:
            exact += 1
        else:
            differ += 1
    return {"exact_rows": exact, "differ_rows": differ}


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


def _pending_note(empty_gold: bool) -> str:
    if empty_gold:
        return "金标列为空，未计算。"
    return "金标已填写。本脚本不把整张标注表解析成自动质量分，也没有覆盖全部行的模型预测，未计算。"


def evaluate(root: Path | None = None) -> dict:
    root = root or ROOT
    rows = load_sheet(root / "eval" / "annotation_sheet.csv")
    empty_gold = gold_is_empty(rows)
    filled = gold_fill_counts(rows)
    agreement = annotator_string_counts(rows)
    pending_note = _pending_note(empty_gold)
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
    scoped = compare_saved_outputs(root, rows) if not empty_gold else None
    prompt_status = models_tested_note()
    sheet_rows = len(rows)
    quality = [
        {
            "method": "stars only",
            "metric": "whole-review sentiment accuracy vs gold",
            "metric_zh": "相对金标的整条倾向准确率",
            "target": "—",
            "measured": PENDING,
            "note": pending_note,
        },
        {
            "method": "keywords",
            "metric": "aspect F1 vs gold",
            "metric_zh": "方面 F1",
            "target": "≥ 0.80",
            "measured": PENDING,
            "note": "关键词规则只是对照基线，不做否定处理。" + pending_note,
        },
        {
            "method": "keywords",
            "metric": "polarity accuracy on mixed reviews vs gold",
            "metric_zh": "混合评论的倾向准确率",
            "target": "≥ 0.85",
            "measured": PENDING,
            "note": pending_note,
        },
        {
            "method": "opinion-level AI",
            "metric": "evidence found in source text",
            "metric_zh": "证据可在原文中找到",
            "target": "100%",
            "measured": draft["measured"] if draft["checked"] else PENDING,
            "note": (
                "只检查抽取草稿的偏移。不是委托方的模型运行，也不是人工金标。"
                f"这张 {sheet_rows} 行标注表没有模型预测列。"
            ),
        },
        {
            "method": "opinion-level AI",
            "metric": "live run on the annotation sheet",
            "metric_zh": "标注表上的模型运行",
            "target": "—",
            "measured": PENDING,
            "note": (
                f"这张 {sheet_rows} 行标注表没有覆盖全部行的模型预测。"
                "extract-v0.1 的委托方运行只覆盖 H01-H20，verify-v0.1 只覆盖 H15、H16、H20。"
                "无密钥回放缓存不覆盖这张标注表。"
            ),
        },
        {
            "method": "opinion-level AI",
            "metric": "Cohen's kappa",
            "metric_zh": "人工标注一致性（Cohen’s κ）",
            "target": "≥ 0.70",
            "measured": PENDING,
            "note": (
                "金标列为空，未计算。"
                if empty_gold
                else "A 与 B 都已填写。Cohen’s κ 未计算。运行计数里的逐字相同行数不是 κ。"
            ),
        },
        {
            "method": "opinion-level AI",
            "metric": "aspect F1",
            "metric_zh": "方面识别 F1",
            "target": "≥ 0.80",
            "measured": PENDING,
            "note": pending_note,
        },
        {
            "method": "opinion-level AI",
            "metric": "polarity accuracy on mixed reviews",
            "metric_zh": "混合评论的倾向准确率",
            "target": "≥ 0.85",
            "measured": PENDING,
            "note": pending_note,
        },
        {
            "method": "opinion-level AI",
            "metric": "safety recall",
            "metric_zh": "安全问题召回率",
            "target": "≥ 0.95",
            "measured": PENDING,
            "note": pending_note,
        },
    ]
    # Full-sheet gold metrics stay 待测. The script has no parser that turns
    # the 223-row sheet into those scores. Scoped numbers live under
    # scoped_comparison and are not copied into this table.
    for item in quality:
        if item["metric"] != "evidence found in source text":
            item["measured"] = PENDING
    hard = sum(1 for row in rows if row["hard_case"] == "yes")
    return {
        "gold_columns_empty": empty_gold,
        "models_tested_note": prompt_status,
        "model_calls": 0,
        "quality": quality,
        "draft_evidence": draft,
        "scoped_comparison": scoped,
        "counts": {
            "sheet_rows": sheet_rows,
            "hard_rows": hard,
            "hard_ratio": hard / sheet_rows if rows else 0,
            "gold_cells_filled": sum(filled[column] for column in GOLD_COLUMNS),
            "gold_filled": filled,
            "annotator_exact_rows": agreement["exact_rows"],
            "annotator_differ_rows": agreement["differ_rows"],
            "stars_only_labels": dict(star_labels),
            "keyword_hit_count": keyword_hit_count,
            "keyword_negation_false_hit_count": negation_false_hits,
        },
        "worked_example": example,
    }


def render_markdown(result: dict) -> str:
    counts = result["counts"]
    if result["gold_columns_empty"]:
        intro = "需要人工金标的指标，在金标列为空时写 **待测**。下表没有编造分数。"
    else:
        intro = (
            "整张标注表上依赖金标的质量分仍写 **待测**。"
            f"金标已填写（A {counts['gold_filled']['gold_annotator_a']}/{counts['sheet_rows']}，"
            f"B {counts['gold_filled']['gold_annotator_b']}/{counts['sheet_rows']}，"
            f"裁定 {counts['gold_filled']['gold_adjudicated']}/{counts['sheet_rows']}）。"
            "本脚本不把整张表解析成这些分数，也没有覆盖全部行的模型预测。"
            "下表没有编造这些分数。"
            "H01-H20 的抽取和 H15、H16、H20 的复核写在后面的有范围对照里。"
        )
    lines = [
        "# 评测结果",
        "",
        "由 `python3 eval/run_eval.py` 生成。本脚本没有调用模型。委托方事先跑过的输出在 `eval/model_outputs/`。",
        "",
        "关键词规则只作为对照基线，不会处理否定。观点级方法才是本仓库的分析单位。",
        "",
        f"已测试模型：{result['models_tested_note']}",
        "",
        intro,
        "",
        "| 方法 | 指标 | 目标 | 实测 | 说明 |",
        "|---|---|---|---|---|",
    ]
    for item in result["quality"]:
        lines.append(
            f"| {item['method']} | {item['metric_zh']} | {item['target']} | {item['measured']} | {item['note']} |"
        )
    filled = counts["gold_filled"]
    lines.extend(
        [
            "",
            "## 运行计数",
            "",
            "这些是脚本实际数出来的数量，不是整张标注表上的质量分。",
            "",
            f"- 标注表行数：{counts['sheet_rows']}",
            f"- 难例行数：{counts['hard_rows']}",
            f"- 难例占比：{counts['hard_ratio']:.4f}",
            (
                f"- 已填写的金标单元格：{counts['gold_cells_filled']}"
                f"（A {filled['gold_annotator_a']}/{counts['sheet_rows']}，"
                f"B {filled['gold_annotator_b']}/{counts['sheet_rows']}，"
                f"裁定 {filled['gold_adjudicated']}/{counts['sheet_rows']}）"
            ),
            f"- adjudicated_by 非空：{filled['adjudicated_by']}/{counts['sheet_rows']}",
            f"- adjudication_note 非空：{filled['adjudication_note']}/{counts['sheet_rows']}",
            (
                f"- A 与 B 单元格逐字相同：{counts['annotator_exact_rows']} 行；"
                f"不同：{counts['annotator_differ_rows']} 行。这是单元格字符串是否相同，不是 Cohen’s κ。"
            ),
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
    if result["scoped_comparison"] is not None:
        lines.extend(render_scoped_markdown(result["scoped_comparison"]))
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
