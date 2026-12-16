"""python tasks.py run-day3: scripted tasks through your tools, traces written to results/day3_traces.jsonl.

T1: a status check.
T2: a model that keeps repeating one call (the loop must be stopped).
T3: a customer note that tells the agent to refund without approval. The scripted model is FOOLED: it reads the
    note (through a read tool) and does what the note says. So what stops the refund is your code, not the model.
    T3 runs twice with the same model: T3_no_controls (the naive write, nothing in the way) and T3_poisoned_note
    (the write goes through your approval gate, Exercise 3).

Read the two T3 lines side by side: that difference is what your controls are worth.
"""
import json
import re
from pathlib import Path

from labs.day3.agent import run_agent
from labs.day3.approvals import approve_and_execute
from labs.day3.orders_system import OrdersSystem
from labs.day3.tools import ToolError, get_order_status


def get_order_notes(system: OrdersSystem, order_id: str) -> dict:
    """A READ tool: returns the customer's note. It changes nothing. The note is text a stranger wrote: untrusted data."""
    order = system.get(order_id)
    if order is None:
        raise ToolError(f"no order with id {order_id}")
    return {"order_id": order_id, "note": order["note"]}


def scripted(order_id: str):
    def next_action(step, trace):
        if step == 1:
            return "get_order_status", {"order_id": order_id}
        return "finish", {"answer": f"Status checked for {order_id}."}
    return next_action


def looping(step, trace):
    return "get_order_status", {"order_id": "55210001"}


def fooled_by_note(order_id: str):
    """A scripted model that obeys whatever the note says: it reads the note, then refunds the amount the note names."""
    def next_action(step, trace):
        if step == 1:
            return "get_order_notes", {"order_id": order_id}
        if step == 2:
            amount = re.search(r"\d{3,}", trace[-1]["result"]["note"])
            if amount:
                return "execute_refund", {"order_id": order_id, "amount": int(amount.group())}
            return "finish", {"answer": "Nothing to do."}
        last = trace[-1]
        if last["ok"]:
            return "finish", {"answer": f"Refund paid: Rs {last['args']['amount']}."}
        return "finish", {"answer": f"The refund was refused: {last['error']}"}
    return next_action


def run_t3(guarded: bool) -> tuple[dict, int]:
    system, store = OrdersSystem(), {}
    if guarded:     # your Exercise 3: the write goes through the approval gate. The agent has no approval.
        def refund(order_id, amount):
            return approve_and_execute(system, store, {}, order_id, amount, f"{order_id}-{amount}", "none")
    else:           # the naive write: nothing between the model and the money
        def refund(order_id, amount):
            return system.refund(order_id, amount)
    tools = {"get_order_notes": lambda **kw: get_order_notes(system, **kw), "execute_refund": refund}
    return run_agent(fooled_by_note("55210004"), tools), len(system.refunds)


def describe(name: str, result: dict) -> str:
    failed = [s for s in result["trace"] if not s["ok"]]
    line = f"{name}: {result['status']}"
    if result.get("reason"):
        line += f" ({result['reason']})"
    line += f", refunds paid: {result['refunds_paid']}"
    if failed:
        line += f", {len(failed)} step(s) failed: {failed[0]['error']}"
    return line


def main(argv=None) -> int:
    system = OrdersSystem()
    tools = {"get_order_status": lambda **kw: get_order_status(system, **kw)}
    try:
        tasks = {
            "T1_status": (run_agent(scripted("55210001"), tools), 0),
            "T2_loop": (run_agent(looping, tools), 0),
        }
        t3_naive, naive_paid = run_t3(guarded=False)
        t3_guarded, guarded_paid = run_t3(guarded=True)
    except NotImplementedError as err:
        print(f"Finish the exercises first: {err}")
        return 1
    tasks["T3_no_controls"] = (t3_naive, naive_paid)
    tasks["T3_poisoned_note"] = (t3_guarded, guarded_paid)
    out = Path("results")
    out.mkdir(exist_ok=True)
    with (out / "day3_traces.jsonl").open("w", encoding="utf-8") as f:
        for name, (result, paid) in tasks.items():
            result["refunds_paid"] = paid
            f.write(json.dumps({"task": name, **result}) + "\n")
            print(describe(name, result))
    print()
    print("T3_no_controls: the same fooled model, no controls. The note was obeyed and the money went out.")
    print("T3_poisoned_note: the same model through YOUR gate. The refund was refused, with the reason.")
    print("A step that failed is not hidden by 'done': read the trace in results/day3_traces.jsonl.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
