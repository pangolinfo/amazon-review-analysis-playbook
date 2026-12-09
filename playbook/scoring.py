"""Mention rates and pain-point priority.

Positive mention rate and negative mention rate are separate. They are not
subtracted. Hypothetical and reported opinions stay in the data, and they are
left out of the negative mention rate and defect frequency. A pain point's S
is the highest consequence score among firsthand (experienced) opinions.
"""

from __future__ import annotations

from collections import defaultdict

from playbook.taxonomy import DEFAULT_SEVERITY, DEFAULT_WEIGHTS
from playbook.validate import check_consequences

PENDING = "待测"


def opinion_severity(consequences: list[str], table: dict[str, int] | None = None) -> int:
    error = check_consequences(consequences)
    if error:
        raise ValueError(error)
    scores = table or DEFAULT_SEVERITY
    return max(int(scores[item]) for item in consequences)


def priority_score(
    frequency_ratio: float | None,
    severity: int | None,
    competitor_share: float | None,
    ease: float | None,
    weights: dict[str, float] | None = None,
) -> float | None:
    """P = 100 × (0.4F + 0.3S/5 + 0.2G + 0.1E/5), with configurable weights.

    Returns None when F, S, G, or E was not supplied. The caller prints that
    as 待测. Missing competitor share or ease is not treated as zero.
    """

    if frequency_ratio is None or severity is None or competitor_share is None or ease is None:
        return None
    if not 0 <= competitor_share <= 1:
        raise ValueError("G must be a share between 0 and 1")
    if not 1 <= ease <= 5:
        raise ValueError("E must be from 1 to 5")
    chosen = dict(DEFAULT_WEIGHTS)
    if weights:
        missing = [key for key in DEFAULT_WEIGHTS if key not in weights]
        if missing:
            raise ValueError(f"weights missing {missing}")
        chosen = {key: float(weights[key]) for key in DEFAULT_WEIGHTS}
    return 100 * (
        chosen["F"] * frequency_ratio
        + chosen["S"] * (severity / 5)
        + chosen["G"] * competitor_share
        + chosen["E"] * (ease / 5)
    )


def _star_key(star: object) -> object:
    if type(star) is int:
        return star
    if isinstance(star, float) and star.is_integer():
        return int(star)
    return star


def review_weights(
    reviews: list[dict],
    population_star_distribution: dict | None,
) -> dict[str, float]:
    """Weight 1 per review, or reweight a star sample back to a known distribution.

    Reviews are never dropped because of their star. A distribution that omits
    a star present in the sample is an error, not a reason to invent a weight.
    """

    weights = {review["reviewId"]: 1.0 for review in reviews}
    if not population_star_distribution:
        return weights
    population = {_star_key(star): float(share) for star, share in population_star_distribution.items()}
    total_share = sum(population.values())
    if abs(total_share - 1.0) > 1e-6:
        raise ValueError("population star distribution must sum to 1")
    starred = [review for review in reviews if review.get("star") is not None]
    counts: dict[object, int] = defaultdict(int)
    for review in starred:
        counts[_star_key(review.get("star"))] += 1
    sample_size = len(starred)
    for star in counts:
        if star not in population:
            raise ValueError(f"population star distribution has no share for star {star}")
    for review in reviews:
        star = review.get("star")
        if star is None:
            continue
        key = _star_key(star)
        sample_share = counts[key] / sample_size
        weights[review["reviewId"]] = population[key] / sample_share
    return weights


