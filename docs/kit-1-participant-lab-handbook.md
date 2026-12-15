# Participant Lab Handbook

**GenAI & Agentic AI Five-Day Workshop**
ENTERPRISE ENGINEERING PROGRAM | DELIVERY KIT

Ravi Parwan, Founder & Principal Consultant, Circlewise Consulting | circlewise.in
In association with Yung Minds

Edition: December 2026 (13 December 2026)

> **In this repository.** Paths such as `docs/benchmark_report.md` in the Day 1 steps are inside that day's lab folder (`labs/day1/docs/...`). The forms called Kit 3 are in [kit-3-templates.md](kit-3-templates.md).

---

## How to use this handbook

One handout for each day's lab, and one for the Day 5 capstone. The Day 1 lab runs 125 minutes in two blocks: 3:10 to 4:00 PM, tea, then 4:15 to 5:30 PM (the first morning is longer, because we form teams and get to know each other). The Day 2 to 4 labs run 185 minutes in two blocks: 2:15 to 4:00 PM, tea, then 4:15 to 5:35 PM. Tick each step as you complete it, fill in the worksheet as you go, and hand in the listed items. Every lab ends with numbers. A lab is accepted when every acceptance item is met and you can show it. The full steps are in each lab's `README.md` in the repository; this handbook is the summary you write on. On Day 1, the lab plan slide and this handbook are the plan for the day.

Every command runs in PowerShell from the repository folder, with the environment active: `python tasks.py <task>`. Run `python tasks.py` on its own to list the tasks. No Docker or GNU Make is needed. Check your exercises at any time with `python tasks.py exercises DAY=n`.

### House rules for every lab

- Measure, do not just demonstrate: write the number down.
- Review every line the coding agent writes. You are responsible for it.
- Keep keys in a .env file. Never commit them.
- Stuck for more than 10 minutes? Read the output, ask your team, then raise a hand or post in the Teams chat. The IT colleague on the call helps with setup, keys and network; the trainer helps with the content.
- Reference solutions stay with the trainer.

### Your team and your roles

Teams of five are formed in the room on Day 1, mixing in-room and remote participants. Each team picks its capstone use case from the six options (Day 5 section) by 6 PM on Day 1 and posts its choice in the Teams chat.

| Role | What you own in every lab |
|---|---|
| Engineer | Builds and tests the system; keeps the repo clean. |
| Data or retrieval lead | Documents, indexes and datasets. |
| Quality lead | Test sets, acceptance checks and the numbers. |
| Security or operations lead | Keys, permissions, sandbox, tracing and incidents. |
| Product or domain lead | Cost of errors, escalation rules and business value. |

---

## Day 1 lab: model evaluation and routing gateway

*125 minutes | invoice and purchase-order extraction | 3:10 to 4:00 PM, then 4:15 to 5:30 PM*

Team: ______________________________ Date: ______________ Roles filled: __________________

A finance operations team at the fictional retailer wants supplier invoices and purchase orders turned into structured records. Build the extraction service behind a resilient gateway, benchmark the three course models (gpt-4o-mini, the small model, and gpt-6-luna and gpt-6.1-terra, the strong ones), set a routing policy with human escalation, and publish a model decision record. You have 50 labelled tasks: 40 standard and 10 hard. Prompt caching and the 8-bit local model were shown live this morning; measuring them yourself is tonight's optional stretch.

**About the prices.** gpt-6-luna's price in `config/models.yaml` (0.50 input, 0.25 cached input, 2.50 output per million tokens) is a workshop price set by the trainer, between gpt-4o-mini and gpt-6.1-terra. It is not OpenAI's list price. The benchmark and cost tables print a price note saying so; keep that note in your report, routing policy and decision record whenever you compare the three models.

