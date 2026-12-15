"""Day 1, Step 10: prompt caching, measured (deck slide 12). Run with  python tasks.py cache-check.

The provider discounts input tokens it has seen at the START of a recent prompt. Caching starts at 1,024
prompt tokens and grows in blocks of 128, so a long, stable prefix (instructions, schema, worked examples)
placed first is cheap from the second call on. Put the variable part (the invoice) first and nothing is reused.

The step sends the same five dev-set invoices twice through one model (default luna; MODEL=terra or MODEL=mini also
work). Every request carries a fixed prompt_cache_key (aiw/providers.py), which keeps repeat requests on the same
cache: ordering the prompt well is not enough on its own. Without the key, mini showed no cache hits on the
facilitator's key.
  A  stable prefix first, invoice last      (cache-friendly)
  B  invoice first, stable prefix after it  (cache-hostile)
and writes results/caching.md with input tokens, cached tokens and cost per call for both orders.

EXERCISE 2 is cache_saving() below. The Batch API (about half price, results within 24 hours) is shown as an
estimate only: the lab does not wait a day for a batch.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from aiw.config import load_env, load_settings, load_specs, spec_by_name
from aiw.providers import make_provider

from .prompts import load_prompt

DEV = Path("labs/day1/data/dev_tasks.jsonl")
EXAMPLES = 6          # worked examples in the stable prefix: enough to pass 1,024 tokens
CALLS = 5             # invoices sent in each order


def cache_saving(in_tokens: int, cached_tokens: int, price_in: float, price_cached_in: float) -> float:
    """EXERCISE 2: USD saved on ONE call because `cached_tokens` of its `in_tokens` came from the cache.

    Prices are USD per million tokens. Without the cache every input token costs price_in; with it, the
    cached ones cost price_cached_in. Return the difference (never negative). cached_tokens can never be
    more than in_tokens: treat a larger value as equal to in_tokens.
    """
    raise NotImplementedError("Exercise 2: implement cache_saving() in labs/day1/caching.py")


def load_dev(n: int) -> list[dict]:
    rows = [json.loads(line) for line in DEV.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[:n]


def stable_prefix(system_prompt: str, examples: list[dict]) -> str:
    """Instructions, schema and worked examples: the part that is the same on every call."""
    parts = [system_prompt, "", "Worked examples (document, then the correct JSON):"]
    for ex in examples:
        parts += ["", "Document:", ex["doc_text"], "JSON:", json.dumps(ex["expected"], ensure_ascii=False)]
    return "\n".join(parts)


def messages_for(order: str, prefix: str, doc: str) -> list[dict]:
    if order == "A":                       # stable first, variable last
        return [{"role": "system", "content": prefix}, {"role": "user", "content": doc}]
    return [{"role": "user", "content": doc},          # variable first: every prompt starts differently
            {"role": "system", "content": prefix}]


def _saving(c, spec):
    cached_price = spec.price_in if spec.price_cached_in is None else spec.price_cached_in
    try:
        return cache_saving(c.in_tokens, c.cached_tokens, spec.price_in, cached_price)
    except NotImplementedError:
        return None                                   # Exercise 2 not written yet: the table says so


def run(model: str, mock: bool) -> tuple[list[dict], object]:
    settings = load_settings()
    cfg = "config/models.mock.yaml" if mock else None
    spec = spec_by_name(load_specs(cfg, settings), model)
    provider = make_provider(spec)
    prompt = load_prompt()
    dev = load_dev(EXAMPLES + CALLS)
    prefix = stable_prefix(prompt.text, dev[:EXAMPLES])
    rows = []
    for order in ("A", "B"):
        for n, task in enumerate(dev[EXAMPLES:], start=1):
            c = provider.complete(messages_for(order, prefix, "Document:\n" + task["doc_text"]))
            rows.append({"order": order, "call": n, "in": c.in_tokens, "cached": c.cached_tokens,
                         "out": c.out_tokens, "cost": c.cost_usd, "saving": _saving(c, spec)})
    return rows, spec


def _money(v) -> str:
    return "(Exercise 2)" if v is None else f"${v:.6f}"


def render(rows: list[dict], spec, mock: bool) -> str:
    L = [f"# Prompt caching check: {spec.name} ({spec.model}){'  SIMULATOR, not evidence' if mock else ''}", "",
         f"Prices per million tokens: input {spec.price_in}, cached input "
         f"{spec.price_in if spec.price_cached_in is None else spec.price_cached_in}, output {spec.price_out}.",
         "", "| Order | Call | Input tokens | Cached | Cached share | Cost | Saved by cache |",
         "|---|---|---|---|---|---|---|"]
    for r in rows:
        share = r["cached"] / r["in"] if r["in"] else 0
        L.append(f"| {r['order']} | {r['call']} | {r['in']} | {r['cached']} | {share:.0%} | "
                 f"${r['cost']:.6f} | {_money(r['saving'])} |")
    for order, label in (("A", "stable prefix first"), ("B", "invoice first")):
        part = [r for r in rows if r["order"] == order]
        saved = None if any(r["saving"] is None for r in part) else sum(r["saving"] for r in part)
        L.append(f"\nOrder {order} ({label}): total ${sum(r['cost'] for r in part):.6f}, "
                 f"saved {_money(saved)}, "
                 f"cached share {sum(r['cached'] for r in part) / max(1, sum(r['in'] for r in part)):.0%}")
    total_a = sum(r["cost"] for r in rows if r["order"] == "A")
    L += ["", f"Batch API estimate (not run): about half price, so order A would cost about ${total_a / 2:.6f}, "
          "with results within 24 hours. Use it for work that can wait, never for a user who is waiting."]
    if spec.price_note:
        L += ["", f"Price note: {spec.price_note}"]
    L += ["", "Read it: on a cold start the first call in order A pays full price (nothing is cached yet); later "
          "calls reuse the prefix. If you ran this within the last 5 to 10 minutes, the earlier run left the "
          "prefix in the cache and even call 1 shows cached tokens. Order B never shares a prefix, so nothing is "
          "cached. Caching is not guaranteed: it needs 1,024+ identical leading tokens, a recent earlier call and, for some models, a cache key that sends repeats to the same cache (every lab request carries prompt_cache_key \"aiw-labs\")."]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="luna", help="luna or terra: gpt-4o-mini does not report cache hits on the facilitator's key")
    ap.add_argument("--mock", action="store_true", help="use the offline simulator (no key, no cost)")
    a = ap.parse_args(argv)
    load_env()                                  # reads OPENAI_API_KEY from .env (the real run needs it)
    rows, spec = run(a.model, a.mock)
    out = render(rows, spec, a.mock)
    print(out)
    Path("results").mkdir(exist_ok=True)
    Path("results/caching.md").write_text(out + "\n", encoding="utf-8")
    print("\nSaved results/caching.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
