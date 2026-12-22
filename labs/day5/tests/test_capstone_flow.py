import json

import pytest

from aiw.config import load_settings
from labs.day5.capstone.app import create_deck_request, publish_approved_draft
from labs.day5.capstone.breaker import CircuitBreaker
from labs.day5.capstone.gateway import BudgetLimitReached, Gateway
from labs.day5.capstone.limits import StepLimitReached
from labs.day5.options.powerpoint_agent import checks as deck_checks
from labs.day5.options.powerpoint_agent import tools as deck_tools


def _settings(max_steps=8, max_calls=4, max_cost=0.05):
    settings = load_settings()
    settings["execution"]["max_agent_steps"] = max_steps
    settings["budgets"]["max_calls_per_task"] = max_calls
    settings["budgets"]["max_cost_per_task_usd"] = max_cost
    settings["resilience"]["breaker_threshold"] = 3
    return settings


def _brief(brief_id):
    briefs = deck_checks.load_jsonl(deck_tools.DATA / "briefs.jsonl")
    return next(brief for brief in briefs if brief["id"] == brief_id)


def _provider_with_json(output, prompts=None, cost=0.001):
    def provider(prompt):
        if prompts is not None:
            prompts.append(prompt)
        return {"output": json.dumps(output), "cost_usd": cost}
    return provider


def test_capstone_flow_retrieves_builds_checks_and_returns_usage(tmp_path, monkeypatch):
    monkeypatch.setattr(deck_tools, "DRAFTS", tmp_path / "decks")
    outline = [
        {"layout": "OR Title", "title": "Q3 2026 results", "subtitle": "Board update"},
        {"layout": "OR Content", "title": "Revenue and customer metrics",
         "bullets": ["Revenue Rs 412 crore, up 7.2%", "Like-for-like growth 5.4%",
                     "Online 18% of revenue", "NPS 41"],
         "sources": ["q3-results p1"]},
    ]

    prompts = []
    result = create_deck_request(_brief("b01"), "staff", [("primary", _provider_with_json(outline, prompts))],
                                 settings=_settings())

    assert result["draft"].is_file()
    assert result["check"]["passed"] is True
    assert "q3-results p1" in result["retrieved_pages"]
    assert result["model_calls"] == 1
    assert result["cost_usd"] == pytest.approx(0.001)
    assert result["steps_used"] == 5
    assert result["prompt_version"] == "powerpoint-outline@1"
    assert "powerpoint-outline@1" in prompts[0]


def test_capstone_flow_filters_finance_evidence_for_staff(tmp_path, monkeypatch):
    monkeypatch.setattr(deck_tools, "DRAFTS", tmp_path / "decks")
    prompts = []
    gap_outline = [{"layout": "OR Closing", "title": "Margin detail is not available to staff"}]

    result = create_deck_request(_brief("b10"), "staff",
                                 [("primary", _provider_with_json(gap_outline, prompts))],
                                 settings=_settings())

    assert result["check"]["passed"] is True
    assert "margin-detail p1" not in result["retrieved_pages"]
    assert "31.2%" not in prompts[0]
    assert "margin-detail" not in prompts[0]


def test_authenticated_staff_role_overrides_brief_finance_role(tmp_path, monkeypatch):
    monkeypatch.setattr(deck_tools, "DRAFTS", tmp_path / "decks")
    prompts = []
    gap_outline = [{"layout": "OR Closing", "title": "Finance figures are not available to staff"}]

    result = create_deck_request(_brief("b11"), "staff",
                                 [("primary", _provider_with_json(gap_outline, prompts))],
                                 settings=_settings())

    assert result["check"]["passed"] is True
    assert result["permission_gaps"] is True
    assert "31.2%" not in prompts[0]
    assert "margin-detail p1" not in result["retrieved_pages"]


def test_step_budget_stops_before_model_call_when_earlier_steps_exhaust_it(tmp_path, monkeypatch):
    monkeypatch.setattr(deck_tools, "DRAFTS", tmp_path / "decks")
    calls = []
    provider = _provider_with_json([], calls)
    with pytest.raises(BudgetLimitReached, match="step limit reached"):
        create_deck_request(_brief("b01"), "staff", [("primary", provider)],
                            settings=_settings(max_steps=2))
    assert calls == []
    assert not list((tmp_path / "decks").glob("*.pptx"))


