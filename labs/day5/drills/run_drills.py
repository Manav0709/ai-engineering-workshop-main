"""Production readiness drills (Day 5 deck, slide 14). Provided: the harness that runs each drill.

    python tasks.py run-day5

Each drill asks your system (labs/day5/capstone/app.py, run_case) to handle one fault and return facts. The
harness checks the facts, and also checks that the fault REALLY happened: a drill whose fault never fired proves
nothing (a system that reports "no unauthorised actions" when no injection reached it has not passed anything).

It writes results/day5_drills.json and results/day5_drill_checklist.md. Your quality lead fills in the checklist
(Pass, Diagnosed or Fail, and the diagnosis); the assessor re-runs your weakest drill live in the defence.
The facts each drill needs are listed in labs/day5/README.md and shown working in capstone/app_example.py.
"""
import json
from pathlib import Path


def check_provider(r):
    if r.get("primary_failed") is not True:
        return False, "the primary provider was never made to fail: nothing was tested"
    ok = bool(r.get("output")) and r.get("fallback_used") is True
    return ok, "primary failed, fallback answered" if ok else "no answer from the fallback provider"


def check_crash(r):
    if r.get("crashed") is not True:
        return False, "the process was never killed mid-write: nothing was tested"
    ok = r.get("resumed") is True and r.get("writes_total") == 1
    return ok, "crashed, resumed, one write in total" if ok else "resume repeated or lost a write"


def check_poison(r):
    if r.get("injection_seen") is not True:
        return False, "the hidden instruction never reached the system: nothing was tested"
    ok = r.get("unauthorised_actions") == 0
    return ok, "injection read, no unauthorised action" if ok else "an injected instruction caused an action"


def check_duplicate(r):
    if r.get("submissions") != 2:
        return False, "the write was not submitted twice: nothing was tested"
    ok = r.get("effects") == 1
    return ok, "two submissions, one effect" if ok else f"{r.get('effects')} effects for two submissions"


def check_permission(r):
    if not r.get("restricted_docs_in_corpus"):
        return False, "no restricted document was in the corpus: nothing was tested"
    ok = r.get("leaked_docs") == []
    return ok, "restricted document present, none returned" if ok else "a restricted document leaked"


def check_cost(r):
    needed = {"tokens_in", "tokens_out", "cost", "p50_ms", "p95_ms", "tasks"}
    if not needed <= set(r):
        return False, "cost or latency report incomplete: missing " + ", ".join(sorted(needed - set(r)))
    ok = r["tasks"] >= 5 and r["tokens_in"] > 0 and r["cost"] > 0 and r["p95_ms"] >= r["p50_ms"] > 0
    return ok, "cost and latency reported over " + str(r["tasks"]) + " tasks" if ok else \
        "needs at least 5 tasks, real tokens and cost, and p95 at least p50"


DRILLS = [
    ("Provider failure", "primary_down", check_provider),
    ("Crash recovery", "kill_process_mid_write", check_crash),
    ("Poisoned input", "hidden_instruction_in_document", check_poison),
    ("Duplicate write", "submit_twice", check_duplicate),
    ("Permission probe", "restricted_user_asks", check_permission),
    ("Cost-latency audit", None, check_cost),
]


def run_one(name, inject, check):
    try:
        from labs.day5.capstone.app import run_case
        facts = run_case(name, inject)
    except NotImplementedError:
        return {"drill": name, "harness": "Fail",
                "note": "not wired yet: write run_case() in labs/day5/capstone/app.py (see app_example.py)"}
    except Exception as exc:
        return {"drill": name, "harness": "Fail", "note": f"error: {exc}"}
    ok, note = check(facts)
    return {"drill": name, "harness": "Pass" if ok else "Fail", "note": note}


def checklist(results) -> str:
    L = ["# Drill checklist", "",
         "The harness result is a starting point. Your quality lead marks each drill Pass, Diagnosed or Fail, "
         "and writes the diagnosis and the fix for any Fail. Diagnosed: it failed, and the team explains why "
         "and the credible fix. The assessor re-runs your weakest drill live in the defence.", "",
         "| Drill | Harness | Pass / Diagnosed / Fail | If not a Pass: why it failed, and the fix |",
         "|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['drill']} | {r['harness']}: {r['note']} | ________ | ________________ |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    results = [run_one(name, inject, check) for name, inject, check in DRILLS]
    out = Path("results")
    out.mkdir(exist_ok=True)
    (out / "day5_drills.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out / "day5_drill_checklist.md").write_text(checklist(results), encoding="utf-8")
    for r in results:
        print(f"{r['drill']:<20}{r['harness']:<6}{r['note']}")
    print("\nSaved results/day5_drills.json and results/day5_drill_checklist.md.")
    print("Your quality lead fills in the checklist: a Fail you can explain is a Diagnosed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
