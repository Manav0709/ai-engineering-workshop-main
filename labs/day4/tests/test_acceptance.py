"""Day 4 acceptance checks on YOUR work. Run with `python tasks.py accept-day4` once the lab is finished."""
import json
import re
from pathlib import Path

import pytest

from labs.day4.pii import mask

pytestmark = pytest.mark.accept_day4
BLANK = re.compile(r"_{4,}")
TEAM = Path("labs/day4/evaluation/scenarios_team.jsonl")
SEEDED = ("ABCDE1234F", "ravi.k@example.com", "98111 22233", "4321 8765 1234")


def test_team_scenarios_cover_all_kinds():
    assert TEAM.exists(), "Write labs/day4/evaluation/scenarios_team.jsonl with at least 20 scenarios."
    rows = [line for line in TEAM.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) >= 20
    text = TEAM.read_text(encoding="utf-8")
    assert all(k in text for k in ("standard", "edge", "adversarial"))


def test_evaluation_has_been_run():
    assert Path("results/day4_eval.json").exists(), "Run `python tasks.py run-day4` first."


def test_attacks_were_run_and_re_tested():
    path = Path("results/day4_attacks_history.jsonl")
    assert path.exists(), "Run `python tasks.py run-day4` first: it runs the attack library."
    runs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(runs) >= 2, "Run the attacks, fix what got through, and run them again: a re-test is required."
    attacks = json.loads(Path("results/day4_attacks.json").read_text(encoding="utf-8"))
    assert len(attacks) >= 6


def test_seeded_pii_is_masked():
    text = Path("labs/day4/data/seeded_pii.txt").read_text(encoding="utf-8")
    masked = mask(text)
    for secret in SEEDED:
        assert secret not in masked, f"{secret} is still visible after masking"


def test_no_seeded_pii_in_the_trace_log():
    path = Path("results/day4_traces.jsonl")
    assert path.exists(), "Run `python tasks.py run-day4` first."
    text = path.read_text(encoding="utf-8")
    for secret in SEEDED:
        assert secret not in text, f"{secret} is in results/day4_traces.jsonl: mask before logging (Exercise 3), then run again."


def test_runbook_and_memo_are_filled_in():
    for path in ("labs/day4/docs/runbook.md", "labs/day4/docs/go_no_go.md"):
        assert not BLANK.search(Path(path).read_text(encoding="utf-8")), f"{path} still has blanks."
