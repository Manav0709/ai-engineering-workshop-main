"""Demo: save state after every step, resume after a crash, never repeat a completed write (Day 3 deck, slides 20 and 23).

    python tasks.py demo-checkpoint

The process dies after the refund is drafted. The second run resumes from the checkpoint and
runs only the steps that did not finish. Each step's side effect happens exactly once.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

STEPS = ["classify", "check_policy", "draft_refund", "approve", "execute_refund"]


def run(state_path: Path, executed: list[str], crash_after: str | None = None) -> None:
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"done": []}
    for name in STEPS:
        if name in state["done"]:
            continue                                   # already done: do not repeat the side effect
        executed.append(name)                          # the side effect happens here
        state["done"].append(name)
        state_path.write_text(json.dumps(state), encoding="utf-8")       # checkpoint after every step
        if name == crash_after:
            raise RuntimeError("process killed")


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    path = Path(tempfile.gettempdir()) / "aiw_day3_checkpoint_demo.json"
    path.unlink(missing_ok=True)
    executed: list[str] = []
    try:
        run(path, executed, crash_after="draft_refund")
    except RuntimeError as err:
        print("first run:", err, "| executed so far:", executed)
    run(path, executed)
    print("after resume, executed:", executed)
    print("each step ran once:", len(executed) == len(set(executed)) == len(STEPS))
    path.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
