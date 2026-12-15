"""python tasks.py mcp-day3: start the Day 3 MCP server over stdio, act as an MCP host, and record what happens.

It lists the tools (names, descriptions, input schemas, read-only hints), then makes five calls: a status check,
a bad order id, a small refund draft, a large one that needs approval, and a draft bigger than the order.
Results go to results/mcp_check.md. Offline and free: no model is called; the host here is a script.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

CALLS = [
    ("get_order_status", {"order_id": "55210001"}),
    ("get_order_status", {"order_id": "552100"}),
    ("draft_refund", {"order_id": "55210001", "amount": 1200}),
    ("draft_refund", {"order_id": "55210002", "amount": 9000}),
    ("draft_refund", {"order_id": "55210003", "amount": 5000}),
]


def _text(result) -> str:
    parts = [getattr(c, "text", "") for c in (result.content or [])]
    text = " ".join(p for p in parts if p) or json.dumps(getattr(result, "structured_content", None))
    try:
        return json.dumps(json.loads(text))          # one line, so it fits the report table
    except ValueError:
        return text


async def check(server=None) -> dict:
    """Connect to `server` (in-process, for tests) or launch labs.day3.mcp_server over stdio."""
    from mcp import Client, StdioServerParameters
    target = server or StdioServerParameters(command=sys.executable, args=["-m", "labs.day3.mcp_server"])
    async with Client(target) as client:
        listed = await client.list_tools()
        tools = [{"name": t.name, "description": (t.description or "").split("\n")[0],
                  "args": sorted((t.input_schema or {}).get("properties", {})),
                  "read_only": bool(t.annotations and t.annotations.read_only_hint)} for t in listed.tools]
        calls = []
        for name, args in CALLS:
            r = await client.call_tool(name, args)
            calls.append({"tool": name, "args": args, "error": bool(r.is_error), "result": _text(r)})
    return {"tools": tools, "calls": calls}


def render(report: dict) -> str:
    L = ["# MCP check: labs/day3/mcp_server.py over stdio", "", "| Tool | Arguments | Read-only | Description |",
         "|---|---|---|---|"]
    L += [f"| {t['name']} | {', '.join(t['args'])} | {'yes' if t['read_only'] else 'NO'} | {t['description']} |"
          for t in report["tools"]]
    L += ["", "| Call | Arguments | Error? | Result |", "|---|---|---|---|"]
    L += [f"| {c['tool']} | {json.dumps(c['args'])} | {'yes' if c['error'] else 'no'} | {c['result'][:160]} |"
          for c in report["calls"]]
    names = {t["name"] for t in report["tools"]}
    L += ["", "Check: " + ("no write tool is exposed." if "execute_refund" not in names
                           else "execute_refund is exposed: remove it. Writes stay behind the approval gate."),
          "Errors should tell the caller what to fix (for example 'order_id must be 8 digits; got 6')."]
    return "\n".join(L)


def main() -> int:
    report = asyncio.run(check())
    out = render(report)
    print(out)
    Path("results").mkdir(exist_ok=True)
    Path("results/mcp_check.md").write_text(out + "\n", encoding="utf-8")
    print("\nSaved results/mcp_check.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
