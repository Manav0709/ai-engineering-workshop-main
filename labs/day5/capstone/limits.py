"""Per-request execution limits for the Day 5 capstone.

Money and model-call caps come from the shared TaskBudget settings. This module
adds a separate agent-step cap so loops or repeated tool use stop independently
of token spend.
"""
from __future__ import annotations

from dataclasses import dataclass

from aiw.budgets import TaskBudget
from aiw.config import load_settings


class StepLimitReached(RuntimeError):
    """The request exhausted its allowed agent/tool actions."""


@dataclass
class StepBudget:
    """Count agent/tool actions; call `consume` immediately before each action."""

    max_steps: int = 8
    used: int = 0

    def __post_init__(self) -> None:
        if self.max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        if self.used < 0 or self.used > self.max_steps:
            raise ValueError("used must be between 0 and max_steps")

    @classmethod
    def from_settings(cls, settings: dict | None = None) -> StepBudget:
        config = settings or load_settings()
        return cls(max_steps=int(config.get("execution", {}).get("max_agent_steps", 8)))

    @property
    def remaining(self) -> int:
        return self.max_steps - self.used

    def consume(self, action: str = "agent action") -> None:
        """Reserve one step before an action; refuse to execute beyond the cap."""
        if self.used >= self.max_steps:
            raise StepLimitReached(f"step limit reached ({self.max_steps}); refusing {action}")
        self.used += 1


def task_budget_from_settings(settings: dict | None = None) -> TaskBudget:
    """Build the existing per-task cost/call budget from shared workshop settings."""
    config = settings or load_settings()
    budgets = config["budgets"]
    return TaskBudget(max_cost_usd=budgets.get("max_cost_per_task_usd"),
                      max_calls=budgets.get("max_calls_per_task"))


def request_budgets_from_settings(settings: dict | None = None) -> tuple[StepBudget, TaskBudget]:
    """Return a fresh pair of limits for one deck request."""
    config = settings or load_settings()
    return StepBudget.from_settings(config), task_budget_from_settings(config)