# Instructions for coding assistants working in this repository

You are helping a team of engineers on a training workshop. Humans own every decision; you write and explain code.

## Hard rules
- NEVER read, print, edit, create or commit `.env`, API keys or anything that looks like a secret.
- NEVER add a dependency without telling the team. Add it to `requirements.in`, then run `python tasks.py lock` (pinned, hash-locked). No unpinned installs.
- NEVER edit `labs/day1/data/tasks.jsonl` (the labelled benchmark). Iterate prompts on `labs/day1/data/dev_tasks.jsonl`.
- NEVER change a prompt after a benchmark run without bumping its version (copy to a new file), so every run maps to one prompt version.
- NEVER invent prices. A human enters them in `config/models.yaml` with `price_checked_on`.
- Synthetic data only. Do not paste real invoices, customer data or personal data anywhere.
- Do not turn on `TRACE_CONTENT=1` unless the facilitator says so.

## Engineering conventions
- Python 3.11+. Validate every model output with the Pydantic schema; never trust raw JSON.
- Every network call has a timeout. Retry only transient errors (timeout, 429, 5xx). Never retry validation errors (use the single repair) or actions that may already have happened.
- One circuit breaker per model. Fail closed: invalid output after one repair goes to the human queue.
- Log metadata only (task id, model, tokens, latency, cost, outcome). Never log document text or keys.
- Run `python tasks.py test` before proposing a change and add a test for each behaviour you add.

## Where things live
`aiw/gateway.py` retries, breaker, fallback | `aiw/providers.py` the OpenAI adapter | `aiw/structured.py` validate, repair, fail closed | `aiw/budgets.py` cost caps | `aiw/tracing.py` traces | `labs/day1/` the lab.
Search for `TODO(lab)`: those are decisions the team must make, not details to guess.

## When asked to "make the number better"
Do not tune on the benchmark tasks. Explain the failure type, propose a change, and let the team decide. Report accuracy with its spread across runs, never the best run.
