"""One command reproduces the table:

    python tasks.py benchmark                 # real models (config/models.yaml), 3 runs, plus the routed gateway
    python tasks.py rehearse                  # the same pipeline offline with simulated models (no key, no cost)

Same prompt, same settings, same tasks for every model. Each model gets its own
single-model gateway (no fallback) so one model's result is never contaminated
by another's.

Cheap trials first (a full run is 50 tasks x 3 models x 3 runs = 450 calls):

    python -m labs.day1.benchmark --models mini --runs 1 --limit 10
    python -m labs.day1.benchmark --tasks labs/day1/data/dev_tasks.jsonl --runs 1 --limit 15

Spending guard:  --max-spend-usd 5   stops the run when the total reaches $5.
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from aiw.budgets import SpendLedger, SpendLimitReached
from aiw.config import (build_gateway, build_tracer, default_config_path, load_env, load_settings,
                        load_specs, placeholder_issues, spec_by_name)
from aiw.logging_utils import CallLogger

from .extract import extract, make_budget
from .prompts import load_prompt
from .router import Router
from .scoring import hallucination_counts, is_correct


def load_tasks(path: str, limit: int | None = None) -> list[dict]:
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    return rows[:limit] if limit else rows


def pct(values: list[float], q: float) -> float:
    s = sorted(values)
    return s[min(len(s) - 1, max(0, int(round(q * len(s) + 0.5)) - 1))] if s else 0.0


def run_once(fn, tasks, workers) -> list[dict]:
    def one(t):
        o = fn(t)
        filled, opp = hallucination_counts(o.record, t)
        return {"id": t["id"], "difficulty": t["difficulty"], "tags": t.get("tags", []),
                "correct": is_correct(o.record, t),
                "returned": o.record is not None, "first_pass": o.first_pass,
                "filled": filled, "opps": opp, "latency": o.latency_s, "cost": o.cost_usd,
                "in": o.in_tokens, "out": o.out_tokens, "thinking": o.reasoning_tokens,
                "attempts": o.attempts, "route": o.route, "reason": o.reason}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(one, tasks))


def summarise(name: str, runs: list[list[dict]]) -> dict:
    flat = [r for run in runs for r in run]
    accs = [sum(r["correct"] for r in run) / len(run) for run in runs]

    def acc_of(diff):
        sel = [[r for r in run if r["difficulty"] == diff] for run in runs]
        return st.mean(sum(x["correct"] for x in s) / len(s) for s in sel if s) if all(sel) else None
    filled, opps = sum(r["filled"] for r in flat), sum(r["opps"] for r in flat)
    correct = sum(r["correct"] for r in flat)
    cost = sum(r["cost"] for r in flat)
    n = len(flat)
    return {
        "name": name, "runs": len(runs), "tasks_per_run": len(runs[0]),
        "accuracy_mean": st.mean(accs), "accuracy_min": min(accs), "accuracy_max": max(accs),
        "accuracy_standard": acc_of("standard"), "accuracy_hard": acc_of("hard"),
        "hallucination_rate": filled / opps if opps else 0.0,
        "schema_first_pass": sum(r["first_pass"] for r in flat) / n,
        "latency_p50": pct([r["latency"] for r in flat], 0.5),
        "latency_p95": pct([r["latency"] for r in flat], 0.95),
        "cost_per_task": cost / n,
        "cost_per_correct": cost / correct if correct else float("inf"),
        "avg_in_tokens": st.mean(r["in"] for r in flat), "avg_out_tokens": st.mean(r["out"] for r in flat),
        "avg_thinking_tokens": st.mean(r["thinking"] for r in flat),
        "avg_attempts": st.mean(r["attempts"] for r in flat),
        "human_rate": sum(r["route"] == "human" for r in flat) / n,
        "routes": {k: sum(r["route"] == k for r in flat) / n for k in ("small", "strong", "human")},
        "failures": Counter(tag for r in flat if not r["correct"] for tag in (r["tags"] or ["(no tag)"])),
        "fail_reasons": Counter(r["reason"] or "wrong_or_flagged" for r in flat if not r["correct"]),
    }


def fmt_money(x: float) -> str:
    return "n/a" if x == float("inf") else f"${x:.4f}"


def render(rows: list[dict], meta: dict) -> str:
    L = ["| Model | Accuracy mean (min-max) | Std / Hard | Halluc. rate | Schema 1st pass | p50 / p95 latency | Cost per task | Cost per correct |",
         "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        sh = "n/a" if r["accuracy_hard"] is None else f"{r['accuracy_standard']:.0%} / {r['accuracy_hard']:.0%}"
        L.append(f"| {r['name']} | {r['accuracy_mean']:.1%} ({r['accuracy_min']:.0%}-{r['accuracy_max']:.0%}) | {sh} | "
                 f"{r['hallucination_rate']:.1%} | {r['schema_first_pass']:.1%} | "
                 f"{r['latency_p50']:.2f}s / {r['latency_p95']:.2f}s | {fmt_money(r['cost_per_task'])} | "
                 f"{fmt_money(r['cost_per_correct'])} |")
    L += ["", "Cost worksheet inputs (labs/day1/docs/cost_per_1000.md):", "",
          "| Model | Avg input tokens | Avg output tokens | Avg thinking tokens | Avg attempts | Human-review rate |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['name']} | {r['avg_in_tokens']:.0f} | {r['avg_out_tokens']:.0f} | "
                 f"{r['avg_thinking_tokens']:.0f} | {r['avg_attempts']:.2f} | {r['human_rate']:.1%} |")
    notes = meta.get("price_notes", [])
    L += ([""] + [f"Price note: {n}" for n in notes]) if notes else []
    L += ["", f"Prompt: {meta['prompt']}   Runs: {meta['runs']}   Tasks: {meta['tasks']}   "
          f"Config: {meta['config']}   Date: {meta['date']}"]
    return "\n".join(L)


def render_failures(rows: list[dict]) -> str:
    """Where each model goes wrong: counts of failures by task tag, across all runs."""
    L = ["# Failure summary (all runs)", "",
         "Use this to fill the failure-type table in labs/day1/docs/benchmark_report.md.",
         "A tag is a kind of document (e.g. ambiguous_date, hindi_labels). Counts are failed task-runs.", ""]
    for r in rows:
        L.append(f"## {r['name']}")
        if not r["failures"]:
            L += ["No failures.", ""]
            continue
        L += ["| Tag | Failed task-runs |", "|---|---|"]
        L += [f"| {tag} | {n} |" for tag, n in r["failures"].most_common()]
        L += ["", "Reasons: " + ", ".join(f"{k} x{v}" for k, v in r["fail_reasons"].most_common()), ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None, help="models file (default: config/models.yaml)")
    ap.add_argument("--tasks", default="labs/day1/data/tasks.jsonl")
    ap.add_argument("--prompt", default="labs/day1/prompts/extract_v1.md")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--workers", type=int, default=4, help="parallel calls; lower it if you hit rate limits")
    ap.add_argument("--limit", type=int, default=None, help="only the first N tasks (cheap trial)")
    ap.add_argument("--models", default=None, help="comma-separated model names")
    ap.add_argument("--routed", action="store_true", help="also benchmark the routed gateway")
    ap.add_argument("--max-spend-usd", type=float, default=None, help="stop when the run has spent this much")
    ap.add_argument("--no-log", action="store_true")
    a = ap.parse_args(argv)

    load_env()
    settings = load_settings()
    cfg_path = a.config or default_config_path()
    specs = load_specs(cfg_path, settings)
    if a.models:
        keep = {m.strip() for m in a.models.split(",")}
        specs = [s for s in specs if s.name in keep]
    for s in specs:
        for issue in placeholder_issues(s):
            print(f"WARNING [{s.name}]: {issue}")
    prompt = load_prompt(a.prompt)
    tasks = load_tasks(a.tasks, a.limit)
    logger = CallLogger(None if a.no_log else "runs/calls.jsonl")
    tracer = build_tracer(settings)
    ledger = SpendLedger(a.max_spend_usd if a.max_spend_usd is not None
                         else settings["budgets"].get("max_spend_usd_per_run"))
    budgets = settings["budgets"]
    print(f"{len(tasks)} tasks x {len(specs)} models x {a.runs} runs "
          f"= {len(tasks) * len(specs) * a.runs} calls (before repairs)  prompt={prompt.label}")

    rows = []
    try:
        for spec in specs:
            gw = build_gateway([spec], settings, logger, tracer, ledger)
            fn = lambda t, gw=gw: extract(t["doc_text"], gw, prompt.text, task_id=t["id"],
                                          prompt_version=prompt.label, budget=make_budget(budgets))
            runs = []
            for r in range(a.runs):
                runs.append(run_once(fn, tasks, a.workers))
                print(f"  {spec.name}: run {r + 1}/{a.runs} accuracy "
                      f"{sum(x['correct'] for x in runs[-1]) / len(tasks):.1%}   spent so far ${ledger.total:.2f}")
            rows.append(summarise(spec.name, runs))

        if a.routed:
            rc = settings["routing"]
            small = spec_by_name(load_specs(cfg_path, settings), rc["small_model"])
            strong = spec_by_name(load_specs(cfg_path, settings), rc["strong_model"])
            router = Router(build_gateway([small], settings, logger, tracer, ledger),
                            build_gateway([strong], settings, logger, tracer, ledger),
                            prompt.text, rc, prompt.label, budgets)
            fn = lambda t: router.route(t["doc_text"], t["id"])
            runs = []
            for r in range(a.runs):
                runs.append(run_once(fn, tasks, a.workers))
                print(f"  routed: run {r + 1}/{a.runs} accuracy "
                      f"{sum(x['correct'] for x in runs[-1]) / len(tasks):.1%}   spent so far ${ledger.total:.2f}")
            rows.append(summarise(f"ROUTED ({small.name} -> {strong.name})", runs))
    except SpendLimitReached as e:
        print(f"\n{e}\nNothing was saved: a partial table would mislead. Raise --max-spend-usd or use --limit.")
        tracer.close()
        return 2

    meta = {"prompt": prompt.label, "runs": a.runs, "tasks": len(tasks), "config": cfg_path,
            "date": time.strftime("%Y-%m-%d %H:%M"), "spent_usd": round(ledger.total, 4),
            "price_notes": [s.price_note for s in specs if s.price_note]}
    table = render(rows, meta)
    print("\n" + table)
    Path("results").mkdir(exist_ok=True)
    Path("results/benchmark_table.md").write_text(table + "\n", encoding="utf-8")
    Path("results/failure_summary.md").write_text(render_failures(rows) + "\n", encoding="utf-8")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    Path(f"results/benchmark_{stamp}.json").write_text(
        json.dumps({"meta": meta, "rows": rows}, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved results/benchmark_table.md, results/failure_summary.md and results/benchmark_{stamp}.json")
    print(f"Total spent this run: ${ledger.total:.2f}")
    tracer.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
