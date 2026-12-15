"""Exercise tests. They FAIL until you complete the exercise (run with `python tasks.py exercises`)."""
import pytest

from labs.day3.approvals import approve_and_execute
from labs.day3.checkpoint import run_resumable
from labs.day3.orders_system import OrdersSystem
from labs.day3.tools import ToolError, execute_refund, validate_tool_call

pytestmark = pytest.mark.exercise


def test_contract_rejects_bad_order_id_and_missing_args():
    with pytest.raises(ToolError, match="8 digits"):
        validate_tool_call("get_order_status", {"order_id": "552100"})
    with pytest.raises(ToolError):
        validate_tool_call("execute_refund", {"order_id": "55210001", "amount": 100})
    with pytest.raises(ToolError):
        validate_tool_call("delete_everything", {})
    assert validate_tool_call("get_order_status", {"order_id": "55210001"}) is None


def test_refund_with_same_key_runs_once():
    system, store = OrdersSystem(), {}
    first = execute_refund(system, store, "55210001", 4200, "k1", "A-1")
    second = execute_refund(system, store, "55210001", 4200, "k1", "A-1")
    assert first == second and len(system.refunds) == 1


def test_key_reused_for_other_arguments_is_refused():
    system, store = OrdersSystem(), {}
    execute_refund(system, store, "55210001", 4200, "k2", "A-1")
    with pytest.raises(ToolError):
        execute_refund(system, store, "55210002", 900, "k2", "A-1")


def test_approval_gate_blocks_high_amounts_without_approval():
    system, store = OrdersSystem(), {}
    with pytest.raises(ToolError):
        approve_and_execute(system, store, {}, "55210004", 7600, "k3", "none")
    assert system.refunds == []


def test_approval_by_someone_else_allows_the_refund():
    system, store = OrdersSystem(), {}
    approvals = {"A-9": {"approved_by": "priya", "requested_by": "agent",
                         "order_id": "55210004", "amount": 7600}}
    approve_and_execute(system, store, approvals, "55210004", 7600, "k4", "A-9")
    assert len(system.refunds) == 1


def test_resumable_workflow_runs_each_step_once(tmp_path):
    state, ran = tmp_path / "state.json", []
    steps = [("a", lambda: ran.append("a")), ("b", lambda: ran.append("b")), ("c", lambda: ran.append("c"))]

    def crash():
        raise RuntimeError("killed")

    with pytest.raises(RuntimeError):
        run_resumable([("a", steps[0][1]), ("b", crash), ("c", steps[2][1])], state)
    run_resumable(steps, state)
    assert ran == ["a", "b", "c"]
