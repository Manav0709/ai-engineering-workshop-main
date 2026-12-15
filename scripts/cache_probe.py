"""Prompt-cache probe: does this API key get cache hits, model by model?  python tasks.py cache-probe

Written for client IT and the facilitator, not a lab step. On the facilitator's key (12 Dec 2026) gpt-4o-mini
reported 0 cached tokens on every call until the requests carried a prompt_cache_key; gpt-6-luna and
gpt-6.1-terra cached almost the whole prompt either way. Since v10 every lab request carries a fixed cache key
(aiw/providers.py). This probe compares requests with and without it on whichever key is in .env.

What it sends: the Day 1 lab's own prompt (instructions, schema and six worked examples, about 2,100 to 2,500
input tokens, well over the 1,024-token minimum for caching), with the same invoice each time, so every request
in a set is IDENTICAL. Each model gets three sets of three calls, a second apart:

  1  cache key, store off           exactly what the labs send (prompt_cache_key "aiw-labs")
  2  no cache key, store off        what the labs sent before v10
  3  no cache key, store on         in case a project caches only stored responses

Call 1 of a set may be uncached (nothing is in the cache yet, unless a run in the last few minutes warmed it);
calls 2 and 3 should show cached tokens if caching works for that model on this key. The verdict line says so.

Cost: about US$0.02 for the default models (mini and luna, 18 calls), about US$0.05 with terra added.
Usage:  python tasks.py cache-probe                     mini and luna (the comparison that matters)
        python tasks.py cache-probe ARGS="--models mini,luna,terra"
Writes results/cache_probe.md: send that file back to the facilitator. It holds no key and no prompt text.
"""
from __future__ import annotations

import argparse
import os
import platform
import time
from datetime import datetime
from pathlib import Path

VARIANTS = [("cache key, store off (as the labs)", {"store": False}),
            ("no cache key, store off", {"store": False, "prompt_cache_key": None}),
            ("no cache key, store on", {"store": True, "prompt_cache_key": None})]
CALLS = 3


def build_messages() -> list[dict]:
    """The Day 1 caching step's order A: stable prefix first, one dev invoice last."""
    from labs.day1.caching import EXAMPLES, load_dev, messages_for, stable_prefix
    from labs.day1.prompts import load_prompt
    dev = load_dev(EXAMPLES + 1)
    prefix = stable_prefix(load_prompt().text, dev[:EXAMPLES])
    return messages_for("A", prefix, "Document:\n" + dev[EXAMPLES]["doc_text"])


def probe_model(provider, messages, pause: float = 1.0, calls: int = CALLS) -> list[dict]:
    """Run every variant against one provider. Returns one row per call."""
    client = provider._get_client(provider.spec.timeout_s)
    rows = []
    for label, extra in VARIANTS:
        for n in range(1, calls + 1):
            args = provider._request_args(messages)
            args.update(extra)
            args = {k: v for k, v in args.items() if v is not None}   # None = leave that setting out
            row = {"model": provider.spec.model, "variant": label, "call": n}
            try:
                resp = client.responses.create(timeout=provider.spec.timeout_s, **args)
                u = resp.usage
                row["input"] = int(getattr(u, "input_tokens", 0) or 0)
                row["cached"] = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
            except Exception as e:                                   # report it and carry on with the next call
                row["error"] = f"{type(e).__name__}: {str(e)[:160]}"
            rows.append(row)
            time.sleep(pause)
    return rows


def verdict(rows: list[dict], model: str) -> str:
    mine = [r for r in rows if r["model"] == model]
    later = [r for r in mine if r["call"] > 1 and "error" not in r]
    errors = [r for r in mine if "error" in r]
    if not later:
        return f"{model}: NO RESULT ({len(errors)} errors; see the table)"
    hits = [r for r in later if r["cached"] > 0]
    by_variant = sorted({r["variant"] for r in hits})
    if hits:
        return f"{model}: CACHE HITS on {len(hits)} of {len(later)} repeat calls ({'; '.join(by_variant)})"
    return f"{model}: NO CACHE HITS on {len(later)} repeat calls, in any variant"


def render(rows: list[dict], models: list[str]) -> str:
    base = "set" if os.environ.get("OPENAI_BASE_URL") else "not set (direct to api.openai.com)"
    L = ["# Prompt-cache probe", "",
         f"Run {datetime.now().strftime('%Y-%m-%d %H:%M')} on {platform.node() or 'this machine'}; "
         f"OPENAI_BASE_URL {base}. No key or prompt text is recorded here.", "",
         "| Model | Variant | Call | Input tokens | Cached tokens | Cached share |", "|---|---|---|---|---|---|"]
    for r in rows:
        if "error" in r:
            L.append(f"| {r['model']} | {r['variant']} | {r['call']} | error | {r['error']} | |")
        else:
            share = r["cached"] / r["input"] if r["input"] else 0
            L.append(f"| {r['model']} | {r['variant']} | {r['call']} | {r['input']} | {r['cached']} | {share:.0%} |")
    L += ["", "## Verdict", ""] + [f"- {verdict(rows, m)}" for m in models]
    L += ["", "Call 1 of each set may show 0 (cold cache). Cached tokens on calls 2 and 3 mean caching works for "
          "that model on this key. Reference, facilitator's key, 12 Dec 2026: without a cache key gpt-4o-mini showed 0 "
          "cached tokens on every call; gpt-6-luna and gpt-6.1-terra about 99% cached from call 2."]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", default="mini,luna", help="course model names from config/models.yaml")
    ap.add_argument("--pause", type=float, default=1.0, help="seconds between calls")
    a = ap.parse_args(argv)
    from aiw.config import load_env, load_settings, load_specs, spec_by_name
    from aiw.providers import make_provider
    load_env()
    if not os.environ.get("OPENAI_API_KEY"):
        print("OPENAI_API_KEY is not set: put the key to test in .env first.")
        return 2
    names = [m.strip() for m in a.models.split(",") if m.strip()]
    specs = load_specs(None, load_settings())
    messages = build_messages()
    rows = []
    for name in names:
        spec = spec_by_name(specs, name)
        print(f"Probing {spec.model} ...")
        rows += probe_model(make_provider(spec), messages, pause=a.pause)
    models = [spec_by_name(specs, n).model for n in names]
    out = render(rows, models)
    print("\n" + out)
    Path("results").mkdir(exist_ok=True)
    Path("results/cache_probe.md").write_text(out + "\n", encoding="utf-8")
    print("\nSaved results/cache_probe.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
