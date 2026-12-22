import pytest

from aiw.budgets import TaskBudget
from labs.day5.capstone.breaker import CircuitBreaker
from labs.day5.capstone.gateway import BudgetLimitReached, Gateway
from labs.day5.capstone.limits import (StepBudget, StepLimitReached, request_budgets_from_settings,
                                       task_budget_from_settings)


def test_step_budget_stops_before_action_after_eight_steps():
    budget = StepBudget(max_steps=8)
    for _ in range(8):
        budget.consume()
    assert budget.used == 8
    assert budget.remaining == 0
    with pytest.raises(StepLimitReached, match=r"step limit reached \(8\)"):
        budget.consume("publish")


def test_step_budget_uses_configured_prototype_limit():
    budget = StepBudget.from_settings({"execution": {"max_agent_steps": 5}})
    assert budget.max_steps == 5
    assert budget.remaining == 5


@pytest.mark.parametrize("max_steps", [0, -1])
def test_step_budget_rejects_non_positive_limits(max_steps):
    with pytest.raises(ValueError, match="max_steps must be at least 1"):
        StepBudget(max_steps=max_steps)


def test_task_budget_reuses_shared_cost_and_call_caps():
    budget = task_budget_from_settings({"budgets": {
        "max_cost_per_task_usd": 0.05,
        "max_calls_per_task": 4,
    }})
    assert budget.max_cost_usd == 0.05
    assert budget.max_calls == 4


def test_gateway_factory_attaches_fresh_configured_limits():
    settings = {
        "execution": {"max_agent_steps": 8},
        "budgets": {"max_cost_per_task_usd": 0.05, "max_calls_per_task": 4},
    }
    step_budget, task_budget = request_budgets_from_settings(settings)
    assert step_budget.max_steps == 8
    assert task_budget.max_cost_usd == 0.05
    assert task_budget.max_calls == 4

    gateway = Gateway.from_settings([("primary", lambda _prompt: {
        "output": "outline", "cost_usd": 0.01,
    })], CircuitBreaker(), settings)
    assert gateway.call("outline")["output"] == "outline"
    assert gateway.step_budget.used == 1
    assert gateway.task_budget.calls == 1
    assert gateway.task_budget.spent == 0.01


def test_gateway_stops_before_fallback_when_step_budget_is_exhausted():
    calls = []

    def primary(_prompt):
        calls.append("primary")
        raise TimeoutError("offline")

    def fallback(_prompt):
        calls.append("fallback")
        return "must not run"

    gateway = Gateway([("primary", primary), ("fallback", fallback)], CircuitBreaker(),
                      step_budget=StepBudget(max_steps=1))
    with pytest.raises(BudgetLimitReached, match="step limit reached"):
        gateway.call("outline")
    assert calls == ["primary"]


def test_gateway_stops_after_model_call_cap():
    calls = []

    def primary(_prompt):
        calls.append("primary")
        raise TimeoutError("offline")

    def fallback(_prompt):
        calls.append("fallback")
        return "must not run"

    gateway = Gateway([("primary", primary), ("fallback", fallback)], CircuitBreaker(),
                      task_budget=TaskBudget(max_calls=1))
    with pytest.raises(BudgetLimitReached, match="call_cap_reached"):
        gateway.call("outline")
    assert calls == ["primary"]


def test_gateway_records_actual_cost_and_fails_closed_over_task_cap():
    calls = []
    gateway = Gateway([("primary", lambda _prompt: calls.append(1) or
                        {"output": "outline", "cost_usd": 0.06})], CircuitBreaker(),
                      task_budget=TaskBudget(max_cost_usd=0.05, max_calls=4))
    with pytest.raises(BudgetLimitReached, match="cost_cap_exceeded"):
        gateway.call("outline")
    assert calls == [1]


def test_gateway_counts_but_rejects_unmetered_result_when_cost_cap_is_active():
    budget = TaskBudget(max_cost_usd=0.05, max_calls=4)
    gateway = Gateway([("primary", lambda _prompt: "unmetered outline")], CircuitBreaker(),
                      task_budget=budget)
    with pytest.raises(BudgetLimitReached, match="omitted cost_usd"):
        gateway.call("outline")
    assert budget.calls == 1


def test_last_allowed_model_call_can_succeed():
    gateway = Gateway([("primary", lambda _prompt: {
        "output": "outline", "cost_usd": 0.05,
    })], CircuitBreaker(), task_budget=TaskBudget(max_cost_usd=0.05, max_calls=1))

    result = gateway.call("outline")

    assert result["output"] == "outline"
    assert gateway.task_budget.calls == 1
    with pytest.raises(BudgetLimitReached, match="call_cap_reached"):
        gateway.call("second call")