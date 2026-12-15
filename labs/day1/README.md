# Day 1: Model intelligence, structured outputs and a resilient gateway

**Scenario.** Orchard Row Retail Pvt Ltd (fictional) receives supplier invoices. Your team builds the part that turns an invoice into a validated record, decides which model should do it, and proves the setup survives a provider outage.

**Before you start:** `python tasks.py smoke` passes. Read [docs/gateway-guide.md](../../docs/gateway-guide.md) sections 1–5 (15 minutes).

## The lab in nine steps (125 minutes: 3:10 to 4:00 PM, tea, then 4:15 to 5:30 PM)

| Step | Min | What you do | Command or file |
|---|---|---|---|
| 1 | 10 | Run one invoice end to end and read every step | `python tasks.py try-one` |
| 2 | 15 | Complete the schema: add the currency rule (Exercise 1) | `labs/day1/schema.py`, `python tasks.py exercises DAY=1` |
| 3 | 10 | Agree the scoring rules **before** you score; write them down | `docs/benchmark_report.md` |
| 4 | 15 | Start the benchmark before tea: 3 models, 3 runs, plus the routed gateway. It keeps running through tea | `python tasks.py benchmark ARGS="--max-spend-usd 5"` |
| | | *Tea, 4:00 to 4:15 PM* | |
| 5 | 15 | Read the failures by type, not by anecdote | `results/failure_summary.md` |
| 6 | 15 | Write the routing policy and set the amount limit | `docs/routing_policy.md`, `config/settings.yaml` |
| 7 | 10 | Work out cost per 1,000 tasks, with the cost of people included | `python tasks.py cost`, `docs/cost_per_1000.md` |
| 8 | 20 | Write the decision record | `docs/model_decision_record.md` |
| 9 | 15 | Run the failure drill (watch breaker and fallback), then the acceptance check | `python tasks.py drill`, then `python tasks.py accept-day1` |

**Stretch tonight (optional, not graded).** Exercise 2, prompt caching: write `cache_saving()`, then `python tasks.py cache-check` (offline: `cache-check-mock`). Exercise 3, local inference: write `topk_agreement()`, then `python tasks.py quantize`. The trainer shows both live in the morning. Put your numbers in the stretch results form by 10 AM on Day 2 and in the decision record's "Caching and local inference" row. If you skip them, write *Stretch exercise, not run today* in that row: `accept-day1` fails on an empty row.

**Prices** are already in `config/models.yaml`, dated 11 Dec 2026 (luna's is a workshop price). Do not clear them: without prices, cost figures read $0 and the per-task cost guard cannot work.

**Rehearse for free.** Every command has an offline version: `python tasks.py try-one-mock`, `python tasks.py rehearse`, `python tasks.py drill-mock`. The simulators are a rehearsal tool. Their numbers are **not** evidence and must not go into your documents.

## Files

| File | Purpose |
|---|---|
| `schema.py` | The record every answer must fit. Contains your exercise |
| `prompts/extract_v1.md` | The prompt, with a version. Change it only by making a new version |
| `data/tasks.jsonl` | 50 labelled invoices (10 are hard). **Never edit.** The ground truth |
| `data/dev_tasks.jsonl` | 50 more, for trying prompt changes |
| `extract.py` | Call, validate, repair once, fail closed |
| `router.py` | Cheap model first, strong model next, a person last. You own the policy |
| `benchmark.py`, `scoring.py` | Produce the results table |
| `drill.py` | The forced-outage drill |
| `cost.py` | Cost per 1,000 tasks |
| `caching.py` | Stretch: prompt caching measured; Exercise 2. Writes `results/caching.md` |
| `quantize.py` | Stretch: 8-bit copy of the local model, compared with the original; Exercise 3. Writes `results/quantization.md`; the 8-bit file stays in `models/local/` (git-ignored) |
| `docs/` | Four documents you fill in |
| `tests/` | Unit tests and the acceptance checks |

## Rules of the lab

- Same prompt, same tasks, same settings for every model.
- Report accuracy as a mean with its spread, never the best run.
- Do not tune the prompt on `tasks.jsonl`. Use `dev_tasks.jsonl`.
- Decide the routing thresholds before the final run, from failure types.
- Prices are read from the provider's page on a stated date.
- Your key lives in `.env`, which git ignores. Never paste it into code, chat or a commit.

## Are we done?

```bash
python tasks.py accept-day1
```

It checks that your documents are complete, the benchmark covers all models and the routed option, the results did not come from simulators, prices and the amount limit are set, the drill showed a breaker skip and a fallback, and the human queue exists. It checks that the work was done, not that you made the "right" choice.

**When it passes (or fails), post one line in your Teams chat:** your team number, PASS or FAIL, and your cost per 1,000 correct documents (cost per 1,000 tasks for the route you chose, divided by its accuracy, from `docs/cost_per_1000.md`). If it failed, add the first thing `accept-day1` complained about. The trainer uses these lines to pick the team that shows its drill live and to build the leaderboard.
