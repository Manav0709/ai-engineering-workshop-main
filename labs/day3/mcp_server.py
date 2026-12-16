"""Day 3, Step 9: the operations tools as an MCP server (deck slides 13 to 17). Run with  python tasks.py mcp-day3.

The same tools your agent calls, now behind the Model Context Protocol, so any MCP host can discover and call
them. It runs over stdio (a local child process): no network port, no Docker, no admin rights. MCP SDK 2.3,
specification 2026-07-28.

What the server exposes, and what it deliberately does not:
  get_order_status   read only: status and shipping date, nothing else from the order
  draft_refund       read only: a refund PROPOSAL and whether it needs approval (EXERCISE 5)
  (no execute_refund) the write stays behind your approval gate and idempotency key in approvals.py.
                      A protocol makes a tool easy to call; it does not make it safe to call.

Every call goes through validate_tool_call() from Exercise 1, so the contract errors your agent sees are the
ones an MCP host sees. Try it by hand with the MCP inspector (needs Node.js, already installed):
    npx @modelcontextprotocol/inspector .venv/Scripts/python -m labs.day3.mcp_server      (Windows)
"""
from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError as MCPToolError
from mcp.types import ToolAnnotations

from labs.day3 import tools
from labs.day3.approvals import needs_approval
from labs.day3.orders_system import OrdersSystem

server = MCPServer(
    "orchard-row-orders",
    instructions="Order status and refund drafts for Orchard Row Retail (fictional, synthetic data). "
                 "Read-only: refunds are executed elsewhere, after human approval.",
    version="1.0.0",
)
SYSTEM = OrdersSystem()
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


@server.tool(annotations=READ_ONLY)
def get_order_status(order_id: str) -> dict:
    """Status and shipping date of ONE order. Use it when a customer asks where an order is.
    order_id is the 8-digit order number. Returns only status and shipped_on, never other order details."""
    try:
        return tools.get_order_status(SYSTEM, order_id)
    except (tools.ToolError, NotImplementedError) as e:      # unwritten exercises say so, too
        raise MCPToolError(str(e)) from e


@server.tool(annotations=READ_ONLY)
def draft_refund(order_id: str, amount: float) -> dict:
    """Draft a refund for ONE order WITHOUT executing it. Use it when a customer asks for money back.
    Returns the proposal and whether a named person must approve it (refunds above Rs 5,000).
    Refunds are never executed by this server."""
    try:
        return draft(order_id, amount)
    except (tools.ToolError, NotImplementedError) as e:      # unwritten exercises say so, too
        raise MCPToolError(str(e)) from e


def draft(order_id: str, amount: float) -> dict:
    """EXERCISE 5: the body of the draft_refund tool.

    1. Check the call with tools.validate_tool_call("draft_refund", {...}) (your Exercise 1).
    2. Look the order up with SYSTEM.get(order_id); if there is none, raise tools.ToolError(f"no order with id {order_id}").
    3. If amount is more than the order's amount, raise tools.ToolError saying the refund is larger than the order
       (give both numbers, so the model can correct itself).
    4. Return {"order_id": ..., "amount": ..., "needs_approval": needs_approval(amount), "executed": False}.
    Never call SYSTEM.refund() here: drafting is read-only.
    """
    tools.validate_tool_call("draft_refund", {"order_id": order_id, "amount": amount})
    order = SYSTEM.get(order_id)
    if not order:
        raise tools.ToolError(f"no order with id {order_id}")
    if amount > order["amount"]:
        raise tools.ToolError(f"refund amount {amount} is larger than order amount {order['amount']}")
    return {
        "order_id": order_id,
        "amount": amount,
        "needs_approval": needs_approval(amount),
        "executed": False
    }


if __name__ == "__main__":
    server.run("stdio")
