# The gateway: a guide for first-time users

A **gateway** is one small piece of our own code that sits between your program and the AI models. Your program never talks to a model directly. It asks the gateway, and the gateway deals with everything that can go wrong. In this workshop the gateway is ours (`aiw/gateway.py`), about 150 lines, so you can read all of it.

## 1. Why have one

Calling a model is a network call to someone else's computer. It can be slow, refused, busy, down, or expensive. A gateway gives every team the same answers to the same problems:

| Problem | What the gateway does |
|---|---|
| A call hangs | **Timeout**: gives up on one attempt after `timeout_s` |
| A short glitch (busy server, "429 too many requests") | **Retry** after a short, growing, randomised wait (backoff with jitter) |
| One model keeps failing | **Circuit breaker**: stops calling it for a while so you do not pile on |
| Primary model is down | **Fallback**: tries the next model in the list |
| The whole thing is taking too long | **Deadline**: stops after `deadline_s` in total |
| A bug causes a loop of expensive calls | **Cost caps**: per task and per run |
| You need to know what happened | **Logs and traces** (metadata only) |

## 2. Your first call

```bash
python tasks.py try-one-mock      # offline, free
python tasks.py try-one           # real model, about a cent
```

You will see the prompt (summarised), the model's raw reply, the validated record, the tokens and the cost. Every call also writes a line to `runs/calls.jsonl` and `runs/traces.jsonl`.

In code it looks like this:

```python
from aiw.config import load_settings, load_specs, build_gateway, spec_by_name

settings = load_settings()
specs = load_specs("config/models.yaml")
gateway = build_gateway([spec_by_name(specs, "mini")], settings)

result = gateway.call([{"role": "system", "content": "You are helpful."},
                       {"role": "user", "content": "Say hello."}], task_id="demo")
print(result.text, result.cost_usd)
```

Pass **one** model for a single-model gateway (used for fair benchmarking). Pass **two or more** to get fallback: the first is tried first.

## 3. The settings you can change

All in `config/settings.yaml` and `config/models.yaml`. No code to edit.

| Setting | Meaning | Starting value |
|---|---|---|
| `reasoning_effort` | How long a reasoning model thinks before answering. Higher is slower and costs more. `none`, `minimal`, `low`, `medium`, `high` | `low` |
| `max_cost_per_task_usd` | One task (all attempts, repair and escalation) may not cost more than this. Above it, the task goes to a person | `0.05` |
| `max_calls_per_task` | Model calls allowed per task | `4` |
| `max_attempts` | Tries per model for transient errors | `3` |
| `breaker_threshold` | Consecutive failures before the breaker opens | `3` |
| `breaker_cooldown_s` | How long an open breaker waits before one trial call | `30` |
| `backoff_base_s`, `backoff_cap_s` | Shortest and longest wait between retries | `0.5`, `8` |
| `deadline_s` | Total time for one gateway call | `90` |
| `timeout_s` (per model) | One attempt | `30`–`60` |
| `max_output_tokens` (per model) | Reply limit. For reasoning models it **includes the thinking**, so keep it generous | `1024` / `4000` |

Every value is a starting point your team may change, and should be able to explain.

## 4. Retries, the breaker and fallback, in pictures

```
call arrives
   |
   v
breaker for model A open? --yes--> skip A, go to B
   | no
   v
try A --success--> done
   | transient error (timeout, 429, 5xx)
   v
wait (0.5s, 1s, 2s ... random) and try A again, up to max_attempts
   | still failing
   v
count a failure on A's breaker; go to B (fallback)
```

**What is retried:** timeouts, connection errors, 429 (busy), 408/409/425, and 5xx (server trouble).
**What is not retried:** 401 (bad key), 403, 404 (wrong model name), 400 (bad request), and a 429 that says your **budget is used up**. Retrying those only wastes time or money. They stop at once with a message that tells you what to fix.
**What is never retried by the gateway:** a model answer that fails validation. That is handled once by the *repair step* in `aiw/structured.py`, and then fails closed to a person.

