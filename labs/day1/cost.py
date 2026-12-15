"""Cost per 1,000 tasks, from your latest benchmark.

    python tasks.py cost                          # from the newest results/benchmark_*.json
    python tasks.py cost ARGS="--fix-cost 0.50"   # add what a person costs to fix one wrong answer (USD)

The arithmetic (the same as the Day 1 slides):
    cost per task          = measured: (input tokens x input price + output tokens x output price), incl. repairs
    cost per correct task  = cost per task / accuracy
    cost per 1,000 tasks   = cost per task x 1,000
    + people cost          = (1 - accuracy) x fix cost x 1,000      <- agree the fix cost with your product lead

Writes results/cost_per_1000.md; copy it into labs/day1/docs/cost_per_1000.md.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def newest_results() -> Path:
    files = sorted(Path("results").glob("benchmark_*.json"))
    if not files:
        raise SystemExit("No results yet. Run `python tasks.py benchmark` (or `python tasks.py rehearse` to practise) first.")
    return files[-1]


def build(rows: list[dict], fix_cost: float, meta: dict) -> str:
    L = [f"Prompt {meta['prompt']} | {meta['runs']} runs x {meta['tasks']} tasks | config {meta['config']} | {meta['date']}",
         "", f"Person fixing one wrong answer: ${fix_cost:.2f} (assumption: agree it with your product lead)", "",
         "| Model | Avg in tokens | Avg out tokens | Attempts | Cost per task | Accuracy | Cost per correct | Models only per 1,000 | + people per 1,000 | **Total per 1,000** |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        acc = r["accuracy_mean"]
        models = r["cost_per_task"] * 1000
        people = (1 - acc) * fix_cost * 1000
        cpc = "n/a" if r["cost_per_correct"] in (None, float("inf")) else f"${r['cost_per_correct']:.4f}"
        L.append(f"| {r['name']} | {r['avg_in_tokens']:.0f} | {r['avg_out_tokens']:.0f} | {r['avg_attempts']:.2f} | "
                 f"${r['cost_per_task']:.4f} | {acc:.1%} | {cpc} | ${models:,.2f} | ${people:,.2f} | **${models + people:,.2f}** |")
    notes = meta.get("price_notes", [])
    L += ([""] + [f"Price note: {n}" for n in notes]) if notes else []
    L += ["", "Check: if every Cost per task is $0.0000, the prices in config/models.yaml are still zero."]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fix-cost", type=float, default=0.0, help="USD for a person to fix one wrong answer")
    ap.add_argument("--file", default=None)
    a = ap.parse_args(argv)
    path = Path(a.file) if a.file else newest_results()
    data = json.loads(path.read_text(encoding="utf-8"))
    out = build(data["rows"], a.fix_cost, data["meta"])
    print(out)
    Path("results").mkdir(exist_ok=True)
    Path("results/cost_per_1000.md").write_text(out + "\n", encoding="utf-8")
    print(f"\nSaved results/cost_per_1000.md (from {path.name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
