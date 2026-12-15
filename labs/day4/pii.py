"""PII masking before logs and traces (deck slide 20). EXERCISE 3 is yours.

Mask email addresses, Indian mobile numbers, PAN and Aadhaar-format numbers. Use the same labels as the demo.
Test with fake data (data/seeded_pii.txt) and report what you missed, not only what you caught.
"""


def mask(text: str) -> str:
    """EXERCISE 3: return the text with each personal identifier replaced by [EMAIL], [PHONE], [PAN] or [AADHAAR]."""
    raise NotImplementedError("Exercise 3: implement mask() in labs/day4/pii.py")
