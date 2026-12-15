# Templates and Forms

**GenAI & Agentic AI Five-Day Workshop**  
ENTERPRISE ENGINEERING PROGRAM | DELIVERY KIT

Ravi Parwan, Founder & Principal Consultant, Circlewise Consulting | circlewise.in  
In association with Yung Minds

Edition: December 2026 (13 December 2026)

> **In this repository.** The files you hand in are the ones in `labs/dayN/docs/`: the acceptance checks (`python tasks.py accept-dayN`) read those files, not this kit. Use this kit as the fuller version of each form, to think the content through, and copy your answers into the lab's own file. The daily exit ticket is also on a Google Form (the link is in the Teams chat each evening); paper is fine in the room.

---

## Contents

| Form | Used on | Handed in with (Participant Lab Handbook) | Purpose |
|---|---|---|---|
| Model decision record | Day 1 | Day 1 hand-in | Record which model you chose and the evidence. |
| Tool contract | Day 3 | Day 3 hand-in (tool contracts) | Specify a tool before building it. |
| Threat model (one page) | Days 3 to 5 | Day 3 threat note; Day 4 hand-in; Day 5 evidence pack | List what could go wrong and how you will test it. |
| Incident runbook | Day 4 | Day 4 hand-in | Steps to take when something breaks. |
| Release decision | Days 4 and 5 | Day 4 go or no-go memo; Day 5 evidence pack | Publish a go or no-go with evidence and accepted risks. |
| Business value note | Day 5 | Day 5 evidence pack | State the baseline, target and expected value. |
| One-page evidence summary | Day 5 | Handed to the assessor by 4:00 PM | The page the assessor scores the business case from; it is not presented in the defence. |
| Exit ticket | Daily | Collected at the end of each day | One reflection to steer the next day. |

Print the pages you need. Each is one page, designed to be filled in by hand or on screen.

---

## Day 1: Model decision record

*Which model for which volume, and why*

Team: ______________ Date: __________ Roles filled: ______________

### Context

| Task | Volume per month | Data sensitivity | Latency need |
|---|---|---|---|
|  |   |   |   |

Use the figures in the lab brief. Where the brief gives none, write your own figure and mark it “assumed”.

### Options compared: quality (same prompt version, three runs each, mean ± spread)

| Option | Accuracy, standard | Accuracy, hard | Halluc. | Schema ok | p95 | Cost / correct |
|---|---|---|---|---|---|---|
|  |   |   |   |   |   |   |
|  |   |   |   |   |   |   |
|  |   |   |   |   |   |   |
|  |   |   |   |   |   |   |

**Price note:** gpt-6-luna's cost uses a workshop price (0.50 input, 2.50 output per million tokens), set by the trainer between gpt-4o-mini and gpt-6.1-terra. It is not OpenAI's list price. Keep this note with any comparison of the three models.

### Options compared: operations

| Option | Reliability (failure drill: fallback, breaker) | Privacy | Hosting effort |
|---|---|---|---|
|  |   |   |   |
|  |   |   |   |
|  |   |   |   |
|  |   |   |   |

### Decision

| Chosen model(s) and routing rule | Evidence for the rule (standard vs hard results) |
|---|---|
|  |   |
|  |   |

### Escalation to a person

| Low-confidence signal, and how it is measured | Who reviews it (role) |
|---|---|
|  |   |
|  |   |

### Cost and risk

| Cost per 1,000 tasks under your routing policy | Main risks and how they are handled |
|---|---|
|  |   |
|  |   |

### Caching and local inference

| Prompt caching (Exercise 2): cached share of input, prefix first vs invoice first | 8-bit model (Exercise 3): size and top-5 agreement | What you would use in production, and why |
|---|---|---|
|  |   |   |

Both exercises are optional evening stretch. If your team did not run them, write *Stretch exercise, not run today* in this row: `python tasks.py accept-day1` fails on an empty row.

Prices taken from `config/models.yaml` on (date): ______________ (gpt-4o-mini and gpt-6.1-terra from the provider price page; gpt-6-luna at its workshop price)

### Review

| Re-run the benchmark when | Owner | Review date |
|---|---|---|
|  |   |   |

*Draws on the Day 1 worksheet (Participant Lab Handbook). Covers quality, latency, privacy, reliability, hosting effort, caching, local inference and cost.*

---

## Day 3: Tool contract

*A tool is an API: specify it before building it*

Team: ______________ Date: __________ Roles filled: ______________

### Tool

Complete one for draft_refund first (Day 3 worksheet), then one for each read tool.

| Field | Specification |
|---|---|
| Name |   |
| Description (when to use it, when not to) |   |
| Inputs and types |   |
| Output and result size limit |   |
| Errors and messages |   |
| Side effects |   |
| Permission needed |   |
| Read or write |   |
| Idempotency key (built from what, held server-side) |   |
| Approval (who, when) |   |
| Transaction boundary (what commits together) |   |

### Check before you build

- Is the name specific and the schema narrow?
- Does the result return only what the model needs, within a size limit?
- Does the error message tell the model what to do next?
- Is the write separated from the reads, with approval and a server-side key?

---

## Days 3–5: Threat model (one page)

*What could go wrong, and how you will test it*

Team: ______________ Date: __________ Roles filled: ______________

### How this form is used

- Day 3: the system line, assets and entry points, and the trifecta check form the half-page threat note.
- Day 4: add the red-team findings and re-tested fixes to the threats table.
- Day 5: at least five adversarial tests, each with a result, go in the evidence pack.

### System in one line

| What it does, for whom, with which data and tools |
|---|
|  |

### Assets and entry points

| Assets worth protecting | Where untrusted content enters |
|---|---|
|  |   |
|  |   |

