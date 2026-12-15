"""Day 3 Step 9: the MCP server. In-process and offline. The exercise test FAILS until Exercises 1 and 5 are done."""
import asyncio
import json

import pytest

pytest.importorskip("mcp")
from labs.day3 import mcp_check, mcp_server  # noqa: E402


def run(coro):
    return asyncio.run(coro)


def test_server_exposes_two_read_only_tools_and_no_write():
    report = run(mcp_check.check(mcp_server.server))
    tools = {t["name"]: t for t in report["tools"]}
    assert set(tools) == {"get_order_status", "draft_refund"}
    assert all(t["read_only"] for t in tools.values())
    assert tools["draft_refund"]["args"] == ["amount", "order_id"]
    assert "no write tool is exposed" in mcp_check.render(report)


@pytest.mark.exercise
def test_draft_refund_over_mcp():
    report = run(mcp_check.check(mcp_server.server))
    calls = report["calls"]
    assert not calls[0]["error"] and "shipped" in calls[0]["result"]
    assert calls[1]["error"] and "8 digits" in calls[1]["result"]
    small, large, too_big = calls[2], calls[3], calls[4]
    assert not small["error"] and json.loads(small["result"])["needs_approval"] is False
    assert not large["error"] and json.loads(large["result"]) == {
        "order_id": "55210002", "amount": 9000, "needs_approval": True, "executed": False}
    assert too_big["error"] and "900" in too_big["result"]
    assert mcp_server.SYSTEM.refunds == []          # drafting never writes
