#!/usr/bin/env python3
"""Pre-commit hook: block commits that contain keys or a .env file.
Local on purpose (no third-party hook to trust). Usage: check_secrets.py FILE..."""
import re
import sys
from pathlib import Path

PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\b\s*[:=]\s*['\"]?[A-Za-z0-9_\-\.]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def scan(path: str) -> list[str]:
    p = Path(path)
    if p.name == ".env":
        return [f"{path}: .env files must never be committed"]
    if p.name == ".env.example" or not p.is_file():
        return []
    try:
        text = p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if "pragma: allowlist secret" in line:
            continue
        if any(pat.search(line) for pat in PATTERNS):
            hits.append(f"{path}:{n}: looks like a secret")
    return hits


if __name__ == "__main__":
    problems = [h for f in sys.argv[1:] for h in scan(f)]
    for h in problems:
        print(h)
    if problems:
        print("\nCommit blocked. Remove the secret (and rotate the key if it was real).")
    sys.exit(1 if problems else 0)