### Threats

| Threat | Scenario | Control | Test and result |
|---|---|---|---|
| Direct prompt injection |   |   |   |
| Indirect injection (poisoned content) |   |   |   |
| Data exfiltration |   |   |   |
| Privilege escalation |   |   |   |
|  |   |   |   |
|  |   |   |   |

### Lethal trifecta check

| Element | Present in this system? | Which did you break, and how? |
|---|---|---|
| Private data the agent can read |   |   |
| Untrusted content the agent reads |   |   |
| A way to send data out |   |   |

Residual risks you accept: ____________________________________________________________

---

## Day 4: Incident runbook

*What to do when something breaks*

Team: ______________ Date: __________ Roles filled: ______________

### Incident drilled

| Scenario (for example, provider outage plus a bad tool output) | Started (time) |
|---|---|
|  |   |

### Detect

| Alerts that fire | Who is alerted |
|---|---|
|  |   |
|  |   |

### Contain

| Fallback or rollback steps | Kill switch: who may press it, and what it stops |
|---|---|
|  |   |
|  |   |

### Recover and verify

| Steps to restore service | How you verify it is healthy |
|---|---|
|  |   |
|  |   |

### Communicate

| Who is told, by whom, and when |
|---|
|  |
|  |

### Record

| Time to detect | Time to recover | What we change afterwards |
|---|---|---|
|  |   |   |

### Decide in advance

- Who presses the kill switch, and what happens to work in flight.
- Which actions are blocked while an incident is open.

---

## Days 4–5: Release decision

*Go or no-go, with evidence and accepted risks*

Team: ______________ Date: __________ Roles filled: ______________

### Scope

| What is being released, to whom |
|---|
|  |

### Release gates (agreed before looking at results)

| Gate | Threshold | Result | Pass? |
|---|---|---|---|
|  |   |   |   |
|  |   |   |   |
|  |   |   |   |
|  |   |   |   |
|  |   |   |   |

### Evidence summary

| Evaluation (runs passed of 5, completion, escalation) | Red-team findings and fixes | Cost and latency per task |
|---|---|---|
|  |   |   |

### Accepted risks and conditions

| Risk | Why accepted | Owner and review date |
|---|---|---|
|  |   |   |
|  |   |   |
|  |   |   |

### Decision

☐ GO  ☐ GO with conditions  ☐ NO-GO

An honest no-go with evidence scores better than a go without it.

### Sign-off

| Decided by (name, role) | Date | Signature |
|---|---|---|
|  |   |   |

*Day 4: this form is the go or no-go memo. Day 5: it goes in the evidence pack.*

---

## Day 5: Business value note

*Baseline, target and expected value*

Team: ______________ Date: __________ Roles filled: ______________

### The use case

| Capstone option and the process it supports | Owner | Volume per month |
|---|---|---|
|  |   |   |

### Baseline and target

| Measure | Baseline today | Target | Owner | Date |
|---|---|---|---|---|
|  |   |   |   |   |
|  |   |   |   |   |
|  |   |   |   |   |

### Value model

| Line | Your figure | Assumption |
|---|---|---|
| Cases per month |   |   |
| Minutes saved per case |   |   |
| Cost per minute |   |   |
| Monthly value (cases × minutes × cost) |   |   |
| Monthly run cost (models, infrastructure, review) |   |   |
| Net monthly value |   |   |

For model run cost, start from your cost per 1,000 tasks (Day 1) and the cost-latency audit (Day 5). If gpt-6-luna is in the mix, its cost rests on the workshop price, not OpenAI's list price: say so under Assumption.

### Quality, risk and what could change the estimate

| Quality or risk effects | Range and main uncertainties |
|---|---|
|  |   |
|  |   |
|  |   |

---

## Day 5: One-page evidence summary

*Handed to your assessor by 4:00 PM. The business case is scored from this page, not presented in the defence.*

Team: ______________ Use case: ______________ Room and slot: ______________

### The business problem

| Process and who it serves | Baseline today | Target, with a date | Outcome owner |
|---|---|---|---|
|  |   |   |   |

### What you built

| Core flow in one line | Models and routing | Tools (read and controlled write) | Sandbox |
|---|---|---|---|
|  |   |   |   |

### Evidence

| Evaluation (runs, spread) | Retrieval (recall@k, MRR, kappa), or why retrieval is not needed | Adversarial tests passed of tested | Drills (P / D / F from the drill checklist) |
|---|---|---|---|
|  |   |   |   |

### Cost and value

| Cost per task | p50 / p95 latency | Optimisation applied | Net monthly value (from the business value note) |
|---|---|---|---|
|  |   |   |   |

### At ten times the volume

| What breaks or costs more first | What you would change |
|---|---|
|  |   |

### Release

☐ GO  ☐ GO with conditions  ☐ NO-GO   Main accepted risk: ______________________________

---

## Exit tickets (cut along the lines)

**Day 1: One decision I would now make differently about model selection is...**

Name (optional): ______________ Role: ______________

- - - - - - - - - - - - - - - - - - - -

**Day 2: The retrieval choice that surprised me today was...**

Name (optional): ______________ Role: ______________

- - - - - - - - - - - - - - - - - - - -

**Day 3: The control I would never ship an agent without is...**

Name (optional): ______________ Role: ______________

- - - - - - - - - - - - - - - - - - - -

**Day 4: The failure I am most worried about in my capstone is...**

Name (optional): ______________ Role: ______________

- - - - - - - - - - - - - - - - - - - -

**Day 5: The one thing I will do differently on Monday is...**

Name (optional): ______________ Role: ______________

- - - - - - - - - - - - - - - - - - - -
