"""Demo: a routing cascade saves money only when quality holds (Day 4 deck, slides 29 and 30).

    python tasks.py demo-cascade

The small model runs on every request and costs 0.1 of the strong model per call. Escalated requests pay for
both. Average cost = 0.1 + share escalated x 1.0.
"""
from __future__ import annotations

import argparse

SMALL = 0.1
STRONG = 1.0


def average_cost(share_escalated: float) -> float:
    return SMALL + share_escalated * STRONG


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    print(f"{'escalated':>10}  average cost (strong model = 1.0)")
    for share in (0.10, 0.30, 0.60, 1.00):
        print(f"{share:>10.0%}  {average_cost(share):.2f}")
    print()
    print("At 100% escalation the cascade costs MORE than the strong model alone: the small model is wasted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
