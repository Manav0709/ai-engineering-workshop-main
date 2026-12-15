"""Demo: cost per correct task beats list price (Day 1 deck, slides 10 to 12).

    python tasks.py demo-cost                                   # the slide-11 exercise
    python tasks.py demo-cost ARGS="--accuracy 0.9 --fix-cost 5"  # change any number live

Prices are illustrative. Real prices come from each provider's price page.
"""
from __future__ import annotations

import argparse

from ._show import add_step, pause, table, title, use_step

USD_INR = 85.0   # illustrative exchange rate for the monthly line; change with --usd-inr


def per_task(tin, tout, pin, pout, attempts=1.0, cached_share=0.0, discount=0.0, batch=False):
    cin = tin * pin / 1e6 * (1 - cached_share * discount)
    return (cin + tout * pout / 1e6) * attempts * (0.5 if batch else 1.0)


def main(argv=None) -> int:
    ap = add_step(argparse.ArgumentParser(description=__doc__))
    ap.add_argument("--in-tokens", type=int, default=12000)
    ap.add_argument("--out-tokens", type=int, default=1000)
    ap.add_argument("--in-price", type=float, default=3.0, help="USD per million input tokens (illustrative)")
    ap.add_argument("--out-price", type=float, default=15.0, help="USD per million output tokens (illustrative)")
    ap.add_argument("--accuracy", type=float, default=0.80)
    ap.add_argument("--attempts", type=float, default=1.0, help="average calls per task, retries and repairs included")
    ap.add_argument("--fix-cost", type=float, default=0.50, help="USD for a person to fix one wrong answer")
    ap.add_argument("--cached-share", type=float, default=0.5)
    ap.add_argument("--cache-discount", type=float, default=0.9)
    ap.add_argument("--docs-per-month", type=int, default=10000)
    ap.add_argument("--usd-inr", type=float, default=USD_INR)
    a = ap.parse_args(argv)
    use_step(a)
    title("Demo: cost per correct task", "illustrative prices: always read each provider's own price page")

    print("Part 1. The slide-10 example (paise)")
    table(["Model", "Per task", "Right", "Per correct"],
          [(n, f"{c} paise", f"{acc:.0%}", f"{c / acc:.1f} paise") for n, c, acc in (("Model A", 4, .5), ("Model B", 6, .9))])
    print("The cheaper model is dearer once you count its mistakes.\n")
    pause()

    print("Part 2. Team exercise (slide 11): let the room call the answer first")
    base = per_task(a.in_tokens, a.out_tokens, a.in_price, a.out_price, a.attempts)
    print(f"  input   {a.in_tokens:,} tokens x ${a.in_price}/M  = ${a.in_tokens * a.in_price / 1e6:.4f}")
    print(f"  output  {a.out_tokens:,} tokens x ${a.out_price}/M = ${a.out_tokens * a.out_price / 1e6:.4f}")
    print(f"  cost per task         = ${base:.4f}  (x {a.attempts:g} attempt(s))")
    print(f"  cost per correct task = ${base:.4f} / {a.accuracy:.2f} = ${base / a.accuracy:.4f}")
    wrong = 1 - a.accuracy
    print(f"  + a person fixing the {wrong:.0%} wrong answers at ${a.fix_cost:.2f} each = ${wrong * a.fix_cost:.3f} per task")
    print(f"  all-in cost per correct task = ${(base + wrong * a.fix_cost) / a.accuracy:.4f}\n")
    pause()

    print("Part 3. Four levers (slide 12) on the same task")
    lev = [("As is", base),
           (f"Prompt caching ({a.cached_share:.0%} of input cached, {a.cache_discount:.0%} off)",
            per_task(a.in_tokens, a.out_tokens, a.in_price, a.out_price, a.attempts, a.cached_share, a.cache_discount)),
           ("Batch API (about half price, results within 24 h)",
            per_task(a.in_tokens, a.out_tokens, a.in_price, a.out_price, a.attempts, batch=True)),
           ("Output capped at half the length",
            per_task(a.in_tokens, a.out_tokens // 2, a.in_price, a.out_price, a.attempts))]
    table(["Lever", "Cost", "vs as is"], [(n, f"${c:.4f}", f"{(c / base - 1) * 100:+.0f}%") for n, c in lev])
    print("Cache and batch terms vary by provider, and some charge to write the cache.\n")

    m = base * a.docs_per_month
    print(f"Part 4. At {a.docs_per_month:,} documents a month: about ${m:,.0f} of API spend "
          f"(about Rs {m * a.usd_inr:,.0f} at Rs {a.usd_inr:g} per USD).")
    print("Self-hosting wins only where steady volume or data rules make a fixed GPU bill cheaper than this line.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
