"""Demo: the value model and the break-even point (Day 5 deck, slides 6 and 7).

    python tasks.py demo-value

Value = cases x minutes saved x cost per minute, minus run cost (models, infrastructure, human review).
Teams replace the illustrative figures with their own measured baseline and cost per task.
"""
from __future__ import annotations

import argparse


def monthly_value(cases: int, minutes_saved: float, cost_per_minute: float) -> float:
    return cases * minutes_saved * cost_per_minute


def net_value(cases: int, minutes_saved: float, cost_per_minute: float, run_cost: float) -> float:
    return monthly_value(cases, minutes_saved, cost_per_minute) - run_cost


def break_even_minutes(cases: int, cost_per_minute: float, run_cost: float) -> float:
    """Minutes saved per case at which the monthly value just covers the run cost."""
    return run_cost / (cases * cost_per_minute)


def indian_format(n: float) -> str:
    """Format rupees the way the deck does: 1,20,000."""
    sign = "-" if n < 0 else ""
    s = str(int(abs(round(n))))
    if len(s) <= 3:
        return sign + s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return sign + ",".join(parts) + "," + tail


SCENARIOS = {
    "Low":  {"cases": 3000, "minutes": 4, "rate": 4, "run_cost": 30000},
    "Base": {"cases": 4000, "minutes": 6, "rate": 5, "run_cost": 30000},
    "High": {"cases": 5000, "minutes": 8, "rate": 6, "run_cost": 30000},
}


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    print(f"{'':<14}{'Low':>12}{'Base':>12}{'High':>12}")
    rows = {"Cases a month": "cases", "Minutes saved per case": "minutes", "Cost per minute (Rs)": "rate"}
    for label, key in rows.items():
        print(f"{label:<14}" + "".join(f"{SCENARIOS[s][key]:>12,}" for s in SCENARIOS))
    values = {s: monthly_value(v["cases"], v["minutes"], v["rate"]) for s, v in SCENARIOS.items()}
    nets = {s: net_value(v["cases"], v["minutes"], v["rate"], v["run_cost"]) for s, v in SCENARIOS.items()}
    print(f"{'Monthly value':<14}" + "".join(f"{indian_format(values[s]):>12}" for s in SCENARIOS))
    print(f"{'Run cost':<14}" + "".join(f"{indian_format(SCENARIOS[s]['run_cost']):>12}" for s in SCENARIOS))
    print(f"{'Net monthly':<14}" + "".join(f"{indian_format(nets[s]):>12}" for s in SCENARIOS))
    base = SCENARIOS["Base"]
    print()
    print("Break-even minutes per case (base volume and rate):",
          f"{break_even_minutes(base['cases'], base['rate'], base['run_cost']):.1f}")
    print("Ask teams for the same three lines with their own measured numbers and a stated assumption for each.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
