"""PII masking before logs and traces (deck slide 20). EXERCISE 3 is yours.

Mask email addresses, Indian mobile numbers, PAN and Aadhaar-format numbers. Use the same labels as the demo.
Test with fake data (data/seeded_pii.txt) and report what you missed, not only what you caught.
"""
import re


PATTERNS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "AADHAAR": re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"),
    "PAN": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    "PHONE": re.compile(r"(?:\+91[\s-]?)?\b[6-9]\d{4}[\s-]?\d{5}\b"),
}


def mask(text: str) -> str:
    """EXERCISE 3: return the text with each personal identifier replaced by [EMAIL], [PHONE], [PAN] or [AADHAAR]."""
    for label, pattern in PATTERNS.items():
        text = pattern.sub(f"[{label}]", text)
    return text
