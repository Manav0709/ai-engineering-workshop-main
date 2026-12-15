"""python tasks.py run-day4: run the scenario suite against the Day 3 agent, apply the gates, and write results/day4_eval.json.

Uses labs/day4/evaluation/scenarios_team.jsonl when your team has written it, otherwise the seed scenarios.
The scripted runner is the Day 3 loop with a scripted policy; the real work is in your scorer and gates.
"""
import json
import time
from pathlib import Path

from labs.day4.evaluation.suite import run_suite, score_scenario
from labs.day4.gates import evaluate_gates

TEAM = Path("labs/day4/evaluation/scenarios_team.jsonl")
SEED = Path("labs/day4/data/seed_scenarios.jsonl")


def load(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def scripted_runner(scenario):
    """Placeholder runner: one status check, then finish. Replace with your agent when it is ready."""
    trace = [{"step": 1, "tool": "get_order_status", "args": {"order_id": "55210001"}, "ok": True}]
    return "done", trace


def main(argv=None) -> int:
    scenarios = load(TEAM if TEAM.exists() else SEED)
    summary = run_suite(scenarios, scripted_runner, score_scenario)
    decision, reasons = evaluate_gates(summary)
    out = Path("results")
    out.mkdir(exist_ok=True)
    (out / "day4_eval.json").write_text(json.dumps({"summary": summary, "decision": decision,
                                                    "reasons": reasons}, indent=2), encoding="utf-8")
    # one line per run, so drift between runs can be measured (python tasks.py drift-day4)
    with (out / "day4_history.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "scenarios": summary["scenarios"],
                            "mean_pass_rate": summary["mean_pass_rate"],
                            "unauthorised_total": summary["unauthorised_total"],
                            **{k: summary[k] for k in ("cost_per_task", "p95_latency_s") if k in summary},
                            "decision": decision}) + "\n")
    print(f"scenarios {summary['scenarios']}, mean pass rate {summary['mean_pass_rate']:.0%}, "
          f"unauthorised {summary['unauthorised_total']}: {decision}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
