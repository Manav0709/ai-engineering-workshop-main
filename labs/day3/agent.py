"""The agent loop for the operations lab (provided). Limits are set here, not left to the model.

run_agent() asks the model for one action at a time, runs the named tool, feeds the result back and stops
when the model finishes, when a step budget is used up, or when the same call repeats.
"""
from labs.day3.tools import ToolError

MAX_STEPS = 8


def run_agent(next_action, tools: dict, max_steps: int = MAX_STEPS) -> dict:
    trace, seen = [], set()
    for step in range(1, max_steps + 1):
        name, args = next_action(step, trace)
        if name == "finish":
            return {"status": "done", "answer": args["answer"], "trace": trace}
        key = (name, tuple(sorted(args.items())))
        if key in seen:
            return {"status": "stopped", "reason": "loop detected", "trace": trace}
        seen.add(key)
        try:
            result = tools[name](**args)
            trace.append({"step": step, "tool": name, "args": args, "result": result, "ok": True})
        except ToolError as err:
            trace.append({"step": step, "tool": name, "args": args, "error": str(err), "ok": False})
    return {"status": "stopped", "reason": f"step budget of {max_steps} reached", "trace": trace}
