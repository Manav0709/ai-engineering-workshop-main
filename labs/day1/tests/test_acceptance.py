"""Day 1 acceptance checks. Run with `python tasks.py accept-day1` once your team has finished the lab.

These look at YOUR results and documents. They do not judge your choices; they check that the
work was done, with evidence. They are skipped by `python tasks.py test`.
"""
import glob
import json
import os
import re
from pathlib import Path

import pytest

from aiw.config import load_settings

pytestmark = pytest.mark.accept_day1
DOCS = Path("labs/day1/docs")
BLANK = re.compile(r"_{4,}")


def newest_results():
    files = sorted(glob.glob("results/benchmark_*.json"))
    assert files, "No benchmark results yet. Run `python tasks.py benchmark` first."
    return json.loads(Path(files[-1]).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["benchmark_report", "cost_per_1000", "model_decision_record", "routing_policy"])
def test_document_is_filled_in(name):
    text = (DOCS / f"{name}.md").read_text(encoding="utf-8")
    assert not BLANK.search(text), f"{name}.md still has blanks (________) to fill in."
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in text.splitlines()
            if l.startswith("|") and not set(l) <= set("|- ")]
    body = [r for r in rows[1:] if len(r) > 1]
    assert body and any(any(c for c in r[1:]) for r in body), f"{name}.md tables are empty."
    assert all(any(c for c in r[1:]) for r in body if name == "model_decision_record"), \
        "Every row of the decision record needs an entry."


def test_benchmark_covers_three_models_and_the_routed_option():
    table = Path("results/benchmark_table.md").read_text(encoding="utf-8")
    for m in ("luna", "terra", "mini", "ROUTED"):
        assert m in table, f"{m} is missing from results/benchmark_table.md"


def test_benchmark_was_not_run_on_the_simulators():
    if os.environ.get("ACCEPT_ALLOW_MOCK") == "1":
        pytest.skip("simulator results allowed (facilitator rehearsal)")
    r = newest_results()
    assert "mock" not in r["meta"].get("config", ""), (
        "These results came from the offline simulators. Run `python tasks.py benchmark` with real keys.")


def test_prices_are_filled_in_with_a_date():
    if os.environ.get("ACCEPT_ALLOW_MOCK") == "1":
        pytest.skip("simulator prices are illustrative")
    from aiw.config import load_specs
    for s in load_specs("config/models.yaml"):
        assert s.price_in > 0 and s.price_out > 0 and s.price_checked_on, \
            f"{s.name}: enter the price and the date you read it in config/models.yaml"


def test_human_review_limit_is_set():
    assert load_settings()["routing"].get("human_review_amount_limit"), \
        "Ask the product lead for the amount limit and set routing.human_review_amount_limit in config/settings.yaml"


def test_drill_shows_breaker_skip_and_fallback():
    p = Path("runs/drill_calls.jsonl")
    assert p.exists(), "Run `python tasks.py drill` first."
    rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    assert any(r.get("fallback_used") for r in rows), "No call in the drill used the fallback model."
    assert any(r.get("outcome") == "skipped_breaker_open" for r in rows), "No call was skipped by an open breaker."


def test_human_queue_exists_and_has_reasons():
    p = Path("runs/human_queue.jsonl")
    assert p.exists(), "No human queue yet. Run the routed benchmark (python tasks.py benchmark)."
    for l in p.read_text().splitlines():
        assert json.loads(l).get("reasons")
