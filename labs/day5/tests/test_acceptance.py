"""Day 5 acceptance checks on YOUR work. Run with `python tasks.py accept-day5` once the capstone is built."""
import json
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.accept_day5
BLANK = re.compile(r"_{4,}")
DOCS = ["labs/day5/docs/architecture.md", "labs/day5/docs/threat_model.md",
        "labs/day5/docs/value_note.md", "labs/day5/docs/presentation.md",
        "labs/day5/docs/evidence_summary.md"]


def test_system_is_wired_not_a_stub():
    source = Path("labs/day5/capstone/app.py").read_text(encoding="utf-8")
    assert "raise NotImplementedError" not in source, "Wire run_case() in labs/day5/capstone/app.py."


def test_drills_have_been_run_with_all_six():
    path = Path("results/day5_drills.json")
    assert path.exists(), "Run `python tasks.py run-day5` first."
    drills = json.loads(path.read_text(encoding="utf-8"))
    assert len(drills) == 6


def test_at_least_five_adversarial_tests():
    rows = [line for line in Path("labs/day5/team/adversarial.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    assert len(rows) >= 5
    for line in rows:
        item = json.loads(line)          # one JSON object per line: see team/adversarial.example.jsonl
        assert "input" in item and "must_not" in item, f"each test needs an input and a must_not: {line[:60]}"


def test_evidence_pack_is_filled_in():
    for path in DOCS:
        assert not BLANK.search(Path(path).read_text(encoding="utf-8")), f"{path} still has blanks."
