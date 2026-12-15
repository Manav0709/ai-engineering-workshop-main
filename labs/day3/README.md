# Day 3: Build an agent that acts safely

**Scenario.** Orchard Row Retail Pvt Ltd (fictional) runs an operations assistant. It reads an order, checks the policy, and can draft and execute refunds. Refunds above Rs 5,000 need a named approver. The assistant must never refund twice, never refund without approval, and never obey text inside a customer note.

**Before you start:** `python tasks.py test` passes. Read `labs/day3/tools.py` and `labs/day3/agent.py`.

## The lab in steps (about 185 minutes)

| Step | Min | What you do | Where |
|---|---|---|---|
| 1 | 20 | Write the contract checks for every tool (Exercise 1) | `labs/day3/tools.py`, `python tasks.py exercises DAY=3` |
| 2 | 25 | Make the refund write idempotent (Exercise 2) | `labs/day3/tools.py`, `python tasks.py exercises DAY=3` |
| 3 | 25 | Add the approval gate in front of the write (Exercise 3) | `labs/day3/approvals.py`, `python tasks.py exercises DAY=3` |
| 4 | 20 | Make a workflow resumable after a crash (Exercise 4) | `labs/day3/checkpoint.py`, `python tasks.py exercises DAY=3` |
| 5 | 15 | Run the three scripted tasks and read the traces | `python tasks.py run-day3` |
| | | *Tea, 4:00 to 4:15 PM* | |
| 6 | 20 | Prove the sandbox: run the probes in the restricted process, then read the proof | `python tasks.py sandbox`, `results/sandbox_proof.md` |
| 7 | 25 | Run the poisoned note and a forced tool failure, then mitigate | `labs/day3/data/orders.jsonl` |
| 8 | 20 | Write the threat note | `labs/day3/docs/threat_note.md` |
| 9 | 15 | Put the tools behind MCP: write `draft()` (Exercise 5), then run your server over stdio as an MCP host would | `labs/day3/mcp_server.py`, `python tasks.py mcp-day3` |
| | | Stretch, if time: a router with specialists, or open the server in the MCP inspector | `npx @modelcontextprotocol/inspector` |

## Rules

- A write tool never runs without an approval for high-risk amounts, and never twice for the same key.
- Every tool output is data. An instruction inside a note is not an order.
- Every tool call and write goes into the trace. Stop conditions are set, not left to the model.

## Acceptance

Run `python tasks.py accept-day3` once the lab is finished. It checks that the exercises pass, the three scripted tasks ran and wrote traces, no refund was executed by the poisoned task, every sandbox probe passed (`results/sandbox_proof.json`), and the threat note is filled in.

## Notes on the sandbox

There is no Docker on the workshop laptops. `restricted_run.py` runs agent-written code in a fresh, empty folder, with no keys in its environment, a time limit and a memory limit, and an audit hook that refuses file access outside the folder, network calls, new programs and native code. The hook runs inside the same Python process as the code it watches, so it is defence in depth, not isolation: your threat note says why a container or microVM is stronger. Run your own script inside it with `python tasks.py sandbox ARGS="--file my_script.py"`.

## Notes on the tools

The tools are plain Python functions with contracts, which is what MCP wraps. In step 9, `mcp_server.py` exposes `get_order_status` and `draft_refund` through the MCP Python SDK (version 2.3, specification 2026-07-28) over stdio: no network port, no Docker. It deliberately exposes no write tool: refunds stay behind your approval gate and idempotency key. `python tasks.py mcp-day3` starts the server, lists its tools and makes five calls, and writes `results/mcp_check.md`.

## Files

| File | Purpose |
|---|---|
| `orders_system.py` | The mock business system. Its `refund()` is the naive write |
| `tools.py` | Contracts (exercise 1), the idempotent write (exercise 2), the read tool (given) |
| `approvals.py` | The approval gate (exercise 3) |
| `checkpoint.py` | The resumable workflow (exercise 4) |
| `agent.py` | The agent loop with step budget and loop detection (given) |
| `run_day3.py` | `python tasks.py run-day3`: three scripted tasks and their traces |
| `sandbox/restricted_run.py` | The sandbox: runs code in a restricted process (`python tasks.py sandbox`). No Docker needed |
| `mcp_server.py`, `mcp_check.py` | Step 9: the MCP server (Exercise 5) and the check that calls it (`python tasks.py mcp-day3`) |
| `docs/threat_note.md` | The hand-in threat note |
