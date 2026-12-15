"""Tool contracts and write tools for the Day 3 operations agent (deck slides 10, 11, 21 and 22).

Parts marked EXERCISE are yours. get_order_status() is given and shows the pattern: validate, read, return
status and date only, never the whole record.
"""
import re

from labs.day3.orders_system import OrdersSystem

CONTRACTS = {
    "get_order_status": {"args": {"order_id": "order8"}, "write": False},
    "draft_refund": {"args": {"order_id": "order8", "amount": "number"}, "write": False},
    "execute_refund": {"args": {"order_id": "order8", "amount": "number", "idempotency_key": "str",
                                "approval_id": "str"}, "write": True},
}


class ToolError(Exception):
    """A tool call that breaks its contract. The message is written so the model can act on it."""


def validate_tool_call(name: str, args: dict) -> None:
    """EXERCISE 1: check a call against CONTRACTS before it runs.

    Raise ToolError when: the tool name is unknown; a required argument is missing; order_id is not
    exactly 8 digits (the message must say what was received, e.g. "order_id must be 8 digits; got 6");
    amount is not a number above zero. Return None when the call is valid.
    """
    raise NotImplementedError("Exercise 1: implement validate_tool_call()")


def get_order_status(system: OrdersSystem, order_id: str) -> dict:
    """Given: a read tool. Returns status and shipping date only."""
    validate_tool_call("get_order_status", {"order_id": order_id})
    order = system.get(order_id)
    if order is None:
        raise ToolError(f"no order with id {order_id}")
    return {"order_id": order_id, "status": order["status"], "shipped_on": order["shipped_on"]}


def execute_refund(system: OrdersSystem, store: dict, order_id: str, amount: int,
                   idempotency_key: str, approval_id: str) -> dict:
    """EXERCISE 2: the write tool, made safe to retry.

    1. Validate the call against CONTRACTS.
    2. If idempotency_key is already in store: return the stored result when the arguments match;
       raise ToolError when they differ (the key was reused for a different refund).
    3. Otherwise call system.refund() once, store the result under the key, and return it.
    The store survives a retry, so a timed-out call that already succeeded is never repeated.
    Approval is checked by approve_and_execute() in approvals.py, not here.
    """
    raise NotImplementedError("Exercise 2: implement execute_refund()")