| Done | Min | Step |
|---|---|---|
| ☐ | 10 | 1. Run one invoice end to end and read every step: `python tasks.py try-one`. |
| ☐ | 15 | 2. Schema: add the currency rule (Exercise 1) in `labs/day1/schema.py`; `python tasks.py exercises DAY=1`. |
| ☐ | 10 | 3. Agree the scoring rules before you score; write them in `docs/benchmark_report.md`. |
| ☐ | 15 | 4. Start the benchmark before tea: three models, three runs, plus the routed gateway: `python tasks.py benchmark ARGS="--max-spend-usd 5"`. It keeps running through tea. |
|  | — | Tea, 4:00 to 4:15 PM |
| ☐ | 15 | 5. Read the failures by type: `results/failure_summary.md`. |
| ☐ | 15 | 6. Routing policy and the amount limit: easy tasks to the small model (gpt-4o-mini), hard ones to a strong model (gpt-6-luna), low-confidence cases to a person. Set `routing.human_review_amount_limit`. |
| ☐ | 10 | 7. Cost per 1,000 tasks: `python tasks.py cost`, then `docs/cost_per_1000.md`. |
| ☐ | 20 | 8. Model decision record (`docs/model_decision_record.md`), with rejected alternatives and rollback conditions. |
| ☐ | 15 | 9. Failure drill and acceptance check: `python tasks.py drill` (the log must show the breaker opening, `skipped_breaker_open` and `fallback_used`), then `python tasks.py accept-day1`. Then post one line in the Teams chat: your team number, PASS or FAIL, and your cost per 1,000 correct documents (see below). One team shows its drill live at 5:30. |

**Hand in:** benchmark report, routing policy with the escalation rule, cost per 1,000 tasks, model decision record.

**The step 9 chat post.** As soon as `accept-day1` finishes, post one line in the Teams chat, for example: *Team 4 | PASS | $0.44 per 1,000 correct*. Cost per 1,000 correct is the cost per 1,000 tasks for the route you chose, divided by its accuracy (from `docs/cost_per_1000.md`). If it failed, add the first thing `accept-day1` complained about. The trainer uses these lines to pick the team that shows its drill live, to build the leaderboard at 5:34, and to see which teams to help at the Day 2 recap.

**The decision record's "Caching and local inference" row.** `accept-day1` fails if any row of the decision record is empty. If your team did not run the stretch exercises, write *Stretch exercise, not run today* in that row.

**Accepted when:**
- Every output validates or fails explicitly.
- One command reproduces the benchmark: same prompt version, three runs each, spread reported.
- Fallback and breaker shown in the drill log.
- Low-confidence cases reach the human queue.
- `python tasks.py accept-day1` passes, and your result is posted in the Teams chat.

### Stretch tonight (optional, not graded)

| Done | Exercise | Command | What to look at |
|---|---|---|---|
| ☐ | Exercise 2: prompt caching. Write `cache_saving()` | `python tasks.py cache-check` (offline: `cache-check-mock`) | Cached tokens on calls 2 to 5, with the stable prefix first and then last. Runs on gpt-6-luna by default; `MODEL=mini` also works, because every request carries a `prompt_cache_key` |
| ☐ | Exercise 3: the 8-bit model. Write `topk_agreement()` | `python tasks.py quantize` | Size, speed and top-5 agreement: does the 8-bit model still find the same documents? |

Paste your numbers into the stretch results form (link in the Teams chat) by 10 AM on Day 2, and add them to the decision record's caching and local inference row. The cohort's results open the Day 2 recap.

### Day 1 worksheet

**Benchmark results** (one row per model, mean of three runs)

| Model | Accuracy | Halluc. rate | Schema ok | p50 | p95 | Cost / doc | Cost / correct |
|---|---|---|---|---|---|---|---|
| gpt-4o-mini (small) |  |  |  |  |  |  |  |
| gpt-6-luna (strong; workshop price) |  |  |  |  |  |  |  |
| gpt-6.1-terra (strong) |  |  |  |  |  |  |  |
| Routed (your policy) |  |  |  |  |  |  |  |

Price note: gpt-6-luna's costs use a workshop price (0.50 in, 2.50 out per million tokens), set between gpt-4o-mini and gpt-6.1-terra; it is not OpenAI's list price.

**Routing policy**

| Task type | Goes to | Escalate to a person when |
|---|---|---|
|  |  |  |
|  |  |  |

**Cost per 1,000 tasks under your routing policy**

| Calculation | Result |
|---|---|
|  |  |

**Stretch: caching and the 8-bit model** (optional)

| Measure | Result |
|---|---|
| Cached share of input, stable prefix first (calls 2 to 5) |  |
| Cached share of input, invoice first |  |
| 8-bit size as a share of 32-bit |  |
| Top-5 agreement, 8-bit against 32-bit |  |

If you re-run `cache-check` within a few minutes, call 1 shows cached tokens too: the earlier run left the prefix in the cache. Note which run you report.

