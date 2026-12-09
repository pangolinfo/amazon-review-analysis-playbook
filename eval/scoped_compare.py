"""Compare saved owner outputs with gold_adjudicated on a fixed scope.

Extract outputs cover synthetic hard examples H01-H20. Verify outputs cover
the opinions those runs returned for H15, H16, and H20. Aspect strings are
compared as written. This module does not remap gold onto the closed taxonomy
and does not score the other rows of the annotation sheet.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from eval.metrics import multilabel_f1

EXTRACT_IDS = tuple(f"H{index:02d}" for index in range(1, 21))
VERIFY_IDS = ("H15", "H16", "H20")

OUTPUTS = (
    {
        "model": "Gemini 4 Neon",
        "label": "Gemini 4 Neon",
        "task": "extract",
        "prompt": "extract-v0.1",
        "filename": "extract-gemini-4-neon-h01-h20.json",
        "review_ids": EXTRACT_IDS,
        "full_review": True,
    },
    {
        "model": "Claude Sonnet 5.5",
        "label": "Claude Sonnet 5.5",
        "task": "extract",
        "prompt": "extract-v0.1",
        "filename": "extract-claude-sonnet-5.5-h01-h20.json",
        "review_ids": EXTRACT_IDS,
        "full_review": True,
    },
    {
        "model": "Gemini Neon",
        "label": "Gemini Neon",
        "task": "verify",
        "prompt": "verify-v0.1",
        "filename": "verify-gemini-neon-h15-h16-h20.json",
        "review_ids": VERIFY_IDS,
        "full_review": False,
    },
    {
        "model": "Claude authoritative t58",
        "label": "权威 Claude（t58）",
        "task": "verify",
        "prompt": "verify-v0.1",
        "filename": "verify-claude-authoritative-t58-h15-h16-h20.json",
        "review_ids": VERIFY_IDS,
        "full_review": False,
    },
)

COMPARE_FIELDS = (
    "aspect",
    "polarity",
    "type",
    "consequences",
    "intensity",
    "experienced",
    "confidence",
    "context",
)
SPOTLIGHTS = (
    ("H15", "快递太慢"),
    ("H16", "但一周后杯盖开始漏水，把电脑包弄湿了"),
    ("H20", "太贴心了，杯盖边缘锋利得能割手"),
)
SPOTLIGHT_FIELDS = ("aspect", "polarity", "intensity", "type", "consequences")
ASPECT_EXAMPLES = (
    ("整体/满意度", "质量/整体"),
    ("物流/时效", "服务/物流"),
    ("安全/割伤", "结构/杯盖边缘"),
)


def analysis_text(row: dict) -> str:
    title = row.get("title") or ""
    content = row.get("content") or ""
    if title:
        return f"{title}\n{content}"
    return content


def compare_saved_outputs(root: Path, rows: list[dict]) -> dict:
    by_id = _index_rows(rows)
    compared = []
    for spec in OUTPUTS:
        path = root / "eval" / "model_outputs" / spec["filename"]
        predictions = _load_results(path)
        ids = spec["review_ids"]
        if set(predictions) != set(ids):
            raise ValueError(f"{spec['filename']} reviews are {sorted(predictions)}, expected {list(ids)}")
        compared.append(_compare_one(by_id, predictions, spec, path.relative_to(root).as_posix()))
    return {
        "cohens_kappa": None,
        "cohens_kappa_note": "未计算。",
        "gold_column": "gold_adjudicated",
        "aspect_match": "exact string",
        "outputs": compared,
    }


def render_scoped_markdown(scoped: dict) -> list[str]:
    outputs = scoped["outputs"]
    lines = [
        "## 有范围的对照",
        "",
        "这一节只读仓库里的模型输出，对照 `gold_adjudicated`。",
        "抽取范围是合成难例 H01-H20。复核范围是 H15、H16、H20 里该次输出实际返回的观点。",
        "复核不是整条抽取，所以金标里没有被返回的观点不计入漏标，复核的方面集合 F1 也未计算。",
        "数字没有外推到 223 行。方面名按字符串比较，金标保持原样。",
        "`consequences` 按数组原样比较，顺序不同算不同。Cohen’s κ 未计算。",
        "",
        "输出文件：",
        "",
    ]
    for item in outputs:
        lines.append(f"- {item['label']}，{ _task_zh(item['task']) }，`{item['prompt']}`，`{item['file']}`")
    lines.extend(
        [
            "",
            "| 输出 | 证据偏移 | 跨度对齐 | aspect | polarity | type | consequences | intensity | experienced | confidence | context |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
        ]
    )
    for item in outputs:
        fields = item["fields"]
        span = item["span"]
        span_cell = f"{span['matched']}/{span['predicted_opinions']}"
        if item["task"] == "extract":
            span_cell = f"{span['matched']}/{span['gold_opinions']}"
        lines.append(
            "| "
            + " | ".join(
                [
                    f"{item['label']} {_task_zh(item['task'])}",
                    item["evidence"]["measured"],
                    span_cell,
                    fields["aspect"]["display"],
                    fields["polarity"]["display"],
                    fields["type"]["display"],
                    fields["consequences"]["display"],
                    fields["intensity"]["display"],
                    fields["experienced"]["display"],
                    fields["confidence"]["display"],
                    fields["context"]["display"],
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "抽取的跨度对齐分母是裁定金标的观点数。复核的跨度对齐分母是该次输出返回的观点数，表示这些观点能否在金标里找到同一 evidence、start、end。",
            "字段分数的分母是跨度已经对齐的观点数。",
            "",
            "混合评论的 polarity 只在抽取上计算：裁定金标同时含 positive 和 negative 的评论，统计其中跨度对齐的观点。复核未计算。",
            "",
        ]
    )
    for item in outputs:
        if item["task"] != "extract":
            continue
        mixed = item["mixed_polarity"]
        lines.append(f"- {item['label']} 抽取：{mixed['display']}")
    lines.extend(["", "H01-H20 抽取的方面集合 F1 来自 `eval/metrics.py` 的 `multilabel_f1`。每条评论的方面名做成一个集合，字符串精确匹配。四位小数。这不是上面 223 行表里的方面识别 F1，那一项仍是待测。", ""])
    for item in outputs:
        if item["aspect_set_f1"] is None:
            continue
        counts = item["aspect_set_counts"]
        lines.append(
            f"- {item['label']} 抽取：{item['aspect_set_f1_display']}"
            f"（tp {counts['tp']}，fp {counts['fp']}，fn {counts['fn']}）"
        )
    lines.extend(
        [
            "",
            "裁定金标含 `safety` 的观点里，同一跨度的模型输出也含 `safety` 的数量如下。分母只来自该次输出覆盖的评论。这不是 223 行标注表上的安全召回，那一项仍是待测。",
            "",
        ]
    )
    for item in outputs:
        safety = item["safety"]
        lines.append(f"- {item['label']} {_task_zh(item['task'])}：{safety['display']}")
    lines.extend(["", "### 方面名字符串不同", ""])
    lines.append("裁定金标里有封闭词表以外的方面名。模型输出写的是封闭词表里的名称。下表只记录字符串不同的对，没有合并同义名。")
    observed = {
        (pair["gold"], pair["predicted"])
        for item in outputs
        for pair in item["aspect_pairs"]
    }
    examples = [f"`{gold}` 对 `{predicted}`" for gold, predicted in ASPECT_EXAMPLES if (gold, predicted) in observed]
    if examples:
        lines.append("其中包括 " + "、".join(examples) + "。")
    lines.extend(["", _aspect_pair_table(outputs), ""])
    lines.extend(_spotlight_sections(outputs))
    lines.append("")
    return lines


def _compare_one(by_id: dict, predictions: dict, spec: dict, relative_file: str) -> dict:
    field_hits = {name: 0 for name in COMPARE_FIELDS}
    aligned = 0
    gold_opinions = 0
    predicted_opinions = 0
    gold_only = 0
    predicted_only = 0
    evidence_checked = 0
    evidence_failed = 0
    aspect_pairs: Counter[tuple[str, str]] = Counter()
    gold_sets: list[set[str]] = []
    predicted_sets: list[set[str]] = []
    mixed_gold: list[str] = []
    mixed_predicted: list[str] = []
    safety_gold = 0
    safety_kept = 0
    spotlights = []
    for review_id in spec["review_ids"]:
        row = by_id[review_id]
        gold = _parse_gold(row, review_id)
        predicted = predictions[review_id]["opinions"]
        _unique_spans(gold, review_id, "gold_adjudicated")
        _unique_spans(predicted, review_id, spec["filename"])
        text = analysis_text(row)
        for opinion in predicted:
            evidence_checked += 1
            if not _evidence_ok(text, opinion):
                evidence_failed += 1
        gold_map = {_span(opinion): opinion for opinion in gold}
        predicted_map = {_span(opinion): opinion for opinion in predicted}
        gold_opinions += len(gold)
        predicted_opinions += len(predicted)
        gold_only += sum(1 for key in gold_map if key not in predicted_map)
        predicted_only += sum(1 for key in predicted_map if key not in gold_map)
        if spec["full_review"]:
            gold_sets.append({opinion["aspect"] for opinion in gold})
            predicted_sets.append({opinion["aspect"] for opinion in predicted})
            polarities = {opinion["polarity"] for opinion in gold}
            mixed = "positive" in polarities and "negative" in polarities
        else:
            mixed = False
        for key, gold_opinion in gold_map.items():
            if "safety" in gold_opinion["consequences"]:
                safety_gold += 1
                matched = predicted_map.get(key)
                if matched is not None and "safety" in matched["consequences"]:
                    safety_kept += 1
        for key, gold_opinion in gold_map.items():
            predicted_opinion = predicted_map.get(key)
            if predicted_opinion is None:
                continue
            aligned += 1
            for name in COMPARE_FIELDS:
                if gold_opinion[name] == predicted_opinion[name]:
                    field_hits[name] += 1
            if gold_opinion["aspect"] != predicted_opinion["aspect"]:
                aspect_pairs[(gold_opinion["aspect"], predicted_opinion["aspect"])] += 1
            if mixed:
                mixed_gold.append(gold_opinion["polarity"])
                mixed_predicted.append(predicted_opinion["polarity"])
        for evidence_review_id, evidence in SPOTLIGHTS:
            if evidence_review_id != review_id:
                continue
            gold_opinion = _opinion_by_evidence(gold, evidence, review_id, "gold_adjudicated")
            predicted_opinion = _opinion_by_evidence(predicted, evidence, review_id, spec["filename"], required=False)
            spotlights.append(
                {
                    "reviewId": review_id,
                    "evidence": evidence,
                    "gold": {name: gold_opinion[name] for name in SPOTLIGHT_FIELDS},
                    "predicted": None
                    if predicted_opinion is None
                    else {name: predicted_opinion[name] for name in SPOTLIGHT_FIELDS},
                }
            )
    aspect_set_f1 = None
    aspect_set_counts = None
    if spec["full_review"]:
        aspect_set_f1 = multilabel_f1(gold_sets, predicted_sets)
        aspect_set_counts = _set_counts(gold_sets, predicted_sets)
    return {
        "model": spec["model"],
        "label": spec["label"],
        "task": spec["task"],
        "prompt": spec["prompt"],
        "file": relative_file,
        "reviews": list(spec["review_ids"]),
        "full_review": spec["full_review"],
        "evidence": {
            "checked": evidence_checked,
            "failed": evidence_failed,
            "measured": f"{evidence_checked - evidence_failed}/{evidence_checked}",
        },
        "span": {
            "gold_opinions": gold_opinions,
            "predicted_opinions": predicted_opinions,
            "matched": aligned,
            "gold_only": gold_only,
            "predicted_only": predicted_only,
        },
        "fields": {name: _ratio(field_hits[name], aligned) for name in COMPARE_FIELDS},
        "mixed_polarity": _ratio(
            sum(left == right for left, right in zip(mixed_gold, mixed_predicted)),
            len(mixed_gold),
        )
        if spec["full_review"]
        else None,
        "aspect_set_f1": aspect_set_f1,
        "aspect_set_f1_display": None if aspect_set_f1 is None else f"{aspect_set_f1:.4f}",
        "aspect_set_counts": aspect_set_counts,
        "safety": _ratio(safety_kept, safety_gold),
        "aspect_pairs": [
            {"gold": gold, "predicted": predicted, "count": count}
            for (gold, predicted), count in sorted(aspect_pairs.items(), key=lambda item: (-item[1], item[0]))
        ],
        "spotlights": spotlights,
    }


def _aspect_pair_table(outputs: list[dict]) -> str:
    header = ["金标 aspect", "模型 aspect"]
    header.extend(f"{item['label']} {_task_zh(item['task'])}" for item in outputs)
    rows = {}
    for index, item in enumerate(outputs):
        for pair in item["aspect_pairs"]:
            key = (pair["gold"], pair["predicted"])
            counts = rows.setdefault(key, [0] * len(outputs))
            counts[index] += pair["count"]
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join(["---"] * len(header)) + "|",
    ]
    ordered = sorted(rows, key=lambda key: (-sum(rows[key]), key))
    for key in ordered:
        cells = [key[0], key[1], *[str(count) for count in rows[key]]]
        lines.append("| " + " | ".join(cells) + " |")
    if len(lines) == 2:
        lines.append("| （无） | | | | | |")
    return "\n".join(lines)


def _spotlight_sections(outputs: list[dict]) -> list[str]:
    lines = ["### H15、H16、H20", ""]
    lines.extend(_narrate(outputs))
    lines.append("")
    for review_id, evidence in SPOTLIGHTS:
        lines.append(f"#### {review_id} 「{evidence}」")
        lines.append("")
        lines.append("| 来源 | aspect | polarity | intensity | type | consequences |")
        lines.append("|---|---|---|---|---|---|")
        gold = _spotlight(outputs[0], review_id, evidence)["gold"]
        lines.append("| gold_adjudicated | " + _field_row(gold) + " |")
        for item in outputs:
            predicted = _spotlight(item, review_id, evidence)["predicted"]
            label = f"{item['label']} {_task_zh(item['task'])}"
            if predicted is None:
                lines.append(f"| {label} | 未返回 | | | | |")
            else:
                lines.append(f"| {label} | " + _field_row(predicted) + " |")
        lines.append("")
    return lines


def _narrate(outputs: list[dict]) -> list[str]:
    gemini_verify = _output(outputs, "Gemini Neon", "verify")
    claude_verify = _output(outputs, "Claude authoritative t58", "verify")
    h15_gold = _spotlight(claude_verify, "H15", "快递太慢")["gold"]
    h15_gemini = _spotlight(gemini_verify, "H15", "快递太慢")["predicted"]
    h15_claude = _spotlight(claude_verify, "H15", "快递太慢")["predicted"]
    h16_gold = _spotlight(claude_verify, "H16", "但一周后杯盖开始漏水，把电脑包弄湿了")["gold"]
    h16_gemini = _spotlight(gemini_verify, "H16", "但一周后杯盖开始漏水，把电脑包弄湿了")["predicted"]
    h16_claude = _spotlight(claude_verify, "H16", "但一周后杯盖开始漏水，把电脑包弄湿了")["predicted"]
    h20_gold = _spotlight(claude_verify, "H20", "太贴心了，杯盖边缘锋利得能割手")["gold"]
    h20_gemini = _spotlight(gemini_verify, "H20", "太贴心了，杯盖边缘锋利得能割手")["predicted"]
    h20_claude = _spotlight(claude_verify, "H20", "太贴心了，杯盖边缘锋利得能割手")["predicted"]
    lines = [
        (
            f"H15「快递太慢」：裁定金标 consequences 为 {_show(h15_gold['consequences'])}，"
            f"intensity 为 {h15_gold['intensity']}。"
            f"权威 Claude 复核（t58）consequences 为 {_show(h15_claude['consequences'])}，"
            f"intensity 为 {h15_claude['intensity']}。"
            f"Gemini Neon 复核 consequences 为 {_show(h15_gemini['consequences'])}，"
            f"intensity 为 {h15_gemini['intensity']}。"
        ),
        "",
        (
            f"H16 漏水：裁定金标 intensity 为 {h16_gold['intensity']}。"
            f"Gemini Neon 复核 intensity 为 {h16_gemini['intensity']}，"
            f"权威 Claude 复核 intensity 为 {h16_claude['intensity']}。"
        ),
    ]
    core = ("polarity", "type", "consequences")
    if _same(h16_gold, h16_gemini, core) and _same(h16_gold, h16_claude, core):
        lines.append("")
        lines.append(
            "两份复核的 polarity、type、consequences 与裁定金标相同："
            f"{h16_gold['polarity']}，{h16_gold['type']}，{_show(h16_gold['consequences'])}。"
        )
    lines.append("")
    lines.append(
        (
            f"H20：裁定金标 aspect 为 {h20_gold['aspect']}。"
            f"Gemini Neon 复核 aspect 为 {h20_gemini['aspect']}，"
            f"权威 Claude 复核 aspect 为 {h20_claude['aspect']}。"
            f"裁定金标 polarity {h20_gold['polarity']}，type {h20_gold['type']}，"
            f"consequences {_show(h20_gold['consequences'])}，intensity {h20_gold['intensity']}。"
            f"Gemini Neon 复核 polarity {h20_gemini['polarity']}，type {h20_gemini['type']}，"
            f"consequences {_show(h20_gemini['consequences'])}，intensity {h20_gemini['intensity']}。"
            f"权威 Claude 复核 polarity {h20_claude['polarity']}，type {h20_claude['type']}，"
            f"consequences {_show(h20_claude['consequences'])}，intensity {h20_claude['intensity']}。"
        )
    )
    return lines


def _output(outputs: list[dict], model: str, task: str) -> dict:
    for item in outputs:
        if item["model"] == model and item["task"] == task:
            return item
    raise KeyError((model, task))


def _spotlight(item: dict, review_id: str, evidence: str) -> dict:
    for row in item["spotlights"]:
        if row["reviewId"] == review_id and row["evidence"] == evidence:
            return row
    raise KeyError((item["model"], review_id, evidence))


def _same(gold: dict, predicted: dict, fields: tuple[str, ...]) -> bool:
    return all(gold[name] == predicted[name] for name in fields)


def _field_row(values: dict) -> str:
    return " | ".join(_show(values[name]) for name in SPOTLIGHT_FIELDS)


def _show(value) -> str:
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _task_zh(task: str) -> str:
    if task == "extract":
        return "抽取"
    if task == "verify":
        return "复核"
    return task


def _index_rows(rows: list[dict]) -> dict:
    by_id = {}
    for row in rows:
        review_id = row["review_id"]
        if review_id in by_id:
            raise ValueError(f"duplicate review_id {review_id}")
        by_id[review_id] = row
    return by_id


def _load_results(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    by_id = {}
    for item in payload["results"]:
        review_id = item["reviewId"]
        if review_id in by_id:
            raise ValueError(f"duplicate review in {path.name}: {review_id}")
        by_id[review_id] = item
    return by_id


def _parse_gold(row: dict, review_id: str) -> list:
    parsed = json.loads(row["gold_adjudicated"])
    if not isinstance(parsed, list):
        raise ValueError(f"{review_id} gold_adjudicated is not a list")
    return parsed


def _span(opinion: dict) -> tuple:
    return (opinion["evidence"], opinion["start"], opinion["end"])


def _unique_spans(opinions: list, review_id: str, source: str) -> None:
    keys = [_span(opinion) for opinion in opinions]
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate evidence span in {source} {review_id}")


def _opinion_by_evidence(opinions: list, evidence: str, review_id: str, source: str, required: bool = True):
    found = [opinion for opinion in opinions if opinion["evidence"] == evidence]
    if not found:
        if required:
            raise ValueError(f"{source} {review_id} has no evidence {evidence}")
        return None
    if len(found) != 1:
        raise ValueError(f"{source} {review_id} has more than one {evidence}")
    return found[0]


def _evidence_ok(text: str, opinion: dict) -> bool:
    start = opinion["start"]
    end = opinion["end"]
    if not isinstance(start, int) or not isinstance(end, int):
        return False
    if start < 0 or end > len(text) or start >= end:
        return False
    return text[start:end] == opinion["evidence"]


def _ratio(matched: int, total: int) -> dict:
    display = "未计算" if total == 0 else f"{matched}/{total}"
    return {"matched": matched, "total": total, "display": display}


def _set_counts(gold_sets: list[set[str]], predicted_sets: list[set[str]]) -> dict:
    true_positive = 0
    false_positive = 0
    false_negative = 0
    for gold, predicted in zip(gold_sets, predicted_sets):
        true_positive += len(gold & predicted)
        false_positive += len(predicted - gold)
        false_negative += len(gold - predicted)
    return {"tp": true_positive, "fp": false_positive, "fn": false_negative}
