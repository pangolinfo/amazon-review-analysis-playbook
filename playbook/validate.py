"""Schema checks for reviews and opinion units.

``none`` cannot share ``consequences`` with any other value. ``type`` is
required. Context keys are exactly the five names in the schema; a missing
key is an error and is not filled in by guessing.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from playbook.analysis_text import EvidenceCheck, check_evidence
from playbook.paths import schema_dir

CONSEQUENCE_VALUES = (
    "none",
    "inconvenience",
    "functional_failure",
    "return",
    "property_damage",
    "safety",
)

CONTEXT_KEYS = (
    "scenario",
    "usageDuration",
    "variant",
    "condition",
    "comparisonTarget",
)


def check_consequences(values: object) -> str | None:
    """Return an error string, or None when the array is allowed.

    ``none`` must be the only item when it appears. ``property_damage`` is a
    normal consequence and may sit beside other non-none values.
    """

    if not isinstance(values, list) or isinstance(values, str):
        return "consequences must be an array"
    if len(values) == 0:
        return "consequences must contain at least one value"
    if len(values) != len(set(values)):
        return "consequences values must be unique"
    unknown = [item for item in values if item not in CONSEQUENCE_VALUES]
    if unknown:
        return "consequences contains a value outside the enum"
    if "none" in values and len(values) > 1:
        return "none cannot coexist with other consequences"
    return None


@lru_cache(maxsize=1)
def opinion_validator() -> Draft202012Validator:
    schema = json.loads((schema_dir() / "opinion_unit.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


@lru_cache(maxsize=1)
def review_validator() -> Draft202012Validator:
    schema = json.loads((schema_dir() / "review.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


def _schema_errors(validator: Draft202012Validator, instance: object) -> list[str]:
    errors = []
    for error in sorted(validator.iter_errors(instance), key=_error_path):
        path = "/".join(str(part) for part in error.absolute_path)
        prefix = f"{path}: " if path else ""
        errors.append(prefix + error.message)
    return errors


def _error_path(error: ValidationError) -> tuple:
    return tuple(str(part) for part in error.absolute_path)


def validate_review(review: object) -> list[str]:
    if not isinstance(review, dict):
        return ["review must be an object"]
    return _schema_errors(review_validator(), review)


def validate_opinion(opinion: object, analysis_text: str) -> list[str]:
    """Validate schema, the none-exclusion rule, and evidence offsets."""

    if not isinstance(opinion, dict):
        return ["opinion must be an object"]
    errors = _schema_errors(opinion_validator(), opinion)
    consequence_error = check_consequences(opinion.get("consequences"))
    if consequence_error and consequence_error not in " ".join(errors):
        # Keep the explicit rule even if a schema message already covers it.
        if not any("none" in item and "consequences" in item for item in errors):
            if consequence_error not in errors:
                errors.append(consequence_error)
    context = opinion.get("context")
    if isinstance(context, dict) and set(context.keys()) != set(CONTEXT_KEYS):
        errors.append(
            "context keys must be exactly scenario, usageDuration, variant, condition, comparisonTarget"
        )
    evidence_check: EvidenceCheck = check_evidence(
        analysis_text,
        opinion.get("evidence", ""),
        opinion.get("start"),
        opinion.get("end"),
    )
    if not evidence_check.ok:
        errors.append(evidence_check.reason)
    return errors


def load_schema_text(name: str) -> str:
    path = Path(schema_dir() / name)
    return path.read_text(encoding="utf-8")
