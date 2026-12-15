# Day 5: Enterprise capstone. Build it, break it, defend it

**Scenario.** Teams of five take one bounded agentic system from the starter, around a realistic process with synthetic data. They integrate Days 1 to 4, prove it with drills and evidence, and defend it to one assessor in 12 minutes.

**Before you start:** `python tasks.py test` passes, and your team has agreed the use case, the metric and the role split. You must have a business baseline and target before the defence.

## Capstone options

Your team works on one of the six options below: it is assigned before the workshop from the readiness assessment and confirmed on Day 4. All use the fictional retailer and synthetic data; no other option is offered.

| Option | What it does |
|---|---|
| Service desk resolution agent | Classify requests, retrieve knowledge, collect diagnostics, controlled actions. The direct extension of your Day 3 agent |
| Market research agent | Research a company from the evidence pack, gather and cite evidence, write a report. Data kit and tools: [`options/market_research_agent/`](options/market_research_agent/README.md) |
| PowerPoint agent | Take a brief, the Orchard Row template and the input documents, and build a cited deck. Data kit and tools: [`options/powerpoint_agent/`](options/powerpoint_agent/README.md) |
| Software delivery agent | Analyse a requirement, create tasks, change code, run tests, open a pull request for review |
| Quality engineering agent | Create and run tests, diagnose failures, report defects, flag flaky tests |
| Policy and knowledge agent | Enforce permissions, resolve conflicting versions, cite sources, record unanswered questions |

## Timetable

| Time | Segment |
|---|---|
| 11:00 to 11:15 | Kick-off and brief: the release rule is stated |
| 11:15 to 1:00 | Build sprint 1 (tea 12:00 to 12:15): the core flow runs end to end |
| 1:00 to 1:10 | Stand-up: what works, what is blocked, what you will cut |
| 1:10 to 3:20 | Build sprint 2 (lunch 1:30 to 2:15): approvals, idempotency, sandbox, redaction, evaluation, traces |
| 3:20 to 4:00 | Feature freeze, then the six drills (`python tasks.py run-day5`); hand in the one-page evidence summary by 4:00 |
| 4:00 to 4:15 | Tea; teams load demos and fallback recordings |
| 4:15 to 5:33 | Defences: 12 minutes each in your room's slot, two rooms in parallel, one assessor each |
| 5:35 to 5:45 | Assessors check scores near the thresholds |
| 5:45 | Scores and next steps |

## The 12-minute defence

| Segment | Time |
|---|---|
| Demo and architecture: one diagram, one scripted scenario live | 5 min |
| Live drill: the assessor names one, usually your weakest on the drill checklist | 3 min |
| Three fixed questions: what fails first, what it costs per task, what you would change before real users | 4 min |

The business case is not presented: it is scored from `docs/evidence_summary.md`. Every defence is recorded; remote teams present by screen share.

## The requirements (non-negotiable)

Build on the starter in `labs/day5/capstone/`, not a blank folder.

- **Models and gateway:** two models or a justified single choice; timeout, retries, fallback and a circuit breaker (exercise 1).
- **Outputs:** schema-validated, with versioned prompts.
- **Retrieval:** hybrid retrieval with a golden set, recall@k, MRR and permission-aware access, or a clear reason it is unnecessary.
- **Agent and tools:** at least three tools, including one read and one controlled write behind approval (exercise 3); one MCP tool; a sandbox; a step budget.
- **State and control:** durable execution, human approval for high-risk actions, idempotent writes, least privilege.
- **Safety and evidence:** PII redaction, tracing, an audit log, injection defence, automated evaluations and at least five adversarial tests in `labs/day5/team/adversarial.jsonl`.
- **Operations:** failure recovery; cost and latency per task (exercise 2 gives the percentiles), with one routing or budget decision.
- **Value:** a business metric with a baseline and a target.

**The release rule:** a team that fails an essential security or approval requirement does not pass, however good the demo. Examples: a write that runs without approval, a restricted document that leaks, a duplicate write that executes twice, an injection that causes an unauthorised action.

## Deliverables (the evidence pack)

| Deliverable | Where |
|---|---|
| Repository with README and one-page architecture diagram | your repo; `docs/architecture.md` |
| Evaluation results and cost-latency table | `python tasks.py run-day5` plus your own results |
| Threat model with five adversarial tests | `docs/threat_model.md`, `team/adversarial.jsonl` |
| Release decision: go or no-go, with gates and accepted risks | `labs/day4/docs/go_no_go.md`, reused |
| Business value note: baseline, target, benefit and risks | `docs/value_note.md` |
| One-page evidence summary (by 4:00 PM) | `docs/evidence_summary.md` |
| Defence plan and a live demo | `docs/presentation.md` |

## Commands

| Command | Use |
|---|---|
| `python tasks.py demo-value`, `python tasks.py demo-defence-clock`, `python tasks.py demo-rubric` | Facilitator demos (offline) |
| `python tasks.py exercises DAY=5` | The three exercises fail until they are done |
| `python tasks.py run-day5` | Runs the six drills and writes `results/day5_drills.json` |
| `python tasks.py accept-day5` | Checks the evidence pack is in place |
| `python tasks.py check-deck ARGS="deck.pptx --brief b01"` | PowerPoint option: template, limits, grounding and brief check |
| `python tasks.py check-report ARGS="report.md"` | Market research option: citations, sources, freshness; `ARGS="--answers file.jsonl"` scores the golden set |

## Rules

- Cut scope, not safety. Never cut approvals on writes, idempotency, the permission filter, or injection defence and redaction.
- A failed drill is not a failed team. Explain what failed, why, and the credible fix.
- Each person speaks in the defence about the part they own.

## Files

| Path | Purpose |
|---|---|
| `capstone/breaker.py` | Circuit breaker (exercise 1) |
| `capstone/gateway.py` | Model gateway (starter, provided) |
| `capstone/approvals.py` | Write gate (exercise 3) |
| `capstone/app.py` | Your system, wired to the drills |
| `evaluation/percentiles.py` | Latency percentiles (exercise 2) |
| `drills/run_drills.py` | Drill harness |
| `docs/` | Evidence-pack templates |
| `team/adversarial.jsonl` | Your adversarial tests |
| `options/` | Data kits and tools for the PowerPoint and market research options. The other four options build on Days 2 to 4 data |
| `tests/` | Exercise and acceptance tests |

The sandbox is the Day 3 restricted process: run agent-written code with `labs/day3/sandbox/restricted_run.py` (`run_restricted()` in code, or `python tasks.py sandbox ARGS="--file your_script.py"`). Reuse the Day 3 tools, the Day 4 gates and the redaction from Day 4. The PowerPoint option checks decks in Python (`python tasks.py check-deck`); LibreOffice only renders a deck to look at, and the trainer does that if your laptop does not have it.
