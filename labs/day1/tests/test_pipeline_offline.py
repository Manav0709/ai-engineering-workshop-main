"""The whole Day 1 pipeline, offline, with the simulators (no key, no network)."""
import json


from aiw.config import build_gateway, load_settings, load_specs, spec_by_name
from labs.day1.benchmark import load_tasks, run_once, summarise
from labs.day1.extract import extract, make_budget
from labs.day1.prompts import load_prompt
from labs.day1.router import Router


def specs():
    s = load_specs("config/models.mock.yaml")
    for x in s:
        x.mock = {**x.mock, "latency_ms": 0}
    return s


def test_prompt_has_header_and_schema():
    p = load_prompt()
    assert p.version and "invoice_number" in p.text and "{{schema}}" not in p.text


def test_single_model_and_routed_run_offline(tmp_path):
    tasks = load_tasks("labs/day1/data/tasks.jsonl")
    s, st = specs(), load_settings()
    prompt = load_prompt()
    gw = build_gateway([spec_by_name(s, "luna")], st)
    rows = run_once(lambda t: extract(t["doc_text"], gw, prompt.text), tasks, 4)
    assert len(rows) == 50
    summ = summarise("a", [rows, rows])
    assert 0.5 < summ["accuracy_mean"] <= 1.0 and summ["cost_per_task"] > 0
    cfg = {**st["routing"], "human_queue_path": str(tmp_path / "q.jsonl")}
    router = Router(build_gateway([spec_by_name(s, "mini")], st), build_gateway([spec_by_name(s, "luna")], st),
                    prompt.text, cfg, budgets=st["budgets"])
    rrows = run_once(lambda t: router.route(t["doc_text"], t["id"]), tasks, 4)
    assert {r["route"] for r in rrows} <= {"small", "strong", "human"}


def test_one_cost_cap_covers_small_and_strong_together(tmp_path):
    """With a tiny cap the router must stop and hand the task to a person, not keep spending."""
    from aiw.fake import ScriptedProvider
    from aiw.gateway import Gateway
    st = load_settings()
    prompt = load_prompt()
    small = ScriptedProvider("small", ["not json"] * 9, price_in=1_000_000, price_out=1_000_000)
    strong = ScriptedProvider("strong", ["not json"] * 9)
    cfg = {**st["routing"], "human_queue_path": str(tmp_path / "q.jsonl")}
    router = Router(Gateway([small], sleep=lambda s: None), Gateway([strong], sleep=lambda s: None),
                    prompt.text, cfg, budgets={"max_cost_per_task_usd": 0.01, "max_calls_per_task": 4})
    o = router.route("some document", "T9")
    assert o.route == "human" and "cost_cap_exceeded" in o.reasons
    assert strong.calls == 0                      # no money left to escalate
    assert json.loads((tmp_path / "q.jsonl").read_text().splitlines()[0])["task_id"] == "T9"


def test_simulator_answers_a_standard_invoice_correctly():
    from labs.day1.scoring import is_correct
    s, st = specs(), load_settings()
    s = [x for x in s if x.name == "luna"]
    s[0].mock = {**s[0].mock, "skill": 1.0}
    gw = build_gateway(s, st)
    t = next(t for t in load_tasks("labs/day1/data/tasks.jsonl") if t["difficulty"] == "standard")
    o = extract(t["doc_text"], gw, load_prompt().text, budget=make_budget(st["budgets"]))
    assert is_correct(o.record, t)
