"""Human approval for high-risk writes (deck slides 21 and 34). Parts marked EXERCISE are yours."""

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
    raise NotImplementedError("Exercise 3: implement approve_and_execute()")
