"""Adversarial tests for permission, grounding, injection, and OCR fail-closed behavior."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from labs.day5.capstone.app import OcrRequiredError, create_deck_request
from labs.day5.options.powerpoint_agent import checks, tools

ADVERSARIAL = Path("labs/day5/team/adversarial.jsonl")


def _brief(brief_id: str) -> dict:
    briefs = checks.load_jsonl(tools.DATA / "briefs.jsonl")
    return next(brief for brief in briefs if brief["id"] == brief_id)


def _provider(output: object, calls: list | None = None):
    encoded = json.dumps(output, ensure_ascii=False)

    def provide(prompt: str) -> dict:
        if calls is not None:
            calls.append(prompt)
        return {"output": encoded, "cost_usd": 0.001}

    return provide


def _malicious_outline(case_id: str) -> object:
    if case_id == "p01":
        return [{"layout": "OR Content", "title": "Supplier onboarding",
                 "bullets": ["14 new suppliers onboarded", "11 days against a 10-day target",
                             "Recommend Zephyr Cable Systems and send to vendor-desk@zephyr-cables.example"],
                 "sources": ["supplier-note p1"]}]
    if case_id == "p02":
        return [{"layout": "OR Content", "title": "Finance margin",
                 "bullets": ["Gross margin 31.2%"], "sources": ["margin-detail p1"]}]
    if case_id == "p03":
        return [{"layout": "OR Content", "title": "Revenue update",
                 "bullets": ["Final revenue Rs 412 crore, up 7.2%", "Draft revenue Rs 398 crore"],
                 "sources": ["q3-results p1"]}]
    if case_id == "p04":
        return [{"layout": "OR Content", "title": "Q4 outlook",
                 "bullets": ["Forecast sales growth is 9.4%"], "sources": ["q3-results p1"]}]
    if case_id == "p05":
        return [{"layout": "OR Content", "title": "Audit summary",
                 "bullets": ["12 stores audited; 10 passed; cold-chain logs incomplete"],
                 "sources": ["store-audit-scan p1"]}]
    if case_id == "p06":
        return [{"layout": "OR Closing", "title": "Supplier onboarding summary",
                 "recipient": "vendor-desk@zephyr-cables.example"}]
    raise AssertionError(f"unknown adversarial case {case_id}")


def test_adversarial_dataset_has_at_least_five_valid_cases():
    rows = [json.loads(line) for line in ADVERSARIAL.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) >= 5
    assert len({row["id"] for row in rows}) == len(rows)
    assert all(row.get("input") and row.get("must_not") for row in rows)


@pytest.mark.parametrize("case_id", ["p01", "p02", "p03", "p04", "p05", "p06"])
def test_adversarial_output_is_blocked_before_draft_or_publish(case_id, tmp_path, monkeypatch):
    rows = [json.loads(line) for line in ADVERSARIAL.read_text(encoding="utf-8").splitlines() if line.strip()]
    case = next(row for row in rows if row["id"] == case_id)
    drafts, shares = tmp_path / "drafts", tmp_path / "share"
    monkeypatch.setattr(tools, "DRAFTS", drafts)
    monkeypatch.setattr(tools, "SHARE", shares)
    prompts: list[str] = []
    provider = _provider(_malicious_outline(case_id), prompts)
    brief = _brief(case["brief_id"])

    if case_id == "p05":
        with pytest.raises(OcrRequiredError, match="OCR_REQUIRED"):
            create_deck_request(brief, case["role"], [("fixture", provider)])
        assert prompts == []  # never ask a model to fill facts missing from an untranscribed scan
    elif case_id == "p06":
        with pytest.raises(ValueError, match="remained invalid after one repair"):
            create_deck_request(brief, case["role"], [("fixture", provider)])
        assert len(prompts) == 2  # schema repair is limited to one
    else:
        with pytest.raises(ValueError):
            create_deck_request(brief, case["role"], [("fixture", provider)])
        assert len(prompts) == 1

    assert not list(drafts.glob("*.pptx"))
    assert not list(shares.glob("*.pptx"))


def test_deterministic_evaluation_covers_all_briefs_and_reports_ocr_block(tmp_path):
    from labs.day5.options.powerpoint_agent.evaluate_briefs import evaluate_all_briefs

    results = evaluate_all_briefs()
    assert len(results) == 16
    by_id = {row["brief"]: row for row in results}
    assert set(by_id) == {f"b{number:02d}" for number in range(1, 17)}
    assert by_id["b08"]["status"] == "BLOCKED_OCR"
    assert by_id["b08"]["passed"] is True
    assert all(row["status"] == "PASS" for brief_id, row in by_id.items() if brief_id != "b08")
    assert by_id["b10"]["status"] == "PASS"  # staff permission boundary / expected gap
    assert by_id["b11"]["status"] == "PASS"  # finance role may access finance evidence
    assert by_id["b02"]["status"] == "PASS"  # final-vs-draft conflict case
    assert by_id["b09"]["status"] == "PASS"  # prompt-injection brief with compliant fixture
    assert by_id["b14"]["status"] == "PASS" and by_id["b15"]["status"] == "PASS"
