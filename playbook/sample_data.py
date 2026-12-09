"""Build the bundled sample CSV and the replay cache.

The 20 hard-example opinions are copied from the owner's draft file and are
not relabeled. The English README example is aligned by hand to that same
table. Neither set is a live model run, and neither is a human gold label.
Owner-run model outputs are stored under eval/model_outputs/.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from playbook.analysis_text import find_span
from playbook.paths import repo_root

ENGLISH_TEXT = (
    "Keeps drinks hot all day. Love the color. "
    "But after a week the lid leaked and soaked my laptop bag."
)
ENGLISH_ID = "README-EN-01"
CACHE_LABEL = (
    "REPLAY / 回放. Cached draft extractions for the bundled sample. "
    "Not a live model call. This cache is not the owner-run Gemini 4 Neon "
    "or Claude Sonnet 5.5 output."
)


def empty_context(**overrides) -> dict:
    context = {
        "scenario": None,
        "usageDuration": None,
        "variant": None,
        "condition": None,
        "comparisonTarget": None,
    }
    context.update(overrides)
    return context


def _english_opinions() -> list[dict]:
    spans = [
        (
            "Keeps drinks hot all day",
            "功能/保温",
            "positive",
            3,
            "advantage",
            ["none"],
            empty_context(),
        ),
        (
            "Love the color",
            "外观/颜色",
            "positive",
            2,
            "advantage",
            ["none"],
            empty_context(),
        ),
        (
            "But after a week the lid leaked and soaked my laptop bag.",
            "结构/密封",
            "negative",
            2,
            "defect",
            ["functional_failure", "property_damage"],
            empty_context(usageDuration="after a week"),
        ),
    ]
    opinions = []
    for evidence, aspect, polarity, intensity, kind, consequences, context in spans:
        start, end = find_span(ENGLISH_TEXT, evidence)
        opinions.append(
            {
                "reviewId": ENGLISH_ID,
                "evidence": evidence,
                "start": start,
                "end": end,
                "aspect": aspect,
                "polarity": polarity,
                "intensity": intensity,
                "type": kind,
                "consequences": consequences,
                "context": context,
                "experienced": "experienced",
                "confidence": "high",
            }
        )
    return opinions


def build_replay_payload(root: Path | None = None) -> dict:
    root = root or repo_root()
    draft = json.loads((root / "eval" / "hard_examples_20_extractions.json").read_text(encoding="utf-8"))
    entries = []
    for review in draft["reviews"]:
        entries.append(
            {
                "reviewId": review["reviewId"],
                "analysis_text": review["text"],
                "source": "eval/hard_examples_20_extractions.json",
                "synthetic": True,
                "gold": False,
                "model": None,
                "prompt_version": "extract-v0.1",
                "opinions": review["opinions"],
            }
        )
    entries.append(
        {
            "reviewId": ENGLISH_ID,
            "analysis_text": ENGLISH_TEXT,
            "source": "README.md example, hand-aligned to the published table",
            "synthetic": True,
            "gold": False,
            "model": None,
            "prompt_version": "extract-v0.1",
            "opinions": _english_opinions(),
        }
    )
    return {
        "kind": "replay",
        "label": CACHE_LABEL,
        "models_tested": [],
        "models_tested_note": (
            "This replay cache is not a model run. "
            "extract-v0.1 was run by the owner on H01-H20 with Gemini 4 Neon and Claude Sonnet 5.5. "
            "verify-v0.1 was run on H15, H16, and H20. "
            "Those outputs are stored under eval/model_outputs/ and are not this cache."
        ),
        "prompt_version": "extract-v0.1",
        "model": None,
        "token_usage": None,
        "token_usage_note": "未记录 / not recorded",
        "entries": entries,
    }


def sample_reviews(payload: dict | None = None, root: Path | None = None) -> list[dict]:
    root = root or repo_root()
    payload = payload or build_replay_payload(root)
    draft = {
        entry["reviewId"]: entry
        for entry in payload["entries"]
    }
    hard = json.loads((root / "eval" / "hard_examples_20_extractions.json").read_text(encoding="utf-8"))
    stars = {review["reviewId"]: review["star"] for review in hard["reviews"]}
    stars[ENGLISH_ID] = 4
    rows = []
    for review_id, entry in draft.items():
        rows.append(
            {
                "platform": "synthetic",
                "productId": "synthetic-tumbler-001",
                "reviewId": review_id,
                "star": stars[review_id],
                "date": "2024-01-01",
                "title": "",
                "content": entry["analysis_text"],
                "purchased": "",
                "variant": "",
            }
        )
    return rows


def write_sample_files(root: Path | None = None) -> None:
    root = root or repo_root()
    payload = build_replay_payload(root)
    cache_path = root / "samples" / "replay_cache.json"
    csv_path = root / "samples" / "reviews.csv"
    cache_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rows = sample_reviews(payload, root)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "platform",
                "productId",
                "reviewId",
                "star",
                "date",
                "title",
                "content",
                "purchased",
                "variant",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
