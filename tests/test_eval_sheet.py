import csv
import hashlib
import json
import zipfile
from xml.etree import ElementTree as ET

import pytest

from eval.baselines import keyword_hits, negation_leak_false_hits, stars_only
from eval.generate_annotation_sheet import GOLD_COLUMNS, REQUIRED_HARD_TYPES, build_rows, committed_gold_is_filled, main
from eval.metrics import accuracy, cohens_kappa, multilabel_f1
from eval.run_eval import evaluate, render_markdown
from playbook.paths import repo_root

ROOT = repo_root()

OWNER_SHA256 = {
    "eval/annotation_sheet.csv": "7dce1892955531621c1f23380e33a2e26614dff4b2ef1118901927bbd200c70b",
    "eval/annotation_sheet.xlsx": "64b271b5e0f39966c92b98a53be410b30206933edb93a30f4794af55122b1e77",
    "eval/model_outputs/extract-gemini-4-neon-h01-h20.json": "d169414c4fff192888b6afc9241b7fad64f82a9160c032cf04dc632897bfee48",
    "eval/model_outputs/extract-claude-sonnet-5.5-h01-h20.json": "f8837dfe7e051bd98d182a85c40c9fbb8d9fdfd2e646e7a3a903039bd875e933",
    "eval/model_outputs/verify-gemini-neon-h15-h16-h20.json": "25b907ebd292e74439788fa45156993e9753914994edca1ce84cf1d26e8195c7",
    "eval/model_outputs/verify-claude-authoritative-t58-h15-h16-h20.json": "f31782555ac3cb12badd80a629659c8812020f25495c5242c876815073426e34",
}


def test_generator_stays_blank_and_committed_gold_is_the_owner_file():
    rows = build_rows(ROOT)
    assert len(rows) >= 200
    hard = [row for row in rows if row["hard_case"] == "yes"]
    assert len(hard) > len(rows) / 2
    blob = "\n".join(row["hard_case_type"] for row in rows)
    for name in REQUIRED_HARD_TYPES:
        assert name in blob
    assert "反凍" not in blob
    assert "反讽" in blob
    assert {int(row["star"]) for row in rows} == {1, 2, 3, 4, 5}
    for row in rows:
        assert row["synthetic"] == "true"
        assert "合成数据" in row["notes"]
        for column in GOLD_COLUMNS:
            assert row[column] == ""
    committed = list(csv.DictReader((ROOT / "eval" / "annotation_sheet.csv").open(encoding="utf-8-sig", newline="")))
    assert len(committed) == 223
    assert [row["review_id"] for row in committed] == [row["review_id"] for row in rows]
    for generated, saved in zip(rows, committed):
        for column in generated:
            if column in GOLD_COLUMNS:
                continue
            assert generated[column] == saved[column]
    for row in committed:
        assert row["gold_annotator_a"].strip()
        assert row["gold_annotator_b"].strip()
        assert row["gold_adjudicated"].strip()
        json.loads(row["gold_adjudicated"])
        assert row["adjudicated_by"] == ""
        assert row["adjudication_note"].strip()
    exact = sum(1 for row in committed if row["gold_annotator_a"] == row["gold_annotator_b"])
    assert exact == 28
    assert committed_gold_is_filled(ROOT / "eval" / "annotation_sheet.csv")
    with pytest.raises(SystemExit):
        main()


def test_owner_gold_and_model_files_are_unchanged_bytes():
    for relative, digest in OWNER_SHA256.items():
        payload = (ROOT / relative).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == digest
    with zipfile.ZipFile(ROOT / "eval" / "annotation_sheet.xlsx") as workbook:
        xml_root = ET.fromstring(workbook.read("xl/workbook.xml"))
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    names = [node.attrib["name"] for node in xml_root.findall("m:sheets/m:sheet", ns)]
    assert names == ["标注表", "怎么填金标", "裁定说明"]


def test_keyword_baseline_counts_negated_leak_and_stars_are_whole_review():
    hits = keyword_hits("完全不漏水。")
    assert any(hit["aspect"] == "结构/密封" and hit["polarity"] == "negative" for hit in hits)
    assert negation_leak_false_hits("完全不漏水。")
    assert stars_only(5) == "positive"
    assert stars_only(1) == "negative"
    assert stars_only(3) == "neutral"
    mixed = keyword_hits("保温很棒，但是盖子漏水。")
    aspects = {hit["aspect"] for hit in mixed}
    assert "功能/保温" in aspects and "结构/密封" in aspects


