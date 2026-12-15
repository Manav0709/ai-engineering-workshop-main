"""Run ONE invoice through the whole pipeline and show every step.

    python tasks.py try-one-mock               # first task in the dev set, offline simulator (no key, no cost)
    python tasks.py try-one                    # the same with the real first model (needs your key and a passing `python tasks.py smoke`)
    python tasks.py try-one MODEL=mini TASK=T007

This is the best way to see what the gateway, the validator and the repair loop
actually do before you run 450 calls.
"""
from __future__ import annotations

import argparse
import os

from aiw.config import (build_gateway, build_tracer, default_config_path, load_env, load_settings,
                        load_specs, spec_by_name)
from aiw.logging_utils import CallLogger

from .benchmark import load_tasks
from .extract import extract, make_budget
from .prompts import load_prompt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=None, help="model name from config/models.yaml (default: the first)")
    ap.add_argument("--task", default=None, help="task id, e.g. T007 (default: the first task)")
    ap.add_argument("--tasks", default="labs/day1/data/dev_tasks.jsonl")
    a = ap.parse_args(argv)

    load_env()
    settings = load_settings()
    specs = load_specs(default_config_path(), settings)
    spec = spec_by_name(specs, a.model) if a.model else specs[0]
    tasks = load_tasks(a.tasks)
    task = next((t for t in tasks if t["id"] == a.task), None) if a.task else tasks[0]
    if task is None:
        raise SystemExit(f"task {a.task} not found in {a.tasks}")
    prompt = load_prompt()
    gw = build_gateway([spec], settings, CallLogger("runs/calls.jsonl"), build_tracer(settings))

    print(f"Model: {spec.name} ({spec.model})   Prompt: {prompt.label}   Task: {task['id']} "
          f"({task['difficulty']}, tags {task['tags']})\n")
    print("--- the document the model sees " + "-" * 40)
    print(task["doc_text"])
    o = extract(task["doc_text"], gw, prompt.text, task_id=task["id"], prompt_version=prompt.label,
                budget=make_budget(settings["budgets"]))
    print("\n--- what came back " + "-" * 53)
    if o.record is not None:
        print(o.record.model_dump_json(indent=2))
    else:
        print(f"NO RECORD. The pipeline failed closed: {o.reason}")
    print("\n--- what it cost " + "-" * 55)
    print(f"model calls: {o.attempts} (1 = valid first time, 2 = needed a repair)   first_pass: {o.first_pass}")
    print(f"tokens in/out: {o.in_tokens}/{o.out_tokens} (of which thinking: {o.reasoning_tokens})   "
          f"cost: ${o.cost_usd:.5f}   time: {o.latency_s:.2f}s")
    print("\n--- what the task was SUPPOSED to give " + "-" * 34)
    print(task["expected"], "  must_review:", task["must_review"])
    print("\nEvery model call is also logged in runs/calls.jsonl and runs/traces.jsonl.")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    raise SystemExit(main())
