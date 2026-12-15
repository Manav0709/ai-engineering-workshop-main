import json
from pathlib import Path
from labs.day1.scoring import hallucination_counts, is_correct
from labs.day1.schema import InvoiceRecord

TASKS = [json.loads(l) for l in Path("labs/day1/data/tasks.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def rec(task, **over):
    d = dict(task["expected"]); d.update(over)
    return InvoiceRecord.model_validate({**d, "needs_review": d.pop("needs_review", False)})


def test_dataset_shape():
    assert len(TASKS) == 50
    assert sum(t["difficulty"] == "standard" for t in TASKS) == 40
    assert sum(t["difficulty"] == "hard" for t in TASKS) == 10
    assert len({t["id"] for t in TASKS}) == 50
    assert sum(t["must_review"] for t in TASKS) == 2


def test_expected_totals_are_consistent_unless_must_review():
    for t in TASKS:
        e = t["expected"]
        if not t["must_review"]:
            assert abs(e["subtotal"] + e["tax"] - e["total"]) < 0.01, t["id"]


def test_correct_record_scores_correct():
    t = next(t for t in TASKS if not t["must_review"])
    assert is_correct(rec(t), t)


def test_wrong_field_scores_incorrect_and_filled_null_is_hallucination():
    t = next(t for t in TASKS if not t["must_review"] and t["expected"]["po_number"] is None)
    assert is_correct(rec(t), t)
    r = rec(t, po_number="PO-12345")
    assert not is_correct(r, t)
    filled, opps = hallucination_counts(r, t)
    assert filled == 1 and opps >= 1


def test_abstaining_is_correct_only_on_must_review():
    t_mr = next(t for t in TASKS if t["must_review"])
    t_ok = next(t for t in TASKS if not t["must_review"])
    assert is_correct(None, t_mr) and not is_correct(None, t_ok)


def test_every_document_is_addressed_to_the_fictional_company():
    from aiw.company import COMPANY_NAME
    assert all(COMPANY_NAME in t["doc_text"] for t in TASKS)
    assert all(t["expected"]["supplier_name"] != COMPANY_NAME for t in TASKS)


def test_dev_set_is_different_from_the_test_set():
    dev = [json.loads(l) for l in Path("labs/day1/data/dev_tasks.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(dev) == 50 and {t["doc_text"] for t in dev}.isdisjoint({t["doc_text"] for t in TASKS})
