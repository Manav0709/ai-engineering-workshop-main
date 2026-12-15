"""Demo: an agent is a model in a loop, and every loop needs limits (Day 3 deck, slides 4 to 6 and 8).

    python tasks.py demo-loop                  # a normal run: look up an order, then answer
    python tasks.py demo-loop ARGS="--loop"    # the agent repeats the same call: loop detection stops it

Offline: a scripted 'model' stands in for the real one, so the loop itself is what you see.
"""
from __future__ import annotations

import argparse

TOOLS = {
    "get_order_status": lambda order_id: {"order_id": order_id, "status": "shipped", "date": "12 Nov"},
}


def run_agent(next_action, tools: dict, max_steps: int = 8) -> dict:
    """The whole agent: ask the model for an action, run the tool, feed the result back, repeat."""
    trace, seen = [], set()
    for step in range(1, max_steps + 1):
        name, args = next_action(step)
        if name == "finish":
            return {"status": "done", "answer": args["answer"], "trace": trace}
        key = (name, tuple(sorted(args.items())))
        if key in seen:
            return {"status": "stopped", "reason": "loop detected: same tool and arguments repeated", "trace": trace}
        seen.add(key)
        trace.append({"step": step, "tool": name, "args": args, "result": tools[name](**args)})
    return {"status": "stopped", "reason": f"step budget of {max_steps} reached", "trace": trace}


def scripted_ok(step: int):
    if step == 1:
        return "get_order_status", {"order_id": "55210001"}
    return "finish", {"answer": "Order 55210001 shipped on 12 Nov. No refund is needed."}


def scripted_loop(step: int):
    return "get_order_status", {"order_id": "55210001"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--loop", action="store_true", help="use the looping script")
    args = parser.parse_args(argv)
    result = run_agent(scripted_loop if args.loop else scripted_ok, TOOLS, max_steps=8)
    for t in result["trace"]:
        print(f"step {t['step']}: {t['tool']}({t['args']}) -> {t['result']}")
    print("status:", result["status"])
    print(result.get("answer") or result.get("reason"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
