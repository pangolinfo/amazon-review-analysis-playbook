"""Shared fixtures for pipeline tests."""

from __future__ import annotations

import json

from playbook.llm import Usage
from playbook.sample_data import empty_context


def review(review_id: str, content: str, star: int | None = 5, **extra) -> dict:
    row = {
        "platform": "synthetic",
        "productId": "synthetic-tumbler-001",
        "reviewId": review_id,
        "star": star,
        "date": "2024-01-01",
        "title": None,
        "content": content,
        "purchased": None,
        "variant": None,
    }
    row.update(extra)
    return row


def opinion(content: str, evidence: str, **extra) -> dict:
    start = content.index(evidence)
    row = {
        "reviewId": extra.get("reviewId", "R"),
        "evidence": evidence,
        "start": start,
        "end": start + len(evidence),
        "aspect": "结构/密封",
        "polarity": "negative",
        "intensity": 2,
        "type": "defect",
        "consequences": ["functional_failure"],
        "context": empty_context(),
        "experienced": "experienced",
        "confidence": "high",
    }
    row.update(extra)
    if "context" in extra:
        row["context"] = extra["context"]
    return row


def payload(opinions: list[dict]) -> str:
    return json.dumps({"opinions": opinions}, ensure_ascii=False)


class FakeClient:
    def __init__(self, responses: list):
        self.responses = list(responses)
        self.calls = []

    def complete(self, *, model, messages, prompt_version, purpose):
        self.calls.append(
            {
                "model": model,
                "messages": messages,
                "prompt_version": prompt_version,
                "purpose": purpose,
            }
        )
        content = self.responses.pop(0)
        if callable(content):
            content = content(self.calls[-1])
        usage = Usage(
            model=model,
            prompt_version=prompt_version,
            prompt_tokens=10,
            completion_tokens=5,
            cached=False,
            replay=False,
            purpose=purpose,
        )
        return content, usage
