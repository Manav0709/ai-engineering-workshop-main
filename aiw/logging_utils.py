"""Metadata-only call log. We log WHO/WHAT/HOW LONG/HOW MUCH, never document
text and never keys. Errors pass through redact() first."""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.]{12,}"),
    re.compile(r"(?i)(api[_-]?key|x-api-key)\s*[:=]\s*\S+"),
]


def redact(text: str) -> str:
    for pat in _SECRET_PATTERNS:
        text = pat.sub("[REDACTED]", text)
    return text


class CallLogger:
    def __init__(self, path: str | Path | None = "runs/calls.jsonl", run_id: str | None = None):
        self.path = Path(path) if path else None
        self.run_id = run_id or time.strftime("%Y%m%d-%H%M%S")
        self._lock = threading.Lock()
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, **fields) -> None:
        if not self.path:
            return
        row = {"ts": round(time.time(), 3), "run_id": self.run_id, **fields}
        if "error" in row and row["error"]:
            row["error"] = redact(str(row["error"]))[:300]
        with self._lock, self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
