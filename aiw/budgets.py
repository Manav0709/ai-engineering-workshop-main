"""Money guards. The largest cost risks in the workshop are high reasoning effort
and loops without a limit, so there are two separate guards:

  TaskBudget   one task (all its attempts and repairs) may not cost more than a cap
               -> the task fails closed and goes to a person
  SpendLedger  one RUN (a benchmark, a drill) stops when the total passes a limit
               -> you keep the results so far

Both read the cost the provider calculated from YOUR prices in config/models.yaml.
If prices are still 0 the guards cannot work: `python tasks.py smoke` warns about that.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass

from .resilience import PermanentError


class SpendLimitReached(PermanentError):
    """The run-level spending limit was reached; no more model calls are made."""


@dataclass
class TaskBudget:
    max_cost_usd: float | None = None      # None = no cap
    max_calls: int | None = None
    spent: float = 0.0
    calls: int = 0

    def charge(self, cost_usd: float) -> None:
        self.spent += cost_usd
        self.calls += 1

    def exhausted(self) -> str | None:
        """Return the reason a task must stop, or None if it may continue."""
        if self.max_cost_usd is not None and self.spent > self.max_cost_usd:
            return "cost_cap_exceeded"
        if self.max_calls is not None and self.calls >= self.max_calls:
            return "call_cap_reached"
        return None


class SpendLedger:
    def __init__(self, limit_usd: float | None = None):
        self.limit_usd, self.total = limit_usd, 0.0
        self._lock = threading.Lock()

    def check(self) -> None:
        if self.limit_usd is not None and self.total >= self.limit_usd:
            raise SpendLimitReached(f"run stopped: spent ${self.total:.2f} of the ${self.limit_usd:.2f} limit")

    def add(self, cost_usd: float) -> None:
        with self._lock:
            self.total += cost_usd
