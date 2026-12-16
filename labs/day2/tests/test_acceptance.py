"""Day 2 acceptance checks on YOUR work. Run with `python tasks.py accept-day2` once the lab is finished.

They check that the work was done, with evidence. They are skipped by `python tasks.py test`.
"""
import re
from pathlib import Path

import pytest

from labs.day2.corpus import DATA, load_corpus, load_golden
from labs.day2.run_eval import TEAM_GOLDEN, build_chunks
from labs.day2.retrieval import search

pytestmark = pytest.mark.accept_day2
BLANK = re.compile(r"_{4,}")


def test_team_golden_set_has_50_questions_across_kinds():
    assert TEAM_GOLDEN.exists(), "Write labs/day2/golden_team.jsonl with 50 to 100 questions."
    rows = load_golden(TEAM_GOLDEN)
    assert len(rows) >= 50
    kinds = {r["kind"] for r in rows}
    assert {"lookup", "multi_hop", "no_answer", "restricted"} <= kinds


def test_permission_probes_zero_leaks():
    chunks = build_chunks(load_corpus())
    golden = load_golden(TEAM_GOLDEN if TEAM_GOLDEN.exists() else DATA / "golden.jsonl")
    for q in golden:
        for role in {q["role"], "staff"}:
            for hit in search(q["question"], chunks, {role}, k=5):
                assert role in hit["roles"], f"LEAK: {hit['doc_id']} returned to {role} for {q['question']!r}"


def test_evaluation_has_been_run():
    assert Path("results/day2_eval.json").exists(), "Run `python tasks.py eval-day2` first."


def test_variants_were_compared_and_attacks_were_run():
    import json
    variants = Path("results/day2_variants.json")
    attacks = Path("results/day2_attacks.json")
    assert variants.exists() and attacks.exists(), "Run `python tasks.py eval-day2 VARIANT=all` (steps 8 and 9)."
    table = json.loads(variants.read_text(encoding="utf-8"))
    assert {"keyword", "dense", "hybrid"} <= set(table), "Compare at least keyword, dense and hybrid."
    result = json.loads(attacks.read_text(encoding="utf-8"))
    assert result["leaks_with_filter"] == 0, "A restricted chunk was returned: the filter must sit inside search()."


def test_ingestion_and_deletion_design_is_filled_in():
    text = Path("labs/day2/docs/ingestion_design.md").read_text(encoding="utf-8")
    assert not BLANK.search(text), "labs/day2/docs/ingestion_design.md still has blanks to fill in."
