import csv
from pathlib import Path

from eval.baselines import keyword_hits, negation_leak_false_hits, stars_only
from eval.generate_annotation_sheet import GOLD_COLUMNS, REQUIRED_HARD_TYPES, build_rows
from eval.metrics import accuracy, cohens_kappa, multilabel_f1
from eval.run_eval import evaluate
from playbook.paths import repo_root

ROOT = repo_root()


def test_annotation_sheet_covers_hard_cases_and_leaves_gold_blank():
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
    committed = list(csv.DictReader((ROOT / "eval" / "annotation_sheet.csv").open(encoding="utf-8-sig")))
    assert [row["review_id"] for row in committed] == [row["review_id"] for row in rows]
    assert all(row["gold_annotator_a"] == "" and row["gold_annotator_b"] == "" for row in committed)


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


def test_metrics_are_real_and_sheet_results_stay_pending():
    assert cohens_kappa(["yes", "yes", "no", "no"], ["yes", "yes", "no", "no"]) == 1
    assert cohens_kappa(["yes", "yes", "no", "no"], ["yes", "no", "yes", "no"]) == 0
    assert multilabel_f1([{"a", "b"}], [{"b"}]) == 2 / 3
    assert accuracy(["a", "b"], ["a", "c"]) == 0.5
    result = evaluate(ROOT)
    assert result["model_calls"] == 0
    assert result["gold_columns_empty"] is True
    for item in result["quality"]:
        if item["metric"] == "evidence found in source text":
            assert item["measured"] != "待测"
            assert item["measured"].endswith(f"/{result['draft_evidence']['checked']}")
            assert result["draft_evidence"]["failed"] == 0
        else:
            assert item["measured"] == "待测"
    text = (ROOT / "eval" / "results.md").read_text(encoding="utf-8")
    assert "待测" in text
    assert "尚未测试 / not tested" in text
