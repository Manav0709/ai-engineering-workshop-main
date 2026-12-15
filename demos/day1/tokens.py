"""Demo: guess the token count (Day 1 deck, slide 5). Tokens, not words, are what you pay for.

    python tasks.py demo-tokens            # add ARGS="--pages 40" to change the contract length

Uses tiktoken if it happens to be installed, otherwise an offline rule of thumb.
Either way, finish by pasting the same lines into a real tokenizer on screen.
"""
from __future__ import annotations

import argparse
import re

from ._show import add_step, pause, table, title, use_step

SAMPLES = [
    ("Please extract the invoice total", "English sentence"),
    ("कृपया चालान का कुल योग निकालें", "Same sentence in Hindi"),
    ("7742-B-18", "Part number"),
    ("Pneumonoultramicroscopicsilicovolcanoconiosis", "A long, rare word"),
]


def rule_of_thumb(text: str) -> int:
    total = 0.0
    for chunk in re.findall(r"\S+", text):
        non_ascii = sum(1 for c in chunk if ord(c) > 127)
        if non_ascii > len(chunk) / 2:
            total += max(1, non_ascii / 1.2)          # Devanagari: roughly a token per 1 to 2 characters
        elif any(c.isdigit() for c in chunk) and len(chunk) > 3:
            total += max(1, len(chunk) / 1.5)         # codes split into small pieces
        elif len(chunk) > 12:
            total += len(chunk) / 3.3                 # long rare words break into many pieces
        else:
            total += max(1, len(chunk) / 4.2)         # ordinary English words
    return int(round(total))


def make_counter():
    try:
        import tiktoken
        enc = tiktoken.get_encoding("o200k_base")
        return (lambda t: len(enc.encode(t))), "tiktoken o200k_base (an OpenAI tokenizer)"
    except Exception:
        return rule_of_thumb, "OFFLINE RULE OF THUMB, approximate: confirm in a real tokenizer on screen"


def main(argv=None) -> int:
    ap = add_step(argparse.ArgumentParser(description=__doc__))
    ap.add_argument("--pages", type=int, default=20)
    a = ap.parse_args(argv)
    use_step(a)
    count, method = make_counter()
    title("Demo: guess the token count", f"counter: {method}")
    print("Write your guess for each line first. Then we reveal.\n")
    rows, base = [], None
    for text, label in SAMPLES:
        print(f"{label}:  {text}")
        pause("everyone writes a guess, then Enter to reveal")
        n = count(text)
        base = base or n
        rows.append((label, len(text), n, f"{n / base:.1f}x"))
        print(f"   -> {n} tokens ({len(text)} characters)\n")
    table(["Text", "Characters", "Tokens", "vs English"], rows)
    lo, hi = a.pages * 500, a.pages * 600
    cin, cout = hi * 3 / 1e6, 1000 * 15 / 1e6
    print(f"A {a.pages}-page contract: {lo:,} to {hi:,} tokens. At the slide-11 illustrative prices "
          f"($3 per million in, $15 per million out, 1,000 tokens out): ${cin:.3f} + ${cout:.3f} = ${cin + cout:.3f}.")
    print("Tokenizers differ between providers: use each provider's own counter for real budgets.")
    print("\nSo what: the Hindi line and the part number cost more than their length suggests.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
