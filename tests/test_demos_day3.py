"""The offline Day 3 demos run end to end (no key, no network)."""
from demos.day3 import checkpoint, idempotency, loop


def test_loop_finishes_normal_run(capsys):
    assert loop.main([]) == 0
    assert "status: done" in capsys.readouterr().out


def test_loop_is_detected(capsys):
    assert loop.main(["--loop"]) == 0
    assert "loop detected" in capsys.readouterr().out


def test_budget_stops_a_run_that_never_finishes():
    result = loop.run_agent(lambda s: ("get_order_status", {"order_id": str(s)}), loop.TOOLS, max_steps=3)
    assert result["status"] == "stopped" and "step budget" in result["reason"]


def test_key_prevents_double_refund(capsys):
    assert idempotency.run(with_key=False) == 2
    assert idempotency.run(with_key=True) == 1


def test_checkpoint_runs_each_step_once(capsys):
    assert checkpoint.main([]) == 0
    assert "each step ran once: True" in capsys.readouterr().out