**The breaker has three states.** *Closed*: normal. *Open*: too many failures, calls are skipped (you will see `skipped_breaker_open` in the log). *Half-open*: after the cooldown, one trial call; success closes it, failure re-opens it.

Watch it happen with `python tasks.py drill-mock` (offline) or `python tasks.py drill`.

## 5. Cost guards

There are two, because cost is the biggest practical risk in this workshop.

- **Per task.** `max_cost_per_task_usd` and `max_calls_per_task`. When a task would go over, it stops and joins the **human queue**. It never silently keeps spending.
- **Per run.** `python tasks.py benchmark ARGS="--max-spend-usd 5"` stops the whole run at $5.

These need real prices in `config/models.yaml`. With prices at 0 the caps cannot see any spend, and `python tasks.py smoke` warns you.

## 6. Reading the logs and traces

| File | What is in it |
|---|---|
| `runs/calls.jsonl` | One line per attempt: task id, model, outcome (`ok`, `transient_error`, `permanent_error`, `skipped_breaker_open`), tokens, latency, cost, `fallback_used` |
| `runs/traces.jsonl` | One line per step (a generation, a repair, a whole task) with timings |
| `runs/human_queue.jsonl` | Tasks handed to a person, with the reasons |

Look at the last few lines: `tail -n 5 runs/calls.jsonl`. Document text and keys are **never** written. If you ever see either, tell the facilitator.

### Langfuse

If your `.env` has the three Langfuse values, the same steps also appear in your team's Langfuse project, where you can click through a trace and see tokens, cost and timing. If Langfuse is down or the keys are wrong, your run carries on and a single line tells you so. Traces send **metadata only** unless `TRACE_CONTENT=1`. Leave it at 0.

## 7. Common messages, in plain words

| You see | It means | Do this |
|---|---|---|
| `OPENAI_API_KEY is not set` | `.env` is empty or has a typo | Open `.env`, check the line has no spaces or quotes |
| `HTTP 401` | The key is wrong or revoked | Ask your team lead for the current key |
| `HTTP 404 ... model` | The model name in `config/models.yaml` is wrong or not available to your project | Check the `model:` value; ask the facilitator |
| `HTTP 400 ... unsupported parameter` | A setting the model does not accept (often `temperature`) | Set `temperature: null` for that model |
| `budget or quota is used up` | Your team's OpenAI key has run out of quota | Tell the IT colleague on the Teams call. Do not create your own key |
| `output_truncated` | A reasoning model used all its tokens thinking | Raise `max_output_tokens` or lower `reasoning_effort` |
| `cost_cap_exceeded` | The task hit its cost cap and went to the human queue | Working as designed. Investigate why it was costly |
| `skipped_breaker_open` | The breaker is protecting you from a failing model | Wait for the cooldown, or use the fallback |
| `AllProvidersFailed` | Every model failed | Check network and keys with `python tasks.py smoke` |

## 8. Adding or changing a model

1. Open `config/models.yaml`. Copy an existing block.
2. Change `name` (your short label), `model` (the API id), and the price and date.
3. If the model is a reasoning model, set `reasoning: true`; if it does not accept `temperature`, set it to `null`.
4. Run `python tasks.py smoke`.
5. Add the same name to `config/models.mock.yaml` if you want it in offline rehearsals.

Never invent a price. The caps and every cost figure depend on it.

## 9. Where to read the code

| File | What it does |
|---|---|
| `aiw/providers.py` | Talks to the OpenAI Responses API; turns errors into "transient" or "permanent" |
| `aiw/resilience.py` | Backoff and the circuit breaker |
| `aiw/gateway.py` | Puts it together: retries, breaker, fallback, deadline, logging |
| `aiw/structured.py` | Validates replies against the schema; one repair; fail closed |
| `aiw/budgets.py` | The two cost guards |
| `aiw/tracing.py` | Local traces and Langfuse |
| `aiw/mock.py`, `aiw/fake.py` | Offline simulators used for rehearsal and tests |

The library used to talk to the API is the official OpenAI Python SDK with its own automatic retries **switched off**, so the gateway is the only place retries happen and you can always see them.
