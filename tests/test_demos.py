"""The offline Day 1 demos run end to end (no key, no network)."""
from demos.day1 import breaker_final, cost_per_correct, tokens


def test_tokens_demo_runs(capsys):
    assert tokens.main([]) == 0
    assert "Hindi" in capsys.readouterr().out


def test_cost_demo_matches_slide_11(capsys):
    assert cost_per_correct.main([]) == 0
    out = capsys.readouterr().out
    assert "$0.0510" in out and "$0.0637" in out     # $0.051 per task, about $0.064 per correct task


def test_breaker_final_skips_calls(capsys, monkeypatch):
    monkeypatch.setattr(breaker_final.time, "sleep", lambda s: None)
    monkeypatch.setattr("sys.argv", ["breaker_final", "--cooldown", "0"])
    breaker_final.main()
    assert "breaker: closed -> open" in capsys.readouterr().out
