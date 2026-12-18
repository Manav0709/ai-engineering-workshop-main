"""Exercise tests. They FAIL until you complete the exercise (run with `python tasks.py exercises`)."""
import pytest

from labs.day5.capstone.approvals import write_allowed
from labs.day5.capstone.breaker import CircuitBreaker
from labs.day5.evaluation.percentiles import percentile

pytestmark = pytest.mark.exercise


def test_breaker_opens_after_threshold_and_success_resets():
    b = CircuitBreaker(threshold=3)
    for _ in range(3):
        b.record("primary", False)
    assert b.allow("primary") is False
    assert b.allow("fallback") is True
    b2 = CircuitBreaker(threshold=3)
    b2.record("primary", False); b2.record("primary", False); b2.record("primary", True)
    assert b2.allow("primary") is True


def test_nearest_rank_percentiles():
    values = list(range(1, 21))
    assert percentile(values, 50) == 10
    assert percentile(values, 95) == 19
    assert percentile([5.0], 95) == 5.0


@pytest.mark.parametrize("p", [0, -1, 100.1, float("nan"), float("inf")])
def test_percentile_rejects_invalid_percent(p):
    with pytest.raises(ValueError):
        percentile([1, 2, 3], p)


def test_percentile_rejects_empty_or_non_finite_data():
    with pytest.raises(ValueError, match="must not be empty"):
        percentile([], 50)
    with pytest.raises(ValueError, match="finite numbers"):
        percentile([1, float("inf")], 50)


def test_write_gate_needs_approval_limit_and_single_use():
    approvals = {"A-1": {"status": "approved", "action": "refund", "limit": 5000}}
    used: set = set()
    action = {"type": "refund", "amount": 4200, "approval_id": "A-1"}
    assert write_allowed(action, approvals, used) is True
    assert write_allowed(action, approvals, used) is False  # second submission
    assert write_allowed({"type": "refund", "amount": 6000, "approval_id": "A-1"}, approvals, set()) is False
    assert write_allowed({"type": "refund", "amount": 100, "approval_id": "A-9"}, approvals, set()) is False


@pytest.mark.parametrize("action, approval", [
    ({"type": "publish", "amount": 100, "approval_id": "A-1"},
     {"status": "approved", "action": "refund", "limit": 500}),
    ({"type": "refund", "amount": 100, "approval_id": "A-1"},
     {"status": "pending", "action": "refund", "limit": 500}),
    ({"type": "refund", "amount": -1, "approval_id": "A-1"},
     {"status": "approved", "action": "refund", "limit": 500}),
    ({"type": "refund", "amount": True, "approval_id": "A-1"},
     {"status": "approved", "action": "refund", "limit": 500}),
])
def test_write_gate_rejects_mismatched_or_malformed_authorization(action, approval):
    assert not write_allowed(action, {"A-1": approval}, set())
