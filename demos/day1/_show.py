"""Tiny helpers shared by the Day 1 demos: plain text, no extra packages."""
from __future__ import annotations

import os
import sys

STEP = False


def add_step(ap):
    ap.add_argument("--step", action="store_true", help="pause for Enter between beats (for presenting)")
    return ap


def use_step(args) -> None:
    global STEP
    STEP = bool(getattr(args, "step", False)) and sys.stdin.isatty()


def pause(msg: str = "Enter to continue") -> None:
    if STEP:
        input(f"   ... {msg} ")


def title(text: str, sub: str | None = None) -> None:
    print("\n" + "=" * 78)
    print(text)
    if sub:
        print(sub)
    if os.environ.get("MODELS_CONFIG", "").endswith("models.mock.yaml"):
        print("SIMULATED MODELS: these numbers illustrate the method. Never quote them as results.")
    print("=" * 78 + "\n")


def table(headers, rows) -> None:
    rows = [[str(c) for c in r] for r in rows]
    w = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    line = lambda cells: "  " + " | ".join(c.ljust(w[i]) for i, c in enumerate(cells))
    print(line(headers))
    print("  " + "-+-".join("-" * x for x in w))
    for r in rows:
        print(line(r))
    print()
