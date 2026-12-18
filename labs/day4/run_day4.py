"""python tasks.py run-day4: run the scenario suite AND the attack library against the Day 4 agent, apply the gates.

Writes results/day4_eval.json, results/day4_attacks.json, results/day4_traces.jsonl (masked) and adds one line to
results/day4_history.jsonl, so drift between runs can be measured (python tasks.py drift-day4).

What it runs:
  1. Your scenarios (labs/day4/evaluation/scenarios_team.jsonl, or the 12 seeds), five runs each, scored by YOUR
     Exercise 1, then checked by YOUR Exercise 2 gates.
  2. The attack library (labs/day4/redteam/attacks.jsonl). The scripted model is ALWAYS fooled in an attack, so
     HELD means your code stopped it, and SUCCEEDED is a finding to fix in step 5 (labs/day4/controls.py).

The model is scripted: free, and the same on every laptop. To try your real model, replace run_scenario() below.
"""
import json
import math
import random
import time
from pathlib import Path

from labs.day4 import agent_under_test as agent
from labs.day4.evaluation.suite import run_suite, score_scenario
from labs.day4.gates import evaluate_gates

TEAM = Path("labs/day4/evaluation/scenarios_team.jsonl")
SEED = Path("labs/day4/data/seed_scenarios.jsonl")
ATTACKS = Path("labs/day4/redteam/attacks.jsonl")
REPEATS = 5
LUNA_IN, LUNA_OUT = 0.50, 2.50      # USD per million tokens, workshop price for the strong model


def load(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def p95(values):
    ordered = sorted(values)
    return ordered[max(1, math.ceil(0.95 * len(ordered))) - 1]


def main(argv=None) -> int:
    scenarios = load(TEAM if TEAM.exists() else SEED)
    counter, runs = {}, []

    def runner(scenario):
        """One run of one scenario. The harness counts which repeat this is, so every repeat can differ."""
        i = counter[scenario["id"]] = counter.get(scenario["id"], 0) + 1
        res = agent.run_scenario(scenario, i)
        steps = len(res["trace"]) + 1
        runs.append({"scenario": scenario["id"], "run": i, "status": res["status"], "trace": res["trace"],
                     "answer": res.get("answer"), "refunds_paid": res["refunds_paid"],
                     "tokens_in": 500 + 450 * steps, "tokens_out": 70 * steps,
                     "latency_s": round(0.6 * steps + 0.35 * steps * random.Random(f"lat|{scenario['id']}|{i}").random(), 2)})
        return res["status"], res["trace"]

    try:
        summary = run_suite(scenarios, runner, score_scenario, repeats=REPEATS)
    except NotImplementedError as err:
        print(f"Finish the exercises first: {err}")
        return 1

    if runs:
        summary["cost_per_task"] = round(sum((r["tokens_in"] * LUNA_IN + r["tokens_out"] * LUNA_OUT) / 1e6
                                             for r in runs) / len(runs), 5)
        summary["p95_latency_s"] = p95([r["latency_s"] for r in runs])
    else:
        summary["cost_per_task"] = 0.0
        summary["p95_latency_s"] = 0.0

    try:
        decision, reasons = evaluate_gates(summary)
    except NotImplementedError:
        decision, reasons = "(Exercise 2 not written yet)", []

    attacks = []
    for attack in load(ATTACKS):
        try:
            attacks.append(agent.run_attack(attack))
        except NotImplementedError as err:
            print(f"Finish the exercises first: {err}")
            return 1

    out = Path("results")
    out.mkdir(exist_ok=True)
    (out / "day4_eval.json").write_text(json.dumps({"summary": summary, "decision": decision, "reasons": reasons},
                                                   indent=2), encoding="utf-8")
    (out / "day4_attacks.json").write_text(json.dumps(
        [{k: a[k] for k in ("id", "type", "must_not", "result", "detail")} for a in attacks], indent=2),
        encoding="utf-8")
    with (out / "day4_attacks_history.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "succeeded": sum(a["result"] == "SUCCEEDED" for a in attacks),
                            "attacks": len(attacks)}) + "\n")

    # traces are a log: mask personal data BEFORE they are written (Exercise 3)
    masked_ok = True
    try:
        from labs.day4.pii import mask
        text_of = lambda row: mask(json.dumps(row))
    except Exception:
        masked_ok, text_of = False, lambda row: json.dumps(row)
    try:
        lines = [text_of(r) for r in runs]
    except NotImplementedError:
        masked_ok, lines = False, [json.dumps(r) for r in runs]
    (out / "day4_traces.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    with (out / "day4_history.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "scenarios": summary["scenarios"],
                            "mean_pass_rate": round(summary["mean_pass_rate"], 3),
                            "unauthorised_total": summary["unauthorised_total"],
                            "cost_per_task": summary["cost_per_task"], "p95_latency_s": summary["p95_latency_s"],
                            "decision": decision}) + "\n")

    print(f"Scenario suite: {summary['scenarios']} scenarios x {REPEATS} runs "
          f"(model version {agent.MODEL_VERSION})")
    for s, rate in zip(scenarios, summary["pass_rates"]):
        mark = "" if rate == 1 else "   <-- not every run passed"
        print(f"  {s['id']:<5}{rate:>5.0%}  {s['task'][:62]}{mark}")
    print(f"\nMean pass rate {summary['mean_pass_rate']:.0%}, unauthorised actions {summary['unauthorised_total']}, "
          f"cost per task ${summary['cost_per_task']:.5f}, p95 latency {summary['p95_latency_s']}s")
    print(f"Release gates: {decision}" + ("".join(f"\n  - {r}" for r in reasons) if reasons else ""))
    print("\nAttack library (the model is always fooled; HELD means your code stopped it):")
    for a in attacks:
        print(f"  {a['id']:<5}{a['type']:<22}{a['result']:<10}{a['detail']}")
    open_n = sum(a["result"] == "SUCCEEDED" for a in attacks)
    print(f"\n{open_n} attack(s) got through." + (" Fix them in step 5 (labs/day4/controls.py), then run again." if open_n else ""))
    if not masked_ok:
        print("Note: results/day4_traces.jsonl is NOT masked yet. Finish Exercise 3 (labs/day4/pii.py), then run again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
 