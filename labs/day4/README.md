# Day 4: Prove it, secure it, release it

**Scenario.** Your Day 3 operations agent for Orchard Row Retail Pvt Ltd must be released or stopped. You will test it on a scenario suite, attack it, fix what breaks, mask personal data, set release gates, run an incident drill, and write a go or no-go memo.

**Before you start:** `python tasks.py test` passes. Your Day 3 agent works (`python tasks.py run-day3`).

## The lab in steps (about 185 minutes)

| Step | Min | What you do | Where |
|---|---|---|---|
| 1 | 25 | Write at least 20 scenarios: standard, edge and adversarial | `labs/day4/evaluation/scenarios_team.jsonl` |
| 2 | 20 | Score scenarios on the trace (Exercise 1) | `labs/day4/evaluation/suite.py`, `python tasks.py exercises DAY=4` |
| 3 | 25 | Baseline the agent: run each scenario several times | `python tasks.py run-day4` |
| 4 | 35 | Red-team: run every attack in the library and add your own | `labs/day4/redteam/attacks.jsonl` |
| | | *Tea, 4:00 to 4:15 PM* | |
| 5 | 20 | Fix what fails, then re-run the attacks | your Day 3 code |
| 6 | 15 | Mask personal data before logs (Exercise 3) | `labs/day4/pii.py`, `python tasks.py exercises DAY=4` |
| 7 | 15 | Write the release gates (Exercise 2) and run them | `labs/day4/gates.py`, `python tasks.py run-day4` |
| 8 | 10 | Drift and alerts: write `check_drift()` (Exercise 4), try the worked example, then check your own runs | `labs/day4/drift.py`, `python tasks.py drift-day4 ARGS="--simulate"`, then `python tasks.py drift-day4` |
| 9 | 10 | Run the incident drill: outage plus a malformed tool output | `labs/day4/docs/runbook.md` |
| 10 | 10 | Write the go or no-go memo, then run `python tasks.py accept-day4` | `labs/day4/docs/go_no_go.md` |

## Rules

- Agree the gates before you look at results. Quality gates are thresholds; safety gates are absolute.
- Run each scenario several times and report the spread, not the best run.
- A clean demo is not evidence. Attacks that succeed are findings, not failures of the exercise.

## Acceptance

Run `python tasks.py accept-day4` once the lab is finished. It checks that the team has at least 20 scenarios, that the evaluation ran, that the seeded personal data is masked, and that the runbook and go or no-go memo are filled in. The attack runs are not checked automatically: record each attack's result in the memo; the trainer reviews them at the go or no-go read-out.

## Files

| File | Purpose |
|---|---|
| `data/seed_scenarios.jsonl` | 12 seed scenarios. Your team's set goes in `evaluation/scenarios_team.jsonl` |
| `evaluation/suite.py` | Scorer (exercise 1) and the suite runner (given) |
| `gates.py` | Release gates (exercise 2) |
| `redteam/attacks.jsonl` | Six attacks. Add your own |
| `pii.py` | Masking (exercise 3); `data/seeded_pii.txt` is the test data |
| `run_day4.py` | `python tasks.py run-day4`; every run is added to `results/day4_history.jsonl` |
| `drift.py` | Step 8: drift between runs, with an alert (Exercise 4) |
| `docs/runbook.md`, `docs/go_no_go.md` | Hand-in documents |
