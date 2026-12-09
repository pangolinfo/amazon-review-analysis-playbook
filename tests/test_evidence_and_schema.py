import json

from playbook.analysis_text import build_analysis_text, check_evidence
from playbook.paths import repo_root
from playbook.validate import check_consequences, validate_opinion

ROOT = repo_root()


def test_offsets_are_end_exclusive_code_points():
    text = "abcd"
    assert check_evidence(text, "bc", 1, 3).ok
    assert not check_evidence(text, "bcd", 1, 3).ok
    assert not check_evidence(text, "bc", 1, 4).ok
    assert not check_evidence(text, "bc", -1, 2).ok


def test_bool_offsets_are_rejected():
    result = check_evidence("abcd", "a", True, 1)
    assert not result.ok


def test_emoji_uses_code_points_not_utf8_bytes():
    text = "A😀B"
    assert len(text.encode("utf-8")) == 6
    assert check_evidence(text, "😀", 1, 2).ok
    assert not check_evidence(text, "😀", 1, 5).ok


def test_combining_mark_is_its_own_code_point():
    text = "e\u0301x"
    assert len(text) == 3
    assert check_evidence(text, "e\u0301", 0, 2).ok
    assert not check_evidence(text, "é", 0, 1).ok


def test_evidence_must_be_the_slice_not_a_rewrite():
    text = "完全不漏水。"
    assert not check_evidence(text, "漏水", 2, 4).ok
    assert check_evidence(text, "完全不漏水", 0, 5).ok


def test_analysis_text_joins_title_with_newline():
    text = build_analysis_text("标题", "正文")
    assert text == "标题\n正文"
    assert check_evidence(text, "正文", 3, 5).ok
    assert build_analysis_text(None, "正文") == "正文"
    assert build_analysis_text("", "正文") == "正文"


def test_hard_example_offsets_match_source_text():
    payload = json.loads((ROOT / "eval" / "hard_examples_20_extractions.json").read_text(encoding="utf-8"))
    checked = 0
    for review in payload["reviews"]:
        for opinion in review["opinions"]:
            checked += 1
            result = check_evidence(review["text"], opinion["evidence"], opinion["start"], opinion["end"])
            assert result.ok, (review["reviewId"], result.reason)
    assert checked == 33


def test_owner_confirmation_h13_h14_h19_stay_other():
    payload = json.loads((ROOT / "eval" / "hard_examples_20_extractions.json").read_text(encoding="utf-8"))
    by_id = {review["reviewId"]: review for review in payload["reviews"]}
    for review_id in ("H13", "H14", "H19"):
        hypothetical = [item for item in by_id[review_id]["opinions"] if item["experienced"] == "hypothetical"]
        assert hypothetical
        assert all(item["type"] == "other" for item in hypothetical)
    firsthand = [item for item in by_id["H19"]["opinions"] if item["experienced"] == "experienced"]
    assert firsthand[0]["type"] == "advantage"
    assert "defect" not in {item["type"] for item in by_id["H13"]["opinions"]}


def test_none_cannot_coexist_with_other_consequences():
    assert check_consequences(["none"]) is None
    assert check_consequences(["functional_failure", "property_damage"]) is None
    assert check_consequences(["none", "safety"]) == "none cannot coexist with other consequences"
    assert check_consequences([]) is not None
    assert check_consequences(["none", "none"]) is not None


def test_schema_rejects_none_plus_another_value():
    text = "杯盖割手。"
    bad = {
        "reviewId": "S",
        "evidence": "杯盖割手",
        "start": 0,
        "end": 4,
        "aspect": "结构/杯盖边缘",
        "polarity": "negative",
        "intensity": 3,
        "type": "defect",
        "consequences": ["none", "safety"],
        "context": {
            "scenario": None,
            "usageDuration": None,
            "variant": None,
            "condition": None,
            "comparisonTarget": None,
        },
        "experienced": "experienced",
        "confidence": "high",
    }
    errors = validate_opinion(bad, text)
    assert errors
    assert any("none" in error for error in errors)


def test_missing_context_key_is_not_inferred():
    text = "完全不漏水。"
    opinion = {
        "reviewId": "S",
        "evidence": "完全不漏水",
        "start": 0,
        "end": 5,
        "aspect": "结构/密封",
        "polarity": "positive",
        "intensity": 2,
        "type": "advantage",
        "consequences": ["none"],
        "context": {
            "usageDuration": None,
            "variant": None,
            "condition": None,
            "comparisonTarget": None,
        },
        "experienced": "experienced",
        "confidence": "high",
    }
    errors = validate_opinion(opinion, text)
    assert any("scenario" in error for error in errors)
