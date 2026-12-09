"""Data-source wording.

Live API facts are the Data sources section of the README, copied out of that
file at read time. This module does not add endpoints, prices, or credit costs.
"""

from __future__ import annotations

from playbook.paths import repo_root


def readme_section(language: str = "en") -> str:
    filename = "README.md" if language == "en" else "README.zh-CN.md"
    heading = "## Data sources" if language == "en" else "## 数据源"
    text = (repo_root() / filename).read_text(encoding="utf-8")
    return extract_section(text, heading)


def extract_section(markdown: str, heading: str) -> str:
    lines = markdown.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.strip() == heading:
            start = index + 1
            break
    if start is None:
        raise ValueError(f"heading not found: {heading}")
    body = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body).strip()