def test_full_sheet_scores_stay_pending_and_scoped_scores_are_computed():
    assert cohens_kappa(["yes", "yes", "no", "no"], ["yes", "yes", "no", "no"]) == 1
    assert cohens_kappa(["yes", "yes", "no", "no"], ["yes", "no", "yes", "no"]) == 0
    assert multilabel_f1([{"a", "b"}], [{"b"}]) == 2 / 3
    assert accuracy(["a", "b"], ["a", "c"]) == 0.5
    result = evaluate(ROOT)
    assert result["model_calls"] == 0
    assert result["gold_columns_empty"] is False
    filled = result["counts"]["gold_filled"]
    assert filled["gold_annotator_a"] == 223
    assert filled["gold_annotator_b"] == 223
    assert filled["gold_adjudicated"] == 223
    assert filled["adjudicated_by"] == 0
    assert filled["adjudication_note"] == 223
    assert result["counts"]["annotator_exact_rows"] == 28
    assert result["counts"]["annotator_differ_rows"] == 195
    assert result["scoped_comparison"]["cohens_kappa"] is None
    for item in result["quality"]:
        if item["metric"] == "evidence found in source text":
            assert item["measured"] == "33/33"
        else:
            assert item["measured"] == "待测"
    kappa = next(item for item in result["quality"] if item["metric"] == "Cohen's kappa")
    assert "未计算" in kappa["note"]
    outputs = {(item["model"], item["task"]): item for item in result["scoped_comparison"]["outputs"]}
    for model in ("Gemini 4 Neon", "Claude Sonnet 5.5"):
        item = outputs[(model, "extract")]
        assert item["span"]["matched"] == 33
        assert item["span"]["gold_opinions"] == 33
        assert item["span"]["predicted_only"] == 0
        assert item["evidence"]["failed"] == 0
        assert item["fields"]["polarity"]["display"] == "33/33"
        assert item["aspect_set_f1"] == _aspect_f1(item["file"])
    for model in ("Gemini Neon", "Claude authoritative t58"):
        item = outputs[(model, "verify")]
        assert item["aspect_set_f1"] is None
        assert item["span"]["matched"] == 4
        assert item["span"]["predicted_only"] == 0
        assert item["evidence"]["measured"] == "4/4"
    _assert_spotlight(outputs[("Gemini Neon", "verify")], "H15", "快递太慢", ["inconvenience"], 3, "服务/物流")
    _assert_spotlight(outputs[("Claude authoritative t58", "verify")], "H15", "快递太慢", ["none"], 3, "服务/物流")
    for model in ("Gemini Neon", "Claude authoritative t58"):
        spot = _spot(outputs[(model, "verify")], "H16", "但一周后杯盖开始漏水，把电脑包弄湿了")
        assert spot["gold"]["intensity"] == 3
        assert spot["predicted"]["intensity"] == 2
        assert spot["predicted"]["polarity"] == "negative"
        assert spot["predicted"]["type"] == "defect"
        assert spot["predicted"]["consequences"] == ["functional_failure", "property_damage"]
        assert spot["gold"]["consequences"] == spot["predicted"]["consequences"]
        h20 = _spot(outputs[(model, "verify")], "H20", "太贴心了，杯盖边缘锋利得能割手")
        assert h20["gold"]["aspect"] == "安全/割伤"
        assert h20["predicted"]["aspect"] == "结构/杯盖边缘"
        assert h20["predicted"]["polarity"] == "negative"
        assert h20["predicted"]["type"] == "defect"
        assert h20["predicted"]["consequences"] == ["safety"]
        assert h20["predicted"]["intensity"] == 3
        assert h20["gold"]["intensity"] == 3
    text = (ROOT / "eval" / "results.md").read_text(encoding="utf-8")
    assert text == render_markdown(result)
    assert "待测" in text
    assert "尚未测试" not in text
    assert "金标列为空" not in text
    assert "A 223/223" in text
    assert "有范围的对照" in text
    assert "Cohen’s κ 未计算" in text


def _aspect_f1(relative: str) -> float:
    sheet = list(csv.DictReader((ROOT / "eval" / "annotation_sheet.csv").open(encoding="utf-8-sig", newline="")))
    gold = {row["review_id"]: json.loads(row["gold_adjudicated"]) for row in sheet}
    results = json.loads((ROOT / relative).read_text(encoding="utf-8"))["results"]
    gold_sets = []
    predicted_sets = []
    for item in results:
        gold_sets.append({opinion["aspect"] for opinion in gold[item["reviewId"]]})
        predicted_sets.append({opinion["aspect"] for opinion in item["opinions"]})
    return multilabel_f1(gold_sets, predicted_sets)


def _spot(item: dict, review_id: str, evidence: str) -> dict:
    return next(row for row in item["spotlights"] if row["reviewId"] == review_id and row["evidence"] == evidence)


def _assert_spotlight(item: dict, review_id: str, evidence: str, consequences: list[str], intensity: int, aspect: str) -> None:
    spot = _spot(item, review_id, evidence)
    assert spot["gold"]["consequences"] == ["inconvenience"]
    assert spot["gold"]["intensity"] == 2
    assert spot["gold"]["aspect"] == "物流/时效"
    assert spot["predicted"]["consequences"] == consequences
    assert spot["predicted"]["intensity"] == intensity
    assert spot["predicted"]["aspect"] == aspect
