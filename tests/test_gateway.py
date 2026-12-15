"""The gateway: retries, fallback, breaker, spending limit, logging."""
import json

import pytest

from aiw.budgets import SpendLedger, SpendLimitReached
from aiw.fake import ScriptedProvider
from aiw.gateway import Gateway
from aiw.logging_utils import CallLogger
from aiw.resilience import AllProvidersFailed, DeadlineExceeded, PermanentError, TransientError

MSG = [{"role": "user", "content": "d"}]


def gw(*providers, **kw):
    return Gateway(providers, sleep=lambda s: None, **kw)


def test_retries_transient_then_succeeds():
    p = ScriptedProvider("a", [TransientError("x"), "ok"])
    assert gw(p).call(MSG).text == "ok" and p.calls == 2


def test_fallback_when_primary_keeps_failing_and_breaker_opens():
    a, b = ScriptedProvider("a", [TransientError("x")] * 50), ScriptedProvider("b", ["ok"] * 50)
    g = gw(a, b, breaker_threshold=3)
    for _ in range(3):
        assert g.call(MSG).provider == "b"
    assert g.breakers["a"].state == "open"
    before = a.calls
    g.call(MSG)
    assert a.calls == before            # skipped: breaker open


def test_all_fail_raises_and_permanent_is_not_retried():
    with pytest.raises(AllProvidersFailed):
        gw(ScriptedProvider("a", [TransientError("x")] * 9)).call(MSG)
    p = ScriptedProvider("a", [PermanentError("401")])
    with pytest.raises(PermanentError):
        gw(p).call(MSG)
    assert p.calls == 1


def test_deadline_stops_a_slow_gateway():
    t = {"now": 0.0}

    def clock():
        t["now"] += 40.0                 # each look at the clock costs 40 simulated seconds
        return t["now"]
    p = ScriptedProvider("a", [TransientError("x")] * 9)
    with pytest.raises(DeadlineExceeded):
        Gateway([p], sleep=lambda s: None, clock=clock, deadline_s=90).call(MSG)


def test_spend_limit_stops_further_calls():
    p = ScriptedProvider("a", ["ok"] * 9, price_in=1_000_000, price_out=1_000_000)    # each call costs $15
    g = gw(p, ledger=SpendLedger(limit_usd=20))
    g.call(MSG)
    g.call(MSG)                          # total now $30, over the limit
    with pytest.raises(SpendLimitReached):
        g.call(MSG)


def test_log_rows_hold_metadata_never_text(tmp_path):
    log = tmp_path / "calls.jsonl"
    p = ScriptedProvider("a", ["SECRET DOCUMENT TEXT"])
    gw(p, logger=CallLogger(log)).call(MSG, task_id="T1", prompt_version="extract@1")
    row = json.loads(log.read_text().splitlines()[0])
    assert row["task_id"] == "T1" and row["outcome"] == "ok" and "SECRET" not in log.read_text()
