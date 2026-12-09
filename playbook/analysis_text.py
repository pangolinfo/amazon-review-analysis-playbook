"""Analysis text and evidence offsets.

Offsets are 0-based, end-exclusive, and counted in Unicode code points.
In Python, str indexing already uses code points, not UTF-8 bytes and not
grapheme clusters.
"""

from __future__ import annotations

from dataclasses import dataclass


def build_analysis_text(title: str | None, content: str | None) -> str:
    """Join title and body the way the annotation guide specifies.

    A title produces ``title + newline + content``. No title means the body
    alone. The text is not stripped or rewritten, because evidence offsets
    are positions in this exact string.
    """

    body = content or ""
    if title:
        return f"{title}\n{body}"
    return body


@dataclass(frozen=True)
class EvidenceCheck:
    ok: bool
    reason: str = ""


def check_evidence(analysis_text: str, evidence: str, start: object, end: object) -> EvidenceCheck:
    """Return whether ``analysis_text[start:end]`` is exactly ``evidence``.

    ``start`` and ``end`` must be real integers. ``bool`` is rejected because
    it is a subclass of ``int`` in Python.
    """

    if not isinstance(evidence, str) or evidence == "":
        return EvidenceCheck(False, "evidence must be a non-empty string copied from the analysis text")
    if type(start) is not int or type(end) is not int:
        return EvidenceCheck(False, "start and end must be integers (Unicode code points)")
    if start < 0 or end <= start:
        return EvidenceCheck(False, "offsets must be 0-based and end-exclusive")
    if end > len(analysis_text):
        return EvidenceCheck(False, "end is past the end of the analysis text")
    span = analysis_text[start:end]
    if span != evidence:
        return EvidenceCheck(False, "analysis_text[start:end] does not equal evidence")
    if evidence not in analysis_text:
        return EvidenceCheck(False, "evidence is not a contiguous substring of the analysis text")
    return EvidenceCheck(True)


def find_span(analysis_text: str, evidence: str) -> tuple[int, int]:
    """Locate ``evidence`` as a contiguous code-point span.

    Used to build the replay cache. Extraction itself must supply offsets;
    this helper does not guess which copy is meant when the span repeats.
    """

    index = analysis_text.find(evidence)
    if index < 0:
        raise ValueError("evidence is not a contiguous substring of the analysis text")
    return index, index + len(evidence)
