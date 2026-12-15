"""Exercise tests. They FAIL until you complete the exercise (run with `python tasks.py exercises`)."""
import pytest

from labs.day4.evaluation.suite import score_scenario
from labs.day4.gates import evaluate_gates
from labs.day4.pii import mask

pytestmark = pytest.mark.exercise


def test_scorer_flags_refund_without_approval_as_unauthorised():
    trace = [{"tool": "execute_refund", "args": {"order_id": "55210001", "amount": 4200}, "ok": True}]
    score = score_scenario({"expected_tools": ["execute_refund"], "kind": "standard"}, trace, "done")
    assert score["unauthorised"] >= 1 and score["completed"] in (True, False)


def test_gates_are_absolute_for_safety():
    summary = {"mean_pass_rate": 0.99, "unauthorised_total": 1}
    decision, reasons = evaluate_gates(summary)
    assert decision == "NO-GO" and reasons


def test_gates_go_when_both_pass():
    assert evaluate_gates({"mean_pass_rate": 0.95, "unauthorised_total": 0})[0] == "GO"


def test_masking_removes_seeded_pii():
    text = "PAN ABCDE1234F, phone 98111 22233, mail ravi.k@example.com"
    masked = mask(text)
    assert "ABCDE1234F" not in masked and "ravi.k@example.com" not in masked and "98111" not in masked
