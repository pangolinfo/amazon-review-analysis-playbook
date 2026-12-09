"""Closed aspect vocabulary.

Generic aspects plus one category layer are the allow-list for a run.
An aspect that is not on that list is a pending proposal. Nothing in this
module writes it back into the taxonomy file.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

DEFAULT_SEVERITY = {
    "none": 1,
    "inconvenience": 2,
    "functional_failure": 3,
    "return": 4,
    "property_damage": 4,
    "safety": 5,
}

DEFAULT_WEIGHTS = {"F": 0.4, "S": 0.3, "G": 0.2, "E": 0.1}


@dataclass(frozen=True)
class Aspect:
    id: str
    path: str
    layer: str


class Taxonomy:
    def __init__(self, data: dict, source_path: Path | None = None):
        if not data.get("closed_vocabulary", False):
            raise ValueError("taxonomy must set closed_vocabulary: true")
        self.data = data
        self.source_path = source_path
        self.generic = _read_aspects(data.get("generic") or {}, "generic")
        self.categories = {
            name: _read_aspects(body or {}, name)
            for name, body in (data.get("categories") or {}).items()
        }

    def aspects_for(self, category: str) -> tuple[Aspect, ...]:
        if category not in self.categories:
            known = ", ".join(sorted(self.categories)) or "(none)"
            raise KeyError(f"unknown category {category!r}; known: {known}")
        return tuple(self.generic + self.categories[category])

    def canonical(self, aspect: str, category: str) -> str | None:
        """Return the two-level path, or None if the label is out of vocabulary.

        Matching is exact. Short labels such as ``保温`` are not accepted,
        because an aspect has two levels. There is no fuzzy add.
        """

        text = aspect.strip() if isinstance(aspect, str) else ""
        if text != aspect:
            # Surrounding whitespace is not a vocabulary entry.
            return None
        for item in self.aspects_for(category):
            if text == item.path or text == item.id:
                return item.path
        return None

    def severity_table(self, category: str) -> dict[str, int]:
        body = (self.data.get("categories") or {}).get(category) or {}
        table = dict(DEFAULT_SEVERITY)
        root = self.data.get("severity") or {}
        table.update({key: int(value) for key, value in root.items()})
        override = body.get("severity") or {}
        table.update({key: int(value) for key, value in override.items()})
        missing = [key for key in DEFAULT_SEVERITY if key not in table]
        if missing:
            raise ValueError(f"severity table is missing {missing}")
        return table

    def priority_weights(self, category: str) -> dict[str, float]:
        body = (self.data.get("categories") or {}).get(category) or {}
        weights = dict(DEFAULT_WEIGHTS)
        root = self.data.get("priority_weights") or {}
        weights.update({key: float(value) for key, value in root.items()})
        override = body.get("priority_weights") or {}
        weights.update({key: float(value) for key, value in override.items()})
        missing = [key for key in DEFAULT_WEIGHTS if key not in weights]
        if missing:
            raise ValueError(f"priority weights are missing {missing}")
        return weights

    def min_reviews_for_conclusion(self, category: str) -> int:
        body = (self.data.get("categories") or {}).get(category) or {}
        if "min_reviews_for_conclusion" in body:
            return int(body["min_reviews_for_conclusion"])
        if "min_reviews_for_conclusion" in self.data:
            return int(self.data["min_reviews_for_conclusion"])
        return 30

    def prompt_lines(self, category: str) -> list[str]:
        lines = []
        for item in self.aspects_for(category):
            lines.append(f"{item.path} ({item.id}, {item.layer})")
        return lines


def _read_aspects(body: dict, layer: str) -> list[Aspect]:
    aspects = []
    for raw in body.get("aspects") or []:
        aspects.append(Aspect(id=str(raw["id"]), path=str(raw["path"]), layer=layer))
    return aspects


def load_taxonomy(path: Path | None = None) -> Taxonomy:
    from playbook.paths import taxonomy_path

    source = Path(path) if path is not None else taxonomy_path()
    data = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("taxonomy file must be a mapping")
    return Taxonomy(data, source)
