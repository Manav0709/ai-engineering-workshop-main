"""aiw.structured: validate -> repair once -> fail closed, with budgets."""
import json
from typing import Optional

from pydantic import BaseModel

from aiw.budgets import TaskBudget
from aiw.fake import ScriptedProvider
from aiw.gateway import Gateway
from aiw.providers import Completion
from aiw.structured import extract_structured


class Thing(BaseModel):
    name: str
    qty: Optional[int]


VALID = json.dumps({"name": "bolt", "qty": 3})


def gw(p):
    return Gateway([p], sleep=lambda s: None)


def run(p, **kw):
    return extract_structured("doc", gw(p), "sys", Thing, **kw)


def test_valid_first_time():
    o = run(ScriptedProvider("a", [VALID]))
    assert o.record.qty == 3 and o.first_pass and o.attempts == 1


def test_fenced_json_is_accepted_first_pass():
    o = run(ScriptedProvider("a", ["```json\n" + VALID + "\n```"]))
    assert o.record is not None and o.first_pass


def test_validation_failure_is_repaired_once():
    p = ScriptedProvider("a", ["not json at all", VALID])
    o = run(p)
    assert o.record is not None and o.attempts == 2 and o.first_pass is False


def test_still_invalid_fails_closed_after_one_repair():
    p = ScriptedProvider("a", ["nope", "still nope"])
    o = run(p)
    assert o.record is None and o.reason == "validation_failed" and p.calls == 2


def test_gateway_failure_fails_closed():
    from aiw.resilience import TransientError
    o = run(ScriptedProvider("a", [TransientError("x")] * 9))
    assert o.record is None and o.reason.startswith("gateway_failed")


def test_cost_cap_stops_before_a_costly_repair():
    p = ScriptedProvider("a", ["nope", VALID], price_in=1_000_000, price_out=1_000_000)    # $15 a call
    o = run(p, budget=TaskBudget(max_cost_usd=1.0, max_calls=4))
    assert o.record is None and o.reason == "cost_cap_exceeded" and p.calls == 1


def test_truncated_output_is_not_retried():
    class Cut(ScriptedProvider):
        def complete(self, messages, timeout=None):
            self.calls += 1
            return Completion("", 10, 4000, 0.1, self.name, self.name, 0.0, reasoning_tokens=4000, incomplete=True)
    p = Cut("a", [])
    o = run(p)
    assert o.record is None and o.reason.startswith("output_truncated") and p.calls == 1
