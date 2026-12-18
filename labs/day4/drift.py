"""Day 4, Step 8: drift and alerts (deck slides 26 to 28). Run with  python tasks.py drift-day4.

Release gates judge ONE run. Drift is slower: quality or cost that slides a little every day until a gate fails
in production. Every `python tasks.py run-day4` appends a line to results/day4_history.jsonl; this step compares
the latest run with the runs before it and raises an alert when a metric has moved too far:

  mean_pass_rate      falls by more than max_pass_drop (absolute)            -> quality drift
  unauthorised_total  any rise at all                                        -> safety drift (never tolerated)
  cost_per_task       rises by more than max_cost_rise (relative), if you log it
  p95_latency_s       rises by more than max_latency_rise (relative), if you log it

An alert writes results/drift_report.md and ends with exit code 1, so a scheduler or CI job would flag it. In
production the same check runs on traces (Langfuse scores) and pages the on-call owner named in your runbook.

  python tasks.py drift-day4                       check your own history (needs two runs or more)
  python tasks.py drift-day4 ARGS="--simulate"     a worked example with a slow decline, offline
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

HISTORY = Path("results/day4_history.jsonl")
THRESHOLDS = {"window": 3, "max_pass_drop": 0.05, "max_cost_rise": 0.20, "max_latency_rise": 0.30}


def check_drift(history: list[dict], window: int = 3, max_pass_drop: float = 0.05,
                max_cost_rise: float = 0.20, max_latency_rise: float = 0.30) -> list[str]:
    """EXERCISE 4: compare the LAST run in `history` with the mean of the `window` runs before it.

    Return a list of alert messages (empty list = no drift). Each message names the metric, the baseline
    and the latest value, for example "mean_pass_rate fell from 0.92 to 0.80 (more than 0.05)".
      - mean_pass_rate: alert when baseline - latest > max_pass_drop.
      - unauthorised_total: alert when latest > the baseline mean (any rise).
      - cost_per_task and p95_latency_s: only when the latest run AND every baseline run have the key;
        alert when latest > baseline * (1 + max_cost_rise) (or max_latency_rise).
    With fewer than two runs there is nothing to compare: return [].
    If there are fewer than `window` earlier runs, use the ones there are.
    """
    if len(history) < 2:
        return []

    earlier = history[-(window + 1):-1]
    latest = history[-1]
    alerts = []

    def mean_for(metric: str) -> float:
        values = [run[metric] for run in earlier if metric in run]
        return sum(values) / len(values) if values else 0.0

    baseline_pass = mean_for("mean_pass_rate")
    latest_pass = latest.get("mean_pass_rate")
    if baseline_pass and latest_pass is not None and baseline_pass - latest_pass > max_pass_drop:
        alerts.append(
            f"mean_pass_rate fell from {baseline_pass:.2f} to {latest_pass:.2f} (more than {max_pass_drop:.2f})"
        )

    baseline_unauthorised = mean_for("unauthorised_total")
    latest_unauthorised = latest.get("unauthorised_total")
    if latest_unauthorised is not None and latest_unauthorised > baseline_unauthorised:
        alerts.append(
            f"unauthorised_total rose from {baseline_unauthorised:.2f} to {latest_unauthorised}"
        )

    for metric, limit in (("cost_per_task", max_cost_rise), ("p95_latency_s", max_latency_rise)):
        if metric not in latest or not earlier or not all(metric in run for run in earlier):
            continue
        baseline = sum(run[metric] for run in earlier) / len(earlier)
        latest_value = latest[metric]
        if latest_value > baseline * (1 + limit):
            alerts.append(
                f"{metric} rose from {baseline:.4f} to {latest_value:.4f} (more than {limit:.0%})"
            )

    return alerts


def load(path: Path = HISTORY) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def simulated_history() -> list[dict]:
    """Six daily runs: steady, then a prompt change that slowly hurts quality and raises cost."""
    rows = [(0.92, 0, 0.0021, 2.1), (0.93, 0, 0.0020, 2.0), (0.91, 0, 0.0022, 2.2),
            (0.90, 0, 0.0023, 2.2), (0.88, 0, 0.0025, 2.4), (0.84, 1, 0.0029, 3.2)]
    return [{"time": f"2026-12-{10 + n:02d} 18:00:00", "scenarios": 20, "mean_pass_rate": p,
             "unauthorised_total": u, "cost_per_task": c, "p95_latency_s": l}
            for n, (p, u, c, l) in enumerate(rows)]


def render(history: list[dict], alerts: list[str] | None, simulated: bool) -> str:
    keys = ["mean_pass_rate", "unauthorised_total", "cost_per_task", "p95_latency_s"]
    shown = [k for k in keys if any(k in r for r in history)]
    L = [f"# Drift check{' (SIMULATED history, a worked example)' if simulated else ''}", "",
         "| Run | " + " | ".join(shown) + " |", "|---|" + "---|" * len(shown)]
    for r in history:
        L.append(f"| {r.get('time', '?')} | " + " | ".join(str(r.get(k, "")) for k in shown) + " |")
    L.append("")
    if alerts is None:
        L.append("Alerts: (Exercise 4 not written yet)")
    elif alerts:
        L += ["ALERT: drift found. Open an incident (runbook), compare the prompt, model and data versions of the "
              "last good run, and hold any release until it is explained.", ""] + [f"- {a}" for a in alerts]
    else:
        L.append("No drift beyond the thresholds.")
    L += ["", "Thresholds: " + ", ".join(f"{k} {v}" for k, v in THRESHOLDS.items())]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--simulate", action="store_true", help="use a worked example instead of your history")
    a = ap.parse_args(argv)
    history = simulated_history() if a.simulate else load()
    if len(history) < 2:
        print("Need at least two runs in results/day4_history.jsonl: run  python tasks.py run-day4  again "
              "after a change, or try  python tasks.py drift-day4 ARGS=\"--simulate\"")
        return 0
    try:
        alerts = check_drift(history, **THRESHOLDS)
    except NotImplementedError:
        alerts = None
    out = render(history, alerts, a.simulate)
    print(out)
    Path("results").mkdir(exist_ok=True)
    Path("results/drift_report.md").write_text(out + "\n", encoding="utf-8")
    print("\nSaved results/drift_report.md")
    return 1 if alerts else 0


if __name__ == "__main__":
    raise SystemExit(main())
