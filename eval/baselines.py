"""Comparison baselines.

Stars-only labels the whole review from the star. Keyword rules are a naive
substring count and do not handle negation. Neither baseline is the
opinion-level method.
"""

from __future__ import annotations

# Substring markers. "不漏水" contains "漏" and is counted as a leak on purpose.
LEAK_MARKERS = ("漏", "leak", "leaks", "leaked", "leaking")
INSULATION_MARKERS = ("保温", "保冷", "insulation")
WEIGHT_MARKERS = ("重", "heavy")
ODOR_MARKERS = ("味", "smell", "odor")
LOGISTICS_MARKERS = ("快递", "物流", "shipping", "delivery")


def stars_only(star) -> str:
    """One label for the whole review. No aspects."""

    if star is None or star == "":
        return "unknown"
    value = float(star)
    if value >= 4:
        return "positive"
    if value <= 2:
        return "negative"
    return "neutral"


def keyword_hits(text: str) -> list[dict]:
    """Naive keyword hits. Negation is not handled."""

    lowered = text.lower()
    hits = []
    for marker in LEAK_MARKERS:
        if marker.lower() in lowered:
            hits.append(
                {
                    "aspect": "结构/密封",
                    "polarity": "negative",
                    "keyword": marker,
                    "negation_handled": False,
                }
            )
    for marker in INSULATION_MARKERS:
        if marker.lower() in lowered:
            hits.append(
                {
                    "aspect": "功能/保温",
                    "polarity": "positive",
                    "keyword": marker,
                    "negation_handled": False,
                }
            )
    for marker in WEIGHT_MARKERS:
        if marker.lower() in lowered:
            hits.append(
                {
                    "aspect": "便携/重量",
                    "polarity": "negative",
                    "keyword": marker,
                    "negation_handled": False,
                }
            )
    for marker in ODOR_MARKERS:
        if marker.lower() in lowered:
            hits.append(
                {
                    "aspect": "材质/气味",
                    "polarity": "negative",
                    "keyword": marker,
                    "negation_handled": False,
                }
            )
    for marker in LOGISTICS_MARKERS:
        if marker.lower() in lowered:
            hits.append(
                {
                    "aspect": "服务/物流",
                    "polarity": "negative",
                    "keyword": marker,
                    "negation_handled": False,
                }
            )
    return hits


def negation_leak_false_hits(text: str) -> list[dict]:
    """Leak hits on text that also has a negation pattern. Diagnostic, not a score."""

    lowered = text.lower()
    negated = any(
        pattern in lowered
        for pattern in ("不漏", "没漏", "不会漏", "并不漏", "doesn't leak", "does not leak", "never leaks")
    )
    if not negated:
        return []
    return [hit for hit in keyword_hits(text) if hit["aspect"] == "结构/密封"]
