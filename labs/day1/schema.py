"""The data contract. The Pydantic class is the single source of truth:
it validates model output AND generates the JSON Schema we show the model.

Design rules (see workbook, Step 2):
  * No defaults on extraction fields: every KEY must be present, but a VALUE
    may be null. null means "not found in the document". Never guess.
  * Business rules live in code (validators), not in the prompt.
"""
from __future__ import annotations

import json
from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, model_validator, field_validator

FIELDS = [
    "supplier_name", "invoice_number", "invoice_date", "po_number",
    "currency", "subtotal", "tax", "total",
]


class InvoiceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")   # unknown keys are an error

    supplier_name: Optional[str]
    invoice_number: Optional[str]
    invoice_date: Optional[date]      # ISO 8601, e.g. 2026-11-03
    po_number: Optional[str]          # null when the document has none
    currency: Optional[str]           # ISO 4217, e.g. INR
    subtotal: Optional[float]
    tax: Optional[float]
    total: Optional[float]
    needs_review: bool = False        # model flags ambiguity or contradiction
    review_reason: Optional[str] = None

    @model_validator(mode="after")
    def totals_add_up(self):
        # Rule check in code: subtotal + tax must equal total, unless the
        # model has explicitly flagged the document for human review.
        if not self.needs_review and None not in (self.subtotal, self.tax, self.total):
            if abs(self.subtotal + self.tax - self.total) > 0.01:
                raise ValueError("subtotal + tax does not equal total")
        return self

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
 
        if len(value) != 3 or not value.isalpha():
            raise ValueError("currency must be a 3-letter ISO 4217 code")
 
        return value.upper()

    # TODO(lab): add ONE business rule your product lead cares about, as a validator.
    # Minimum (the acceptance check `python tasks.py accept-day1` expects it): a currency, when present,
    # must be a 3-letter ISO 4217 code such as INR or USD.  Hint: @field_validator("currency")
    # that raises ValueError for anything else. Add a test for it in labs/day1/tests/test_schema.py.
    # (tests/exercise marker: `python tasks.py exercises` fails until you have done this.)


def json_schema_text() -> str:
    return json.dumps(InvoiceRecord.model_json_schema(), indent=2)
