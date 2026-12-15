"""Day 4 Step 8: drift. Offline and free; the exercise test FAILS until Exercise 4 is done."""
import json

import pytest

from labs.day4 import drift


def test_simulated_history_declines_and_report_renders():
    h = drift.simulated_history()
    assert h[0]["mean_pass_rate"] > h[-1]["mean_pass_rate"] and h[-1]["unauthorised_total"] == 1
    assert "Exercise 4" in drift.render(h, None, True)
    assert "ALERT" in drift.render(h, ["mean_pass_rate fell"], True)


def test_run_day4_appends_history(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from labs.day4 import run_day4
    monkeypatch.setattr(run_day4, "run_suite", lambda *a, **k: {"scenarios": 2, "repeats": 3, "pass_rates": [1, 1],
                                                                 "mean_pass_rate": 1.0, "unauthorised_total": 0})
    monkeypatch.setattr(run_day4, "evaluate_gates", lambda s: ("GO", []))
    monkeypatch.setattr(run_day4, "load", lambda p: [])
    run_day4.main()
    run_day4.main()
    rows = [json.loads(x) for x in (tmp_path / "results" / "day4_history.jsonl").read_text().splitlines()]
    assert len(rows) == 2 and rows[0]["mean_pass_rate"] == 1.0 and rows[0]["decision"] == "GO"


@pytest.mark.exercise
def test_check_drift():
    h = drift.simulated_history()
    alerts = drift.check_drift(h, window=3, max_pass_drop=0.05, max_cost_rise=0.2, max_latency_rise=0.3)
    text = " ".join(alerts)
    assert "mean_pass_rate" in text and "unauthorised_total" in text
    assert "cost_per_task" in text and "p95_latency_s" in text
    assert drift.check_drift(h[:3]) == []                         # steady runs: no drift
    assert drift.check_drift(h[:1]) == []                         # nothing to compare yet
    no_cost = [{k: v for k, v in r.items() if k != "cost_per_task"} for r in h]
    assert not any("cost_per_task" in a for a in drift.check_drift(no_cost))
    small = [dict(h[0]), dict(h[0], mean_pass_rate=h[0]["mean_pass_rate"] - 0.04)]
    assert drift.check_drift(small) == []                         # a 0.04 dip is inside the threshold
