"""Local CSV import.

This loader reads a file on disk. It does not download review pages and it
does not scrape Amazon HTML.
"""

from __future__ import annotations

import csv
from pathlib import Path

from playbook.validate import validate_review

CSV_FIELDS = (
    "platform",
    "productId",
    "reviewId",
    "star",
    "date",
    "title",
    "content",
    "purchased",
    "variant",
)


def load_reviews_csv(path: str | Path) -> list[dict]:
    path_text = str(path)
    if path_text.startswith(("http://", "https://")):
        raise ValueError(
            "CSV import is a local file path. This project does not scrape Amazon HTML or download review pages."
        )
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(path_text)
    text = source.read_text(encoding="utf-8-sig")
    head = text.lstrip()[:200].lower()
    if head.startswith("<!doctype html") or head.startswith("<html"):
        raise ValueError("This loader reads CSV only. It does not scrape Amazon HTML.")
    rows = []
    reader = csv.DictReader(text.splitlines())
    if reader.fieldnames is None:
        raise ValueError("CSV has no header")
    missing = [name for name in ("platform", "productId", "reviewId", "content") if name not in reader.fieldnames]
    if missing:
        raise ValueError("CSV is missing required columns: " + ", ".join(missing))
    for raw in reader:
        review = _row_to_review(raw)
        errors = validate_review(review)
        if errors:
            raise ValueError(f"review {review.get('reviewId')!r} does not match the review schema: {errors[0]}")
        rows.append(review)
    return rows


def _row_to_review(raw: dict) -> dict:
    def cell(name: str) -> str:
        value = raw.get(name)
        if value is None:
            return ""
        return str(value).strip()

    title_raw = raw.get("title")
    if title_raw is None or str(title_raw).strip() == "":
        title = None
    else:
        title = str(title_raw)
    content_raw = raw.get("content")
    content = "" if content_raw is None else str(content_raw)
    star_text = cell("star")
    star: object
    if star_text == "":
        star = None
    else:
        number = float(star_text)
        star = int(number) if number.is_integer() else number
    purchased_text = cell("purchased").lower()
    if purchased_text == "":
        purchased = None
    elif purchased_text in {"true", "yes", "1"}:
        purchased = True
    elif purchased_text in {"false", "no", "0"}:
        purchased = False
    else:
        purchased = None
    return {
        "platform": cell("platform"),
        "productId": cell("productId"),
        "reviewId": cell("reviewId"),
        "star": star,
        "date": cell("date") or None,
        "title": title,
        "content": content,
        "purchased": purchased,
        "variant": cell("variant") or None,
    }
