"""Demo: mask personal data before it reaches logs, traces or a model (Day 4 deck, slide 20).

    python tasks.py demo-redaction

Simple patterns only. Real systems use a tested library such as Presidio, plus custom recognisers for Indian
identifiers (PAN, Aadhaar, phone numbers), and every redaction is tested with seeded fake data.
"""
from __future__ import annotations

import argparse
import re

PATTERNS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "AADHAAR": re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"),
    "PAN": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    "PHONE": re.compile(r"(?:\+91[\s-]?)?\b[6-9]\d{4}[\s-]?\d{5}\b"),
}

SAMPLE = "Customer Asha Verma (PAN ABCDE1234F, phone 98765 43210, asha.v@example.com) asked about refund for order 55210004."


def mask(text: str) -> tuple[str, dict[str, int]]:
    counts: dict[str, int] = {}
    for label, pattern in PATTERNS.items():
        text, n = pattern.subn(f"[{label}]", text)
        if n:
            counts[label] = n
    return text, counts


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    masked, counts = mask(SAMPLE)
    print("Original:", SAMPLE)
    print("Masked:  ", masked)
    print("Found:   ", counts)
    print()
    print("Name 'Asha Verma' is not masked: names need a named-entity recogniser, which is why redaction is tested.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
