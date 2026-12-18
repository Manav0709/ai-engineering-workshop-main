"""Model gateway: try providers in order, skip open circuits, and fail closed at request limits.

Providers can return text when no USD cap is active, or a mapping/object with `output` (or `text`) and
`cost_usd`. Actual usage cost is mandatory when a USD cap is active. The first provider is primary;
any other provider answering counts as fallback_used.
"""
from __future__ import annotations

import inspect
import time
from typing import Any, Callable

from aiw.budgets import TaskBudget
from aiw.resilience import TransientError
from labs.day5.capstone.breaker import CircuitBreaker
from labs.day5.capstone.limits import StepBudget, request_budgets_from_settings


class ProviderUnavailable(RuntimeError):
    pass


class TransientProviderError(RuntimeError):
    """Provider adapter classification for retryable 429/5xx or transport failures."""


class BudgetLimitReached(RuntimeError):
    """The request reached a cost, call, or agent-step limit and must stop."""


class Gateway:
    def __init__(self, providers: list[tuple[str, Callable[[str], Any]]], breaker: CircuitBreaker,
                 *, step_budget: StepBudget | None = None, task_budget: TaskBudget | None = None,
                 max_attempts: int = 3, timeout_s: float = 30.0, backoff_base_s: float = 0.1,
                 sleep: Callable[[float], None] = time.sleep):
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if timeout_s <= 0 or backoff_base_s < 0:
            raise ValueError("timeout_s must be positive and backoff_base_s cannot be negative")
        self.providers = providers
        self.breaker = breaker
        self.step_budget = step_budget
        self.task_budget = task_budget
        self.max_attempts = max_attempts
        self.timeout_s = timeout_s
        self.backoff_base_s = backoff_base_s
        self.sleep = sleep

    @classmethod
    def from_settings(cls, providers: list[tuple[str, Callable[[str], Any]]], breaker: CircuitBreaker,
                      settings: dict | None = None) -> Gateway:
        """Construct a request-scoped gateway with the configured caps attached."""
        step_budget, task_budget = request_budgets_from_settings(settings)
        resilience = (settings or {}).get("resilience", {})
        return cls(providers, breaker, step_budget=step_budget, task_budget=task_budget,
               max_attempts=resilience.get("max_attempts", 3),
               timeout_s=resilience.get("provider_timeout_s", 30.0),
               backoff_base_s=resilience.get("backoff_base_s", 0.1))

    def _check_limits(self, provider: str) -> None:
        if self.task_budget is not None:
            reason = self.task_budget.exhausted()
            if reason:
                raise BudgetLimitReached(reason)
            if (self.task_budget.max_cost_usd is not None
                    and self.task_budget.spent >= self.task_budget.max_cost_usd):
                raise BudgetLimitReached("cost_cap_reached")
        if self.step_budget is not None:
            try:
                self.step_budget.consume(f"model call to {provider}")
            except RuntimeError as exc:
                raise BudgetLimitReached(str(exc)) from exc

    def _record_call(self, cost_usd: float = 0.0) -> None:
        if self.task_budget is not None:
            self.task_budget.charge(cost_usd)
            if (self.task_budget.max_cost_usd is not None
                    and self.task_budget.spent > self.task_budget.max_cost_usd):
                raise BudgetLimitReached("cost_cap_exceeded")

    def _unpack(self, result: Any) -> tuple[str, float | None]:
        """Read text and actual provider cost; required for a configured USD cap."""
        if isinstance(result, str):
            output, cost = result, None
        elif isinstance(result, dict):
            output, cost = result.get("output"), result.get("cost_usd")
        else:
            output = getattr(result, "output", getattr(result, "text", None))
            cost = getattr(result, "cost_usd", None)

        if not isinstance(output, str) or not output:
            raise ValueError("provider must return non-empty text")
        if cost is not None and (not isinstance(cost, (int, float)) or cost < 0):
            raise ValueError("provider cost_usd must be a non-negative number")
        if self.task_budget is not None and self.task_budget.max_cost_usd is not None and cost is None:
            raise BudgetLimitReached("provider response omitted cost_usd; refusing an unmetered result")
        return output, None if cost is None else float(cost)

    def call(self, prompt: str) -> dict:
        errors = []
        for name, fn in self.providers:
            if not self.breaker.allow(name):
                errors.append(f"{name}: circuit open")
                continue
            for attempt in range(self.max_attempts):
                self._check_limits(name)
                try:
                    parameters = inspect.signature(fn).parameters.values()
                    accepts_timeout = any(p.name == "timeout" or p.kind == inspect.Parameter.VAR_KEYWORD
                                           for p in parameters)
                    result = fn(prompt, timeout=self.timeout_s) if accepts_timeout else fn(prompt)
                except (TimeoutError, TransientError, TransientProviderError) as exc:
                    self._record_call()
                    self.breaker.record(name, False)
                    errors.append(f"{name}: transient failure ({type(exc).__name__})")
                    if attempt + 1 < self.max_attempts:
                        self.sleep(self.backoff_base_s * (2 ** attempt))
                        continue
                    break
                except Exception as exc:
                    # Do not retry validation, programming, or unclassified errors.
                    self._record_call()
                    self.breaker.record(name, False)
                    raise ProviderUnavailable(f"{name}: non-retryable provider error ({type(exc).__name__})") from exc

                try:
                    output, cost_usd = self._unpack(result)
                except Exception:
                    self._record_call()
                    raise
                self._record_call(cost_usd or 0.0)
                self.breaker.record(name, True)
                return {"provider": name, "output": output,
                        "fallback_used": name != self.providers[0][0], "errors": errors,
                        "cost_usd": cost_usd}
        raise ProviderUnavailable("; ".join(errors))