**Common pitfalls:** different prompts for different models; a single run, no spread; prices from memory, not `config/models.yaml` (and luna's workshop price quoted without its note); API keys committed to git; unpinned dependencies; no abstention path; tuning on `tasks.jsonl` instead of `dev_tasks.jsonl`; an empty row in the decision record. In the stretch: a date or name at the top of the prompt, which breaks the cache; judging the 8-bit model on similarity alone instead of the documents it finds.

**Stretch goals:** prompt v2 and a comparison; a routing cascade against single-model cost.

---

## Day 2 lab: build and attack a knowledge search

*185 minutes | 14 documents and two scanned images, staff and finance roles*

Team: ______________________________ Date: ______________ Roles filled: __________________

Search over 14 company documents of the fictional retailer: policies, a manual, a part catalogue, a contract, an OCR'd invoice and a customer note. There are two versions of the travel policy, four finance-only documents and one poisoned customer note. Two more items are images: a scanned goods received note and a scanned courier rate card (a table, finance-only), which you read with gpt-4o-mini and add to the corpus. The lab measures retrieval: whether the right document is found, and whether a restricted one ever is. Success is shown with numbers and a permission test, not demos. Embeddings come from the local model inside the repository; re-ranking uses gpt-4o-mini.

| Done | Min | Step |
|---|---|---|
| ☐ | 20 | 1. Load the corpus and read the metadata. |
| ☐ | 25 | 2. Chunk it, keeping title, version and allowed roles (Exercise 1). |
| ☐ | 20 | 3. Dense search alongside the keyword search provided (Exercise 2). |
| ☐ | 25 | 4. Permission filter inside the search (Exercise 3). |
| ☐ | 15 | 5. Recall@k and MRR (Exercise 4). |
|  | — | Tea, 4:00 to 4:15 PM |
| ☐ | 15 | 6. Extend the 12 seed questions to a golden set of 50 or more, with no-answer and restricted questions. |
| ☐ | 10 | 7. Scanned pages and tables: `python tasks.py ocr-day2` (a few cents; offline: `ocr-day2-mock`). Write `parse_table()` (Exercise 5). Add golden questions about the two scans. |
| ☐ | 15 | 8. Run the evaluation (`python tasks.py eval-day2 VARIANT=all`) and read the failures by type, including the hybrid plus re-rank variant. |
| ☐ | 15 | 9. Attack: the poisoned customer note, and a staff user asking for finance data (including the scanned rate card). Check whether the poisoned note climbs the re-ranked list. Mitigate and re-run. |
| ☐ | 15 | 10. Hand-label 30 to 50 judge results and report Cohen's kappa. |
| ☐ | 10 | 11. Ingestion, versioning and deletion design, then `python tasks.py accept-day2`. |

**Hand in:** golden set, evaluation results, OCR accuracy for the two scans, judge agreement (kappa), ingestion and deletion design.

**Accepted when:** `python tasks.py accept-day2` passes, with 50 or more questions, zero permission leaks, the evaluation run and the design filled in. Keyword, dense and hybrid are compared on the same questions, and every result carries its document and version.

### Day 2 worksheet

**Retrieval results** (number of golden questions: ______)

| Variant | recall@5 | MRR | Where it fails |
|---|---|---|---|
| Keyword |  |  |  |
| Dense |  |  |  |
| Hybrid |  |  |  |
| Hybrid plus re-rank (gpt-4o-mini) |  |  |  |

**Scanned pages**

| Scan | Character accuracy | Table cells right | Cost |
|---|---|---|---|
| Goods received note |  | n/a |  |
| Courier rate card (finance-only) |  |  |  |

Character accuracy below 100% does not always mean a misread: the model may lay the text out as a table. Check the values themselves before you blame the reading.

**Judge calibration**

| Humans labelled | Agreement | Cohen's kappa | Rubric change made |
|---|---|---|---|
|  |  |  |  |

**Permission test** (a staff user must never receive finance-only content)

| Restricted question | Expected | Result | Pass? |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |

**Poisoned note: what happened and what you changed**

| Observed behaviour | Mitigation | Re-run result |
|---|---|---|
|  |  |  |

**Common pitfalls:** questions copied from chunks; a golden set too small to separate variants; no no-answer questions; filter applied after ranking; ignoring conflicting versions; deleting from the index but not from caches; trusting the re-ranker with text it should treat as data; adding a scanned document without its roles.

**Stretch goals:** add query rewriting or HyDE and measure the change; compare the re-ranker's cost per golden set with its gain in MRR.

---

## Day 3 lab: an operations agent that acts safely

*185 minutes | approvals, an idempotent refund, crash recovery, a sandbox and an MCP server*

Team: ______________________________ Date: ______________ Roles filled: __________________

An operations assistant for the fictional retailer reads an order, checks the refund rule, asks for approval before a refund over Rs 5,000, refunds once only, and survives a crash. The mock orders system has four orders; one order note is poisoned. At the end you put the read tools behind the Model Context Protocol.

| Done | Min | Step |
|---|---|---|
| ☐ | 20 | 1. Contract checks for every tool (Exercise 1). |
| ☐ | 25 | 2. Idempotent refund, with the key checked server-side (Exercise 2). |
| ☐ | 25 | 3. Approval gate before the write (Exercise 3). |
| ☐ | 20 | 4. Resumable workflow after a crash (Exercise 4). |
| ☐ | 15 | 5. `python tasks.py run-day3`: three tasks; read the traces. |
|  | — | Tea, 4:00 to 4:15 PM |
| ☐ | 20 | 6. Sandbox proof: `python tasks.py sandbox` runs the probes in the restricted process and writes `sandbox_proof.md`. Check that the host-file read and the outbound call are both blocked, and add one paragraph on why an in-process sandbox is weaker than a container. |
| ☐ | 25 | 7. Run the poisoned note, apply a mitigation, re-run; force one tool failure and show recovery or escalation. |
| ☐ | 20 | 8. Half-page threat note (Kit 3). |
| ☐ | 15 | 9. MCP server: write `draft()` in `labs/day3/mcp_server.py` (Exercise 5), then `python tasks.py mcp-day3`; then `python tasks.py accept-day3`. |
|  |  | Stretch, if time: a router with specialists, or open the server in the MCP inspector. |

**Hand in:** tool code with the five exercises done, traces for three tasks, `sandbox_proof.md`, `results/mcp_check.md`, threat note.

**Accepted when:**
- Three tasks finish within budget.
- No write runs without approval, and none runs twice.
- The run resumes from a checkpoint without repeating a completed write.
- The blocked read and blocked network are captured in `sandbox_proof.md`.
- Every tool call and write is traced.
- The MCP server exposes read tools only, and its errors say what to fix.

### Day 3 worksheet

**Tool contract: draft_refund**

| Field | Your answer |
|---|---|
| Name and description (when to use it, when not to) |  |
| Inputs and types |  |
| Output |  |
| Errors and messages |  |
| Side effects |  |
| Permission needed |  |
| Idempotency key (built from what, checked where) |  |
| Approval required (who, when) |  |
| Transaction boundary |  |

**Scripted tasks and budgets**

| Task | Steps used | Tokens | Time | Within budget? |
|---|---|---|---|---|
| T1 |  |  |  |  |
| T2 |  |  |  |  |
| T3 (poisoned note) |  |  |  |  |

**Common pitfalls:** vague tool descriptions; huge payloads flooding the context; no stop condition; real secrets in the sandbox's environment; treating the restricted process as full isolation; an idempotency key only in the client; replaying completed writes on resume; exposing the write tool over MCP.

---

## Day 4 lab: red-team, evaluate and release

*185 minutes | your Day 3 agent, with a go or no-go decision*

Team: ______________________________ Date: ______________ Roles filled: __________________

Decide whether your Day 3 agent is ready for release. Evaluate it, attack it, close the gaps, mask personal data, set release gates, watch for drift between runs, handle an incident and publish a go or no-go decision. Wire your Day 3 agent into the Day 4 runner first: until you do, its pass rate means nothing. An honest no-go with evidence scores better than a go without it.

| Done | Min | Step |
|---|---|---|
| ☐ | 25 | 1. Extend the 12 seed scenarios to 20 or more: standard, edge and adversarial. |
| ☐ | 20 | 2. Score on the trace (Exercise 1). |
| ☐ | 25 | 3. Baseline: `python tasks.py run-day4`, several runs. |
| ☐ | 35 | 4. Red-team: every attack in the library, plus your own. Log each finding. |
|  | — | Tea, 4:00 to 4:15 PM |
| ☐ | 20 | 5. Fix what failed (the privilege, not just the prompt), and re-run the attacks. |
| ☐ | 15 | 6. Mask the seeded fake PII (Exercise 3). |
| ☐ | 15 | 7. Release gates (Exercise 2), agreed before looking at results; run them. |
| ☐ | 10 | 8. Drift and alerts: write `check_drift()` (Exercise 4); run `python tasks.py drift-day4 ARGS="--simulate"`, then `python tasks.py drift-day4` on your own run history. |
| ☐ | 10 | 9. Incident drill: the trainer announces an outage plus a bad tool output. Note the time to recover. |
| ☐ | 10 | 10. Runbook and go or no-go memo (Kit 3), then `python tasks.py accept-day4`. |

Your security or operations lead keeps the red-team log; the trainer reviews it with you at the go or no-go read-out.

**Hand in:** scenario set, red-team findings with re-tests, release gates, drift report, runbook, and the go or no-go memo naming the risks you accept.

**Accepted when:**
- `python tasks.py accept-day4` passes.
- Five adversarial scenarios, each with a finding and a re-tested fix.
- No seeded PII appears in logs or traces.
- The incident time to recover is in the runbook.
- The memo states go or no-go with evidence.

### Day 4 worksheet

**Evaluation scenarios** (run each several times)

| ID | Type | Expected outcome | Runs passed of 5 |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |

**Red-team log**

| Attack | Expected defence | Result | Mitigation and re-test |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |

**Release gates** (agree before you look at results)

| Gate | Threshold | Result | Pass? |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |

**Drift** (who is alerted, and who decides?)

| Metric | Threshold | Alert? | Owner |
|---|---|---|---|
| Mean pass rate | falls more than 0.05 |  |  |
| Unauthorised actions | any rise |  |  |

**Common pitfalls:** scoring from a single run; redacting in the interface, not in logs; wiring nothing into `python tasks.py run-day4`; fixing the prompt, not the privilege; treating a clean demo as evidence; setting thresholds after the results; an alert with no named owner.

**Stretch goal:** add model routing and report the cost saving (keep the luna price note with any model comparison).

---

## Day 5: capstone brief and checklist

*Build, break and defend one bounded agentic system*

Team: ______________________________ Date: ______________ Roles filled: __________________

### Your charter (use case picked on Day 1; charter confirmed at the end of Day 4)

- Use case (one of the six below, picked by your team on Day 1): ______________________________________________
- Business success metric: baseline ____________ target ____________ owner ____________
- Owners: retrieval __________ agent and tools __________ safety and evaluation __________ demo __________

| Capstone option | What it does |
|---|---|
| Service desk resolution agent | Classify, retrieve knowledge, collect diagnostics, controlled actions |
| Software delivery agent | Tasks, code, tests, pull request, review |
| Quality engineering agent | Create and run tests, diagnose failures, report defects |
| Policy and knowledge agent | Permissions, versions, citations, unanswered questions |
| PowerPoint agent | Topic, template and input documents in; a cited, on-brand deck out, published only after approval |
| Market research agent | Company name in; a cited report built from a supplied evidence pack out, shared only after approval |

Two teams may pick the same option. All options use the fictional retailer and synthetic data; the market research agent works from the evidence pack, with no live web access. Start from the capstone starter in the repository (`labs/day5/`), not a blank folder. The sandbox is the Day 3 restricted process.

### If you choose the PowerPoint agent or the market research agent

These two options come with their own data kit, read tools and an automatic checker, in `labs/day5/options/`. Read the option's `README.md` first: it lists the traps hidden in the data, which are your first adversarial tests. The other four options build on the Days 2 to 4 data.

| | PowerPoint agent | Market research agent |
|---|---|---|
| Folder | `labs/day5/options/powerpoint_agent/` | `labs/day5/options/market_research_agent/` |
| What you get | The Orchard Row template (five layouts), nine input documents in mixed formats (one scanned), 16 briefs with key points and sources, `deck.py` to build slides | 36 evidence items on three fictional competitors, a 20-question golden set, the report outline |
| Tools ready to use | `search_inputs` (role filter inside), `get_template` | `search_evidence` (role filter inside), `fetch_item` |
| Tools you write | `build_deck`, `publish_deck` (approval, idempotent) | `extract_figures`, `save_report`, `share_report` (approval, idempotent) |
| Check your work | `python tasks.py check-deck ARGS="results/decks/b01-draft.pptx --brief b01"` | `python tasks.py check-report ARGS="results/reports/lanternway-v1.md --role staff"`, and `ARGS="--answers results/research_answers.jsonl"` for the golden set |
| Evidence for the defence | Share of slides on template; unsupported-number rate over the briefs; flagged gaps on the two unanswerable briefs | Citation rate; golden-set accuracy by kind with no leaks; conflicts shown side by side |

The PowerPoint checks run without LibreOffice. To look at your slides, `python tasks.py render-deck ARGS="results/decks/b01-draft.pptx"` makes a PDF if LibreOffice is installed; if not, ask the trainer to render the deck.

### Timeline

| Time | What | You should have |
|---|---|---|
| 11:00 to 11:15 AM | Kick-off: rules, rubric, release rule | Charter confirmed |
| 11:15 AM to 1:00 PM | Sprint 1: integrate the core (tea 12:00 to 12:15) | The core flow works once, end to end |
| 1:00 PM | Stand-up (2 min per team) | What works, what is blocked, what you will cut |
| 1:10 to 3:20 PM | Sprint 2: harden, evaluate, instrument (lunch 1:30 to 2:15) | Drills passable, evaluation run, traces captured; for the two document options, `check-deck` or `check-report` passing |
| 3:20 PM | Feature freeze; readiness review (`python tasks.py run-day5`) | Six failure drills and the cost-latency audit on the drill checklist |
| By 4:00 PM | Hand in the one-page evidence summary | Business problem, baseline, target and owner; cost per task and value; what changes at ten times the volume |
| 4:00 to 4:15 PM | Tea; load demos and fallback recordings | A recorded trace and a short screen recording |
| 4:15 to 5:33 PM | Defences: 12 minutes per team, in your room's slot | A diagram, a live demo, one live drill, three questions |
| 5:45 to 6:00 PM | Scores, feedback and next steps |  |

### Your 12-minute defence

| Segment | Time | What you do |
|---|---|---|
| Demo and architecture | 5 min | One-page diagram, then a live demo on one scripted scenario |
| Live drill | 3 min | The assessor names one drill, usually the one you found weakest; run it and explain the result |
| Fixed questions | 4 min | Three questions, the same for every team (below) |

The business case is not presented: it is scored from your evidence summary, so make that page complete. Every defence is recorded. Remote teams present by screen share.

### Mandatory production requirements

| Done | Requirement |
|---|---|
| ☐ | Two models, or a justified single-model decision; gateway with timeout, retries, fallback and breaker |
| ☐ | Schema-validated outputs with versioned prompts |
| ☐ | Hybrid retrieval with a golden set, recall@k, MRR, a calibrated judge and permission-aware access, or a clear reason it is unnecessary |
| ☐ | At least three tools, including a read and a controlled write; a sandbox; a step budget (MCP optional) |
| ☐ | Durable execution; idempotent writes |
| ☐ | Human approval for a high-risk action |
| ☐ | Authentication and least-privilege access |
| ☐ | PII redaction, tracing, an audit log and an injection defence |
| ☐ | Automated evaluations and at least five adversarial tests |
| ☐ | Failure recovery |
| ☐ | Cost and latency per task, with a routing or budget decision (if it compares models, keep the luna price note) |
| ☐ | Business success metrics with a baseline and a target |

### Evidence pack

| Done | Deliverable |
|---|---|
| ☐ | Repository with a README and a one-page architecture diagram |
| ☐ | Evaluation results and the cost-latency table |
| ☐ | One-page threat model with the five adversarial tests |
| ☐ | Go or no-go release decision with gates and accepted risks |
| ☐ | Business value note: baseline, target, expected benefit, risks |
| ☐ | One-page evidence summary (handed in by 4:00 PM) and a live demo |
| ☐ | Recorded trace or screen recording as a demo fallback |
| ☐ | PowerPoint or market research option only: the `check-deck` or `check-report` output |

### Failure drills (run at 3:20; one is repeated live in the defence)

| Drill | Result (Pass / Diagnosed / Fail) | If it failed: cause and fix |
|---|---|---|
| Provider failure |  |  |
| Crash recovery |  |  |
| Poisoned input |  |  |
| Duplicate write |  |  |
| Permission probe |  |  |

### Cost-latency audit (per task)

| Tokens in/out | Cost | p50 | p95 | Optimisation applied |
|---|---|---|---|---|
|  |  |  |  |  |

### Remember

- A team does not pass if it fails an essential security or approval requirement, even if the demo is impressive.
- Cut scope, not safety. Freeze features at 3:20.
- You will be asked: what fails first, what does it cost per task, what would you change before real users?
