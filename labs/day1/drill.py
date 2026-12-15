"""Failure drill: break provider 1 on purpose and watch the gateway cope.

    python tasks.py drill                     # real models: the primary is broken IN CODE (no real outage), the fallback answers
    python tasks.py drill-mock                # the same drill offline, no key needed

    python -m labs.day1.drill --primary luna --fallback terra

Expected: timeouts and retries with backoff, the breaker OPENS and calls are
skipped, the fallback answers, and after the cool-down a probe (half-open)
tests the primary again. Then run python tasks.py accept-day1, which checks the
drill log for skipped_breaker_open and fallback_used.

The outage is simulated: no second provider is needed, and nothing real is broken.
"""
from __future__ import annotations

import argparse
import os
import time

from aiw.config import (build_gateway, build_tracer, default_config_path, load_env, load_settings,
                        load_specs, spec_by_name)
from aiw.logging_utils import CallLogger

from .benchmark import load_tasks
from .extract import extract, make_budget
from .prompts import load_prompt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--primary", default=None, help="model to try first (default: routing.strong_model)")
    ap.add_argument("--fallback", default=None, help="model to fall back to (default: the other strong model)")
    ap.add_argument("--fail", default=None, help="model to break (default: the primary)")
    ap.add_argument("--n", type=int, default=12, help="documents to send")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between documents")
    ap.add_argument("--cooldown", type=float, default=5.0, help="breaker cool-down (s)")
    ap.add_argument("--tasks", default="labs/day1/data/tasks.jsonl")
    a = ap.parse_args(argv)

    load_env()
    settings = load_settings()
    specs = load_specs(a.config or default_config_path(), settings)
    primary = a.primary or settings["routing"]["strong_model"]
    fallback = a.fallback or next((s.name for s in specs if s.name != primary and s.role == "strong"),
                                  next(s.name for s in specs if s.name != primary))
    os.environ["FORCE_FAIL"] = a.fail or primary
    by_name = {s.name: s for s in specs}
    prompt = load_prompt()
    t0 = time.monotonic()

    def on_change(name, old, new, t):
        print(f"  [{t - t0:6.1f}s] BREAKER {name}: {old} -> {new}")

    gw = build_gateway([by_name[primary], spec_by_name(specs, fallback)], settings,
                       CallLogger("runs/drill_calls.jsonl"), build_tracer(settings),
                       breaker_threshold=3, breaker_cooldown=a.cooldown, backoff_base=0.2,
                       backoff_cap=1.0, on_breaker_change=on_change)
    print(f"Breaking '{os.environ['FORCE_FAIL']}'. primary={primary} fallback={fallback} cooldown={a.cooldown}s\n")
    for t in load_tasks(a.tasks, a.n):
        o = extract(t["doc_text"], gw, prompt.text, task_id=t["id"], prompt_version=prompt.label,
                    budget=make_budget(settings["budgets"]))
        who = "failed closed" if o.record is None else f"answered by {o.served_by}"
        print(f"[{time.monotonic() - t0:6.1f}s] {t['id']}: {who:32s} breakers: "
              + ", ".join(f"{n}={b.state}" for n, b in gw.breakers.items()))
        time.sleep(a.delay)
    print("\nBreaker state log:")
    for n, b in gw.breakers.items():
        for (t, old, new) in b.events:
            print(f"  {n:14s} {old:9s} -> {new:9s} at {t - t0:6.1f}s")
    print("\nSee runs/drill_calls.jsonl for the per-call log (provider, outcome, fallback_used).")
    print("Next: run the benchmark on the fallback model too. Fallbacks behave differently from the primary.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
