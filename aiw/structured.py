"""Structured output you can trust: call -> validate -> repair once -> fail closed.

Used on every day, for every task that must return typed data (an invoice record
on Day 1, a classification on Day 3, a judge's verdict on Day 2...).

    outcome = extract_structured(doc_text, gateway, system_prompt, InvoiceRecord)
    if outcome.record is None:
        send_to_a_person(outcome.reason)       # never pass an unvalidated result downstream

The rules, in order:
  1. Ask the model for JSON that matches the Pydantic class.
  2. Validate it IN CODE. "Valid JSON" is not "correct data".
  3. If invalid: repair ONCE, telling the model exactly what was wrong.
  4. Still invalid, cut off, over the cost cap, or no model reachable: FAIL CLOSED.
     Stopping and asking a person is a correct outcome, not an error.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, Type

from pydantic import BaseModel, ValidationError

from .budgets import TaskBudget
from .gateway import Gateway
from .resilience import AllProvidersFailed, DeadlineExceeded


@dataclass
class Outcome:
    """What every pipeline (single model or routed) reports to the benchmark."""
    record: Optional[Any] = None          # the validated object, or None
    reason: Optional[str] = None          # why it failed or was escalated
    attempts: int = 0                     # model calls made (incl. repairs)
    first_pass: bool = False              # valid on the very first call
    in_tokens: int = 0
    out_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float = 0.0
    latency_s: float = 0.0
    route: Optional[str] = None           # small | strong | human (routed only)
    served_by: Optional[str] = None       # model that answered the last call
    reasons: list = field(default_factory=list)


def strip_fences(raw: str) -> str:
    """Remove a ```json fence if the model added one. Prose around the JSON is
    NOT repaired here on purpose: that is a failure the repair loop handles."""
    s = raw.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else ""
        if s.rstrip().endswith("```"):
            s = s.rstrip()[:-3]
    return s.strip()


def describe_errors(e: ValidationError) -> str:
    return "; ".join(f"{'.'.join(map(str, x['loc'])) or 'output'}: {x['msg']}" for x in e.errors())[:500]


def extract_structured(text: str, gateway: Gateway, system_prompt: str, schema: Type[BaseModel], *,
                       max_repairs: int = 1, task_id: str | None = None, prompt_version: str | None = None,
                       budget: TaskBudget | None = None) -> Outcome:
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": text}]
    out, error = Outcome(), None
    for attempt in range(1 + max_repairs):
        if error:
            messages.append({"role": "user", "content":
                             f"Your last output failed validation: {error}. Return corrected JSON only."})
        try:
            c = gateway.call(messages, task_id=task_id, prompt_version=prompt_version,
                             purpose="extract" if attempt == 0 else "repair")
        except (AllProvidersFailed, DeadlineExceeded) as e:
            out.reason = f"gateway_failed: {type(e).__name__}"
            return out                                           # fail closed
        out.attempts += 1
        out.served_by = c.provider
        out.in_tokens += c.in_tokens
        out.out_tokens += c.out_tokens
        out.reasoning_tokens += c.reasoning_tokens
        out.cost_usd += c.cost_usd
        out.latency_s += c.latency_s
        if budget is not None:
            budget.charge(c.cost_usd)
        try:
            out.record = schema.model_validate_json(strip_fences(c.text))
            out.first_pass = attempt == 0
            out.reason = None
            return out
        except ValidationError as e:
            error = describe_errors(e)
            messages.append({"role": "assistant", "content": c.text})
        if c.incomplete:
            # The model ran out of output tokens (reasoning models spend them thinking).
            # Asking again with the same limit would only fail again, so stop here.
            out.reason = "output_truncated: raise max_output_tokens or lower reasoning_effort"
            return out
        stop = budget.exhausted() if budget is not None else None
        if stop and attempt < max_repairs:
            out.reason = stop                                    # no money or calls left for a repair
            return out
    out.reason = "validation_failed"
    return out                                                   # fail closed -> human queue
