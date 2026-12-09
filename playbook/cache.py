"""JSON file cache for live model calls, and the replay-cache reader.

A cache hit stores the model name and prompt version that produced it.
The replay cache is a separate file. It is not written by a live run.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def cache_key(model: str, prompt_version: str, analysis_text: str) -> str:
    blob = json.dumps(
        {
            "model": model,
            "prompt_version": prompt_version,
            "analysis_text": analysis_text,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class FileCache:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._entries: dict[str, dict] = {}
        if self.path.is_file():
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            if payload.get("kind") == "replay":
                raise ValueError("Refusing to use the replay cache as a live-call cache.")
            self._entries = dict(payload.get("entries") or {})

    def get(self, key: str) -> dict | None:
        return self._entries.get(key)

    def put(self, key: str, value: dict) -> None:
        self._entries[key] = value
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"kind": "live-cache", "entries": self._entries}
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_replay_cache(path: Path) -> dict:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("kind") != "replay":
        raise ValueError("The no-key demo only reads a cache whose kind is replay.")
    label = str(payload.get("label") or "")
    if "REPLAY" not in label:
        raise ValueError("Replay cache label must say REPLAY so the output cannot be mistaken for a live run.")
    entries = {}
    for entry in payload.get("entries") or []:
        entries[entry["reviewId"]] = entry
    payload["by_id"] = entries
    return payload
