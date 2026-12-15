"""Day 1 extraction: supplier invoice text in, a validated InvoiceRecord out.

This file is deliberately tiny. The real work is in two places you should read:

  aiw/structured.py   call -> validate -> repair once -> fail closed
  labs/day1/schema.py the data contract (what "valid" means)

Try it by hand (offline, no key needed):

    MODELS_CONFIG=config/models.mock.yaml .venv/bin/python -m labs.day1.try_one
"""
from __future__ import annotations

from aiw.budgets import TaskBudget
from aiw.gateway import Gateway
from aiw.structured import Outcome, extract_structured

from .schema import InvoiceRecord


def make_budget(budgets: dict | None) -> TaskBudget | None:
    """One TaskBudget per task, from config/settings.yaml -> budgets."""
    if not budgets:
        return None
    return TaskBudget(max_cost_usd=budgets.get("max_cost_per_task_usd"),
                      max_calls=budgets.get("max_calls_per_task"))


def extract(doc_text: str, gateway: Gateway, system_prompt: str, *, max_repairs: int = 1,
            task_id: str | None = None, prompt_version: str | None = None,
            budget: TaskBudget | None = None) -> Outcome:
    return extract_structured(doc_text, gateway, system_prompt, InvoiceRecord, max_repairs=max_repairs,
                              task_id=task_id, prompt_version=prompt_version, budget=budget)