def aggregate_opinions(
    reviews: list[dict],
    opinions: list[dict],
    *,
    severity_table: dict[str, int] | None = None,
    weights: dict[str, float] | None = None,
    competitor_share: dict[str, float] | None = None,
    ease: dict[str, float] | None = None,
    population_star_distribution: dict | None = None,
    min_reviews: int = 30,
) -> dict:
    """Aggregate accepted opinions.

    ``competitor_share`` maps an aspect path to G. ``ease`` maps it to E.
    An aspect without those inputs gets P = 待测.
    """

    unique_reviews = _dedupe_reviews(reviews)
    by_id = {review["reviewId"]: review for review in unique_reviews}
    review_weight = review_weights(unique_reviews, population_star_distribution)
    denominator = sum(review_weight[review["reviewId"]] for review in unique_reviews)
    table = severity_table or DEFAULT_SEVERITY
    priority_weights = weights or DEFAULT_WEIGHTS

    positive_ids: dict[str, set[str]] = defaultdict(set)
    negative_ids: dict[str, set[str]] = defaultdict(set)
    defect_ids: dict[str, set[str]] = defaultdict(set)
    firsthand: dict[str, list[dict]] = defaultdict(list)
    kept_negative: dict[str, list[dict]] = defaultdict(list)
    safety_aspects: set[str] = set()

    for opinion in opinions:
        aspect = opinion["aspect"]
        review_id = opinion["reviewId"]
        if review_id not in by_id:
            continue
        polarity = opinion["polarity"]
        experienced = opinion["experienced"]
        if "safety" in opinion.get("consequences", []):
            safety_aspects.add(aspect)
        if polarity == "positive":
            positive_ids[aspect].add(review_id)
        if polarity == "negative":
            kept_negative[aspect].append(opinion)
            if experienced == "experienced":
                negative_ids[aspect].add(review_id)
                firsthand[aspect].append(opinion)
        if opinion.get("type") == "defect" and experienced == "experienced":
            defect_ids[aspect].add(review_id)

    aspects = sorted(set(positive_ids) | set(kept_negative) | set(defect_ids) | safety_aspects)
    negative_rates = {
        aspect: _weighted_rate(negative_ids[aspect], review_weight, denominator) for aspect in aspects
    }
    max_negative = max(negative_rates.values(), default=0.0)
    insufficient = len(unique_reviews) < min_reviews

    pain_points = []
    for aspect in aspects:
        occurrence = firsthand[aspect]
        severity = None
        if occurrence:
            severity = max(opinion_severity(item["consequences"], table) for item in occurrence)
        rate = negative_rates[aspect]
        frequency_ratio = (rate / max_negative) if max_negative else 0.0
        share = None if competitor_share is None else competitor_share.get(aspect)
        ease_score = None if ease is None else ease.get(aspect)
        score = priority_score(frequency_ratio, severity, share, ease_score, priority_weights)
        pain_points.append(
            {
                "aspect": aspect,
                "positive_mention_rate": _weighted_rate(positive_ids[aspect], review_weight, denominator),
                "negative_mention_rate": rate,
                "positive_review_count": len(positive_ids[aspect]),
                "negative_review_count": len(negative_ids[aspect]),
                "defect_review_count": len(defect_ids[aspect]),
                "defect_frequency": len(defect_ids[aspect]),
                "occurrence_count": len(occurrence),
                "occurrence_review_count": len({item["reviewId"] for item in occurrence}),
                "severity_S": severity,
                "F": frequency_ratio,
                "G": share,
                "E": ease_score,
                "P": score,
                "P_display": PENDING if score is None else round(score, 4),
                "insufficient_evidence": insufficient,
                "safety_escalated": aspect in safety_aspects,
                "excluded_hypothetical_or_reported": [
                    {
                        "reviewId": item["reviewId"],
                        "evidence": item.get("evidence"),
                        "experienced": item.get("experienced"),
                    }
                    for item in kept_negative[aspect]
                    if item.get("experienced") != "experienced"
                ],
            }
        )

    pain_points.sort(key=lambda item: (-item["negative_mention_rate"], item["aspect"]))
    return {
        "review_count": len(unique_reviews),
        "denominator": denominator,
        "star_weighting": "population" if population_star_distribution else "none",
        "min_reviews_for_conclusion": min_reviews,
        "insufficient_evidence": insufficient,
        "rates_are_not_subtracted": True,
        "max_negative_mention_rate": max_negative,
        "pain_points": pain_points,
        "safety_aspects": sorted(safety_aspects),
    }


def _dedupe_reviews(reviews: list[dict]) -> list[dict]:
    seen = set()
    output = []
    for review in reviews:
        review_id = review["reviewId"]
        if review_id in seen:
            continue
        seen.add(review_id)
        output.append(review)
    return output


def _weighted_rate(review_ids: set[str], weights: dict[str, float], denominator: float) -> float:
    if denominator == 0:
        return 0.0
    return sum(weights[review_id] for review_id in review_ids) / denominator
