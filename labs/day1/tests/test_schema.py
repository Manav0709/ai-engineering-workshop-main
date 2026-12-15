import pytest
from pydantic import ValidationError
from labs.day1.schema import InvoiceRecord

GOOD = dict(supplier_name="Acme", invoice_number="INV-204", invoice_date="2026-11-03", po_number=None,
            currency="INR", subtotal=100.0, tax=18.0, total=118.0)


def test_good_record_passes_and_null_po_is_allowed():
    r = InvoiceRecord.model_validate(GOOD)
    assert r.po_number is None and r.needs_review is False


def test_missing_key_is_rejected():
    bad = {k: v for k, v in GOOD.items() if k != "invoice_number"}
    with pytest.raises(ValidationError):
        InvoiceRecord.model_validate(bad)


def test_bad_date_format_is_rejected():
    with pytest.raises(ValidationError):
        InvoiceRecord.model_validate({**GOOD, "invoice_date": "03/04/26"})