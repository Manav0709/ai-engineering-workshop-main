"""Tracing writes locally, sends metadata only, and never breaks a run."""
import json

import pytest

from aiw.tracing import Tracer


class FakeObs:
    def __init__(self, log):
        self.log = log

    def update(self, **kw):
        self.log.append(("update", kw))


class FakeCM:
    def __init__(self, log, kw):
        self.log, self.kw = log, kw

    def __enter__(self):
        self.log.append(("start", self.kw))
        return FakeObs(self.log)

    def __exit__(self, *exc):
        self.log.append(("end", None))


class FakeLangfuse:
    def __init__(self):
        self.log = []

    def start_as_current_observation(self, **kw):
        return FakeCM(self.log, kw)

    def flush(self):
        self.log.append(("flush", None))


def rows(path):
    return [json.loads(l) for l in path.read_text().splitlines()]


def test_local_row_written_with_metadata(tmp_path):
    t = Tracer(tmp_path / "t.jsonl")
    with t.observe("extract", kind="generation", model="m", task_id="T1") as o:
        o.update(outcome="ok", in_tokens=10, out_tokens=5, cost_usd=0.001)
    r = rows(tmp_path / "t.jsonl")[0]
    assert r["name"] == "extract" and r["task_id"] == "T1" and r["outcome"] == "ok" and r["duration_s"] >= 0


def test_content_is_dropped_unless_enabled(tmp_path):
    for flag, expect in ((False, False), (True, True)):
        t = Tracer(tmp_path / f"{flag}.jsonl", capture_content=flag)
        with t.observe("x") as o:
            o.content(input="DOC TEXT", output="ANSWER")
        assert ("DOC TEXT" in (tmp_path / f"{flag}.jsonl").read_text()) is expect


def test_exception_is_recorded_and_reraised(tmp_path):
    t = Tracer(tmp_path / "t.jsonl")
    with pytest.raises(ValueError):
        with t.observe("boom"):
            raise ValueError("sk-" + "abcdefghijklmnop1234")
    r = rows(tmp_path / "t.jsonl")[0]
    assert r["level"] == "ERROR" and "sk-abcdef" not in r["error"]          # secrets are redacted


def test_langfuse_receives_usage_cost_and_metadata_only(tmp_path):
    lf = FakeLangfuse()
    t = Tracer(tmp_path / "t.jsonl", langfuse=lf)
    with t.observe("extract", kind="generation", model="m", task_id="T1") as o:
        o.content(input="DOC TEXT")
        o.update(in_tokens=10, out_tokens=5, cost_usd=0.002, outcome="ok")
    kinds = [k for k, _ in lf.log]
    assert kinds == ["start", "update", "end"]
    upd = lf.log[1][1]
    assert upd["usage_details"] == {"input": 10, "output": 5} and upd["cost_details"] == {"total": 0.002}
    assert upd["metadata"]["task_id"] == "T1" and "DOC TEXT" not in json.dumps(upd)
    assert lf.log[0][1]["as_type"] == "generation"


def test_langfuse_failure_never_breaks_the_run(tmp_path, capsys):
    class Broken:
        def start_as_current_observation(self, **kw):
            raise ConnectionError("down")
    t = Tracer(tmp_path / "t.jsonl", langfuse=Broken())
    with t.observe("x") as o:
        o.update(outcome="ok")
    assert len(rows(tmp_path / "t.jsonl")) == 1 and "Carrying on" in capsys.readouterr().err
