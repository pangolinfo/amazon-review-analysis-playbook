import pytest

from playbook.sample_data import empty_context
from playbook.scoring import aggregate_opinions, opinion_severity, priority_score
from playbook.taxonomy import DEFAULT_SEVERITY, load_taxonomy
from tests.helpers import opinion, review


def test_hypothetical_and_reported_are_excluded_and_rates_are_not_subtracted():
    reviews = [review(f"R{i}", "占位", star=star) for i, star in enumerate([5, 1, 4, 3, 2], start=1)]
    def make(review_id, **extra):
        item = opinion("占位", "占位", reviewId=review_id, **extra)
        return item

    opinions = [
        make("R1", polarity="negative", experienced="experienced", type="defect", consequences=["functional_failure"]),
        make("R1", polarity="negative", experienced="experienced", type="defect", consequences=["functional_failure"]),
        make("R1", polarity="positive", experienced="experienced", type="advantage", consequences=["none"]),
        make("R2", polarity="negative", experienced="hypothetical", type="other", consequences=["safety"]),
        make("R3", polarity="negative", experienced="reported", type="defect", consequences=["functional_failure"]),
        make("R4", polarity="negative", experienced="experienced", type="defect", consequences=["inconvenience"]),
        make("R5", aspect="预期/描述", polarity="negative", experienced="experienced", type="expectation_mismatch", consequences=["inconvenience"]),
    ]
    result = aggregate_opinions(reviews, opinions, min_reviews=1)
    seal = next(item for item in result["pain_points"] if item["aspect"] == "结构/密封")
    assert seal["negative_review_count"] == 2
    assert seal["positive_review_count"] == 1
    assert seal["positive_mention_rate"] == pytest.approx(1 / 5)
    assert seal["negative_mention_rate"] == pytest.approx(2 / 5)
    assert seal["defect_review_count"] == 2
    assert seal["severity_S"] == 3
    assert seal["occurrence_count"] == 3
    assert seal["occurrence_review_count"] == 2
    assert seal["P_display"] == "待测"
    assert seal["safety_escalated"] is True
    assert {item["reviewId"] for item in seal["excluded_hypothetical_or_reported"]} == {"R2", "R3"}
    assert "net" not in seal
    assert result["rates_are_not_subtracted"] is True
    assert result["review_count"] == 5
    mismatch = next(item for item in result["pain_points"] if item["aspect"] == "预期/描述")
    assert mismatch["negative_review_count"] == 1
    assert mismatch["defect_review_count"] == 0


def test_priority_formula_and_missing_inputs():
    assert priority_score(1, 5, 1, 5) == pytest.approx(100)
    assert priority_score(1, 3, 1, 5) == pytest.approx(88)
    assert priority_score(0.5, 4, 0, 1) == pytest.approx(46)
    assert priority_score(1, 3, None, 5) is None
    assert priority_score(1, None, 1, 5) is None
    assert priority_score(1, 3, 1, 5, {"F": 1, "S": 0, "G": 0, "E": 0}) == pytest.approx(100)


def test_severity_table_is_configurable_and_none_is_exclusive():
    assert opinion_severity(["none"]) == 1
    assert opinion_severity(["functional_failure", "property_damage"]) == 4
    assert opinion_severity(["safety", "return"]) == 5
    custom = dict(DEFAULT_SEVERITY)
    custom["property_damage"] = 2
    assert opinion_severity(["property_damage"], custom) == 2
    with pytest.raises(ValueError):
        opinion_severity(["none", "safety"])


def test_all_stars_can_be_reweighted_without_dropping_any():
    reviews = [
        review("A", "占位", star=5),
        review("B", "占位", star=1),
        review("C", "占位", star=1),
        review("D", "占位", star=1),
    ]
    opinions = [
        opinion("占位", "占位", reviewId="A", polarity="negative"),
        opinion("占位", "占位", reviewId="B", polarity="negative"),
    ]
    population = {5: 0.5, 1: 0.5}
    result = aggregate_opinions(
        reviews,
        opinions,
        population_star_distribution=population,
        min_reviews=1,
        competitor_share={"结构/密封": 0},
        ease={"结构/密封": 1},
    )
    seal = result["pain_points"][0]
    assert seal["negative_mention_rate"] == pytest.approx(2 / 3)
    assert result["star_weighting"] == "population"
    assert result["review_count"] == 4


def test_taxonomy_file_uses_readme_severity_defaults():
    taxonomy = load_taxonomy()
    assert taxonomy.severity_table("drinkware_tumbler") == DEFAULT_SEVERITY
    assert taxonomy.priority_weights("drinkware_tumbler") == {"F": 0.4, "S": 0.3, "G": 0.2, "E": 0.1}
    assert taxonomy.canonical("结构/密封", "drinkware_tumbler") == "结构/密封"
    assert taxonomy.canonical("function.insulation", "drinkware_tumbler") == "功能/保温"
    assert taxonomy.canonical("保温", "drinkware_tumbler") is None
    assert taxonomy.canonical("未知/飞碟", "drinkware_tumbler") is None


def test_context_helper_keeps_nulls():
    assert empty_context()["scenario"] is None
    assert set(empty_context()) == {
        "scenario",
        "usageDuration",
        "variant",
        "condition",
        "comparisonTarget",
    }
