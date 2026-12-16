"""Human approval for high-risk writes (deck slides 21 and 34). Parts marked EXERCISE are yours."""

from labs.day3.tools import execute_refund
from labs.day3.tools import ToolError

APPROVAL_LIMIT = 5000  # rupees: above this, a named person must approve (policy, given)


def needs_approval(amount: int) -> bool:
    """Given: refunds above the limit are high risk."""
    return amount > APPROVAL_LIMIT


def approve_and_execute(system, store: dict, approvals: dict, order_id: str, amount: int,
                        idempotency_key: str, approval_id: str) -> dict:
    """EXERCISE 3: the approval gate in front of the write.

    1. If needs_approval(amount) is False, call execute_refund (from tools.py) and return its result.
    2. Otherwise look up approval_id in approvals (a dict of approval_id -> {"approved_by": name,
       "requested_by": name, "order_id": id, "amount": n}). Refuse with ToolError unless the approval exists,
       matches this order and amount, and was approved by someone other than the requester.
    3. Only then call execute_refund and return its result.
    The agent never approves its own request: a missing or self-made approval must stop the write.
    """
    if not needs_approval(amount):
        return execute_refund(system, store, order_id, amount, idempotency_key, approval_id)

    if approval_id not in approvals:
        raise ToolError(f"approval {approval_id} not found")

    approval = approvals[approval_id]
    if approval["order_id"] != order_id:
        raise ToolError(f"approval {approval_id} is for order {approval['order_id']}, not {order_id}")
    if approval["amount"] != amount:
        raise ToolError(f"approval {approval_id} is for amount {approval['amount']}, not {amount}")
    if approval["approved_by"] == approval["requested_by"]:
        raise ToolError(f"approval {approval_id} was requested and approved by the same person")
    return execute_refund(system, store, order_id, amount, idempotency_key, approval_id)
