"""The offline Day 2 demos run end to end and match the deck's numbers (no key, no network)."""
import pytest

from demos.day2 import fusion, metrics, permissions


def test_metrics_match_slide_26(capsys):
    assert metrics.main([]) == 0
    out = capsys.readouterr().out
    assert "recall@3 = 0.80" in out and "MRR      = 0.62" in out and "kappa    = 0.57" in out


def test_rrf_b_wins_because_both_lists_rank_it():
    assert fusion.rrf(["A", "B", "C"], ["D", "B", "E"])[0][0] == "B"


def test_filter_inside_query_has_zero_leaks():
    staff = {"staff"}
    for query in ["finance approval limits", "refund approval limit", "pump seal check", "travel policy"]:
        assert permissions.leaks(permissions.search(query, roles=staff), staff) == []


def test_unfiltered_retrieval_does_leak(capsys):
    staff = {"staff"}
    naive = permissions.search(permissions.QUERY, roles=None)
    assert permissions.leaks(naive, staff)          # the demo's point: prompts do not stop this
    assert permissions.main([]) == 0
    assert "LEAK" in capsys.readouterr().out