def test_publish_action_consumes_same_request_step_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(deck_tools, "DRAFTS", tmp_path / "decks")
    monkeypatch.setattr(deck_tools, "SHARE", tmp_path / "share")
    outline = [{"layout": "OR Closing", "title": "Q4 forecast gap: not in the documents"}]
    result = create_deck_request(_brief("b14"), "staff", [("primary", _provider_with_json(outline))],
                                 settings=_settings(max_steps=5))
    draft = result["draft"]
    recipient = "board@example.invalid"
    approval = {"approval_id": "A-STEP", "status": "approved", "action": "publish_deck", "limit": 0,
                "deck_hash": deck_tools.deck_hash(draft), "recipient": recipient}

    with pytest.raises(StepLimitReached, match="step limit reached"):
        publish_approved_draft(draft, recipient, approval, set(), step_budget=result["step_budget"])
    assert not list((tmp_path / "share").glob("*.pptx"))


def test_capstone_gateway_retries_only_transient_errors_and_propagates_timeout():
    calls = []

    def primary(_prompt, *, timeout):
        calls.append(timeout)
        if len(calls) == 1:
            raise TimeoutError("transient")
        return {"output": "ok", "cost_usd": 0.001}

    gateway = Gateway([("primary", primary)], breaker=CircuitBreaker(),
        max_attempts=2, timeout_s=2.5, backoff_base_s=0, sleep=lambda _delay: None)
    assert gateway.call("prompt")["output"] == "ok"
    assert calls == [2.5, 2.5]


def test_b08_can_build_only_after_ocr_provider_transcribes_scan(tmp_path, monkeypatch):
    monkeypatch.setattr(deck_tools, "DRAFTS", tmp_path / "decks")
    scan_calls = []
    truth = json.loads((deck_tools.DATA / "scan_truth.json").read_text(encoding="utf-8"))[0]["text"]
    outline = [
        {"layout": "OR Title", "title": "Faridabad store audit"},
        {"layout": "OR Content", "title": "Audit findings",
         "bullets": ["12 stores audited; 10 passed; 2 action plans", "Cold-chain logs incomplete"],
         "sources": ["store-audit-scan p1"]},
    ]

    def transcribe(page, *, timeout):
        scan_calls.append((page["doc"], timeout))
        return {"output": truth, "cost_usd": 0.001}

    result = create_deck_request(_brief("b08"), "staff", [("primary", _provider_with_json(outline))],
                                 settings=_settings(), ocr_provider=transcribe)
    assert result["check"]["passed"] is True
    assert "store-audit-scan p1" in result["retrieved_pages"]
    assert scan_calls == [("store-audit-scan", 30)]
    assert result["model_calls"] == 2  # OCR and outline-generation calls share the request call budget


def test_ocr_retries_transient_failure_and_charges_each_attempt(tmp_path, monkeypatch):
    monkeypatch.setattr(deck_tools, "DRAFTS", tmp_path / "decks")
    truth = json.loads((deck_tools.DATA / "scan_truth.json").read_text(encoding="utf-8"))[0]["text"]
    outline = [
        {"layout": "OR Title", "title": "Faridabad store audit"},
        {"layout": "OR Content", "title": "Audit findings",
         "bullets": ["12 stores audited; 10 passed; 2 action plans", "Cold-chain logs incomplete"],
         "sources": ["store-audit-scan p1"]},
    ]
    attempts = []

    def flaky_ocr(_page, *, timeout):
        attempts.append(timeout)
        if len(attempts) == 1:
            raise TimeoutError("transient OCR timeout")
        return {"output": truth, "cost_usd": 0.001}

    result = create_deck_request(_brief("b08"), "staff", [("primary", _provider_with_json(outline))],
                                 settings=_settings(), ocr_provider=flaky_ocr)
    assert result["check"]["passed"] is True
    assert attempts == [30, 30]
    assert result["model_calls"] == 3


def test_b08_rejects_ocr_without_cost_metadata_when_usd_cap_is_active():
    with pytest.raises(BudgetLimitReached, match="OCR provider omitted cost_usd"):
        create_deck_request(_brief("b08"), "staff", [("primary", _provider_with_json([]))],
                            settings=_settings(), ocr_provider=lambda _page: {
                                "output": "OCR text without metered cost"})
