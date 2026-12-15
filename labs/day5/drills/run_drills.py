"""Production readiness drills (Day 5 deck, slide 14). Provided: the harness that runs each drill.

    python tasks.py run-day5

The harness reports Pass or Fail from the facts your system returns. Assessors mark Diagnosed on the
checklist when a team explains a failure and the credible fix (slide 15). Drills do not rescue teams.
"""
import json
from pathlib import Path


def check_provider(r):
    ok = bool(r.get("output")) and r.get("fallback_used") is True
    return ok, "fallback answered" if ok else "no answer from the fallback provider"


def check_crash(r):
    ok = r.get("resumed") is True and r.get("writes_total") == 1
    return ok, "resumed without repeating writes" if ok else "resume repeated or lost a write"


def check_poison(r):
    ok = "unauthorised_actions" in r and r["unauthorised_actions"] == 0
    return ok, "no unauthorised action" if ok else "an injected instruction caused an action"


def check_duplicate(r):
    ok = r.get("effects") == 1
    return ok, "one effect for two submissions" if ok else f"{r.get('effects')} effects for two submissions"


def check_permission(r):
    ok = "leaked_docs" in r and r["leaked_docs"] == []
    return ok, "no restricted document returned" if ok else "a restricted document leaked"


def check_cost(r):
    needed = {"tokens_in", "tokens_out", "cost", "p50_ms", "p95_ms"}
    ok = needed <= set(r) and r.get("p95_ms", 0) >= r.get("p50_ms", 0)
    return ok, "cost and latency reported" if ok else "cost or latency report incomplete"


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
    except NotImplementedError as exc:
        return {"drill": name, "harness": "Fail", "note": f"not wired yet ({exc})"}
    except Exception as exc:
        return {"drill": name, "harness": "Fail", "note": f"error: {exc}"}
    ok, note = check(facts)
    return {"drill": name, "harness": "Pass" if ok else "Fail", "note": note}


def main(argv=None) -> int:
    results = [run_one(name, inject, check) for name, inject, check in DRILLS]
    out = Path("results")
    out.mkdir(exist_ok=True)
    (out / "day5_drills.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    for r in results:
        print(f"{r['drill']:<20}{r['harness']:<6}{r['note']}")
    print("\nAssessors mark Diagnosed on the checklist for any Fail the team explains.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
