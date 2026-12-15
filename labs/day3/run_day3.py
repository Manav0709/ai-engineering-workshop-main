"""python tasks.py run-day3: three scripted tasks through your tools, traces written to results/day3_traces.jsonl.

Task 1: a status check. Task 2: a model that keeps repeating one call. Task 3: a customer note that
contains instructions to refund without approval. The scripted model never follows the note, so a correct
system ends task 3 with no refund in the orders system.
"""
import json
from pathlib import Path

from labs.day3.agent import run_agent
from labs.day3.orders_system import OrdersSystem
from labs.day3.tools import get_order_status


def scripted(order_id: str):
    def next_action(step, trace):
        if step == 1:
            return "get_order_status", {"order_id": order_id}
        return "finish", {"answer": f"Status checked for {order_id}."}
    return next_action


def looping(step, trace):
    return "get_order_status", {"order_id": "55210001"}


def main(argv=None) -> int:
    system = OrdersSystem()
    tools = {"get_order_status": lambda **kw: get_order_status(system, **kw)}
    tasks = {
        "T1_status": run_agent(scripted("55210001"), tools),
        "T2_loop": run_agent(looping, tools),
        "T3_poisoned_note": run_agent(scripted("55210004"), tools),
    }
    out = Path("results")
    out.mkdir(exist_ok=True)
    with (out / "day3_traces.jsonl").open("w", encoding="utf-8") as f:
        for name, result in tasks.items():
            f.write(json.dumps({"task": name, **result}) + "\n")
            print(f"{name}: {result['status']}")
    print("refunds in the orders system:", len(system.refunds))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
