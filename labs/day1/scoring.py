"""How a record is scored against the labelled expected answer.

TODO(lab): agree these rules as a team BEFORE you score anything, and write
them in docs/benchmark_report.md. Every model must be scored identically.
"""
from __future__ import annotations

from .schema import FIELDS, InvoiceRecord


def norm(field: str, v):
    if v is None:
        return None
    if field in ("subtotal", "tax", "total"):
        return round(float(v), 2)
    if field == "invoice_date":
        return str(v)
    if field == "currency":
        return str(v).strip().upper()
    return " ".join(str(v).split()).casefold()      # whitespace and case insensitive


def field_matches(record: InvoiceRecord, expected: dict) -> dict[str, bool]:
    return {f: norm(f, getattr(record, f)) == norm(f, expected.get(f)) for f in FIELDS}


def is_correct(record: InvoiceRecord | None, task: dict) -> bool:
    """Correct means:
      * must_review task (contradictory, ambiguous): the pipeline abstained --
        no record at all, or a record flagged needs_review;
      * otherwise: a record that is NOT flagged and matches every field."""
    if task["must_review"]:
        return record is None or record.needs_review
    if record is None or record.needs_review:
        return False
    return all(field_matches(record, task["expected"]).values())


def hallucination_counts(record: InvoiceRecord | None, task: dict) -> tuple[int, int]:
    """(fields filled where the expected answer is null, null-expected fields).
    Only counted when a record was returned: no output, no chance to invent."""
    if record is None:
        return 0, 0
    opp = filled = 0
    for f in FIELDS:
        if task["expected"].get(f) is None:
            opp += 1
            if getattr(record, f) is not None:
                filled += 1
    return filled, opp
