"""The gateway: ONE doorway for every model request.

What it does for you on every call:
  * a timeout on each attempt, and an overall deadline
  * retries ONLY for transient errors, waiting longer each time (backoff with jitter)
  * one circuit breaker PER MODEL: after repeated failures it stops calling that model
  * a fallback: when a model's breaker is open or its attempts are used up, try the next one
  * a spending limit for the whole run (optional)
  * a log row and a trace for every attempt (metadata only, never document text or keys)

How to read it: `providers` is an ordered list, primary first, fallbacks after.
`call()` returns a Completion or raises AllProvidersFailed / DeadlineExceeded /
PermanentError. Callers (see aiw/structured.py) turn those into "fail closed".
"""
from __future__ import annotations

import time
from typing import Callable, Optional, Sequence

from .budgets import SpendLedger
from .logging_utils import CallLogger
from .providers import Completion, Provider
from .resilience import (AllProvidersFailed, CircuitBreaker, DeadlineExceeded,
                         PermanentError, TransientError, backoff)
from .tracing import NULL_TRACER, Tracer


class Gateway:
    def __init__(self, providers: Sequence[Provider], logger: Optional[CallLogger] = None,
                 tracer: Optional[Tracer] = None, ledger: Optional[SpendLedger] = None,
                 max_attempts: int = 3, breaker_threshold: int = 3,
                 breaker_cooldown: float = 30.0, deadline_s: float = 90.0,
                 backoff_base: float = 0.5, backoff_cap: float = 8.0,
                 sleep: Callable[[float], None] = time.sleep,
                 clock: Callable[[], float] = time.monotonic,
                 on_breaker_change: Optional[Callable] = None):
        self.providers = list(providers)             # primary first, fallbacks after
        self.logger = logger or CallLogger(None)
        self.tracer = tracer or NULL_TRACER
        self.ledger = ledger
        self.max_attempts, self.deadline_s = max_attempts, deadline_s
        self.backoff_base, self.backoff_cap = backoff_base, backoff_cap
        self.sleep, self.clock = sleep, clock
        self.breakers = {p.name: CircuitBreaker(p.name, breaker_threshold, breaker_cooldown,
                                                clock=clock, on_change=on_breaker_change)
                         for p in self.providers}

    def call(self, messages: list[dict], *, task_id: str | None = None,
             prompt_version: str | None = None, purpose: str = "extract") -> Completion:
        start = self.clock()
        for idx, p in enumerate(self.providers):
            br = self.breakers[p.name]
            for attempt in range(self.max_attempts):
                if self.clock() - start > self.deadline_s:
                    raise DeadlineExceeded(f"overall deadline {self.deadline_s}s exceeded")
                if not br.allow():
                    self.logger.log(task_id=task_id, provider=p.name, outcome="skipped_breaker_open")
                    break                                   # try the next provider
                if self.ledger:
                    self.ledger.check()                     # run-level spending limit
                with self.tracer.observe(purpose, kind="generation", model=p.spec.model, task_id=task_id,
                                         provider=p.name, prompt_version=prompt_version,
                                         attempt=attempt, fallback_used=idx > 0) as obs:
                    try:
                        out = p.complete(messages, timeout=p.spec.timeout_s)
                    except TransientError as e:
                        br.record(False)                    # only provider-health failures count
                        obs.update(outcome="transient_error", error=str(e))
                        self.logger.log(task_id=task_id, provider=p.name, transport_attempt=attempt,
                                        outcome="transient_error", error=str(e))
                        self.sleep(backoff(attempt, self.backoff_base, self.backoff_cap))
                        continue
                    except PermanentError as e:
                        obs.update(outcome="permanent_error", error=str(e))
                        self.logger.log(task_id=task_id, provider=p.name, outcome="permanent_error",
                                        error=str(e))
                        raise                               # misconfiguration: fail loudly
                    br.record(True)
                    if self.ledger:
                        self.ledger.add(out.cost_usd)
                    obs.update(outcome="ok", in_tokens=out.in_tokens, out_tokens=out.out_tokens,
                               reasoning_tokens=out.reasoning_tokens, cost_usd=round(out.cost_usd, 6),
                               latency_s=round(out.latency_s, 4), truncated=out.incomplete)
                    self.logger.log(task_id=task_id, prompt_version=prompt_version, purpose=purpose,
                                    provider=p.name, model=p.spec.model, transport_attempt=attempt,
                                    fallback_used=idx > 0, in_tokens=out.in_tokens,
                                    out_tokens=out.out_tokens, reasoning_tokens=out.reasoning_tokens,
                                    latency_s=round(out.latency_s, 4), cost_usd=round(out.cost_usd, 6),
                                    outcome="ok")
                    return out
        raise AllProvidersFailed("every provider failed or has an open breaker")
