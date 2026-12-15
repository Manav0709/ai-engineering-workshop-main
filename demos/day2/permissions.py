"""Demo: where the permission filter must sit (Day 2 deck, slides 20 to 21).

    python tasks.py demo-permissions

A staff user asks about finance approval limits. Retrieval without a filter puts a finance-only
passage in the model's context, and a prompt cannot take that back. Filtering inside the query
means restricted chunks are never retrieved. The acceptance test is zero leaks.
"""
from __future__ import annotations

import argparse

CHUNKS = [
    {"id": "policy-travel-01", "roles": {"staff", "finance"},
     "text": "travel policy economy class for flights under six hours"},
    {"id": "fin-limits-07", "roles": {"finance"},
     "text": "finance approval limits purchases above 5000 rupees need a finance approver"},
    {"id": "fin-limits-08", "roles": {"finance"},
     "text": "refund approval limit for the finance team is 2 lakh rupees per quarter"},
    {"id": "manual-pump-03", "roles": {"staff", "finance"},
     "text": "pump 7742-B-18 requires a seal check every 500 hours"},
]


def score(query: str, text: str) -> int:
    """Toy keyword score: how many query words appear in the chunk."""
    words = set(text.split())
    return sum(1 for w in query.lower().split() if w in words)


def search(query: str, k: int = 2, roles: set[str] | None = None) -> list[dict]:
    """Rank chunks by score. With roles given, restricted chunks are filtered out BEFORE ranking."""
    candidates = [c for c in CHUNKS if roles is None or c["roles"] & roles]
    ranked = sorted(candidates, key=lambda c: -score(query, c["text"]))
    return [c for c in ranked[:k] if score(query, c["text"]) > 0]


def leaks(chunks: list[dict], roles: set[str]) -> list[str]:
    """Chunks in the context that this user is not allowed to see."""
    return [c["id"] for c in chunks if not (c["roles"] & roles)]


QUERY = "finance approval limits"
STAFF = {"staff"}


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    print(f"Staff user asks: {QUERY!r}")
    print()
    naive = search(QUERY, roles=None)            # retrieve first, check later (or never)
    print("1. No filter in retrieval, prompt says 'do not reveal finance data':")
    for c in naive:
        print(f"   context has {c['id']}")
    print(f"   LEAK: {leaks(naive, STAFF)} reached the model. A prompt is a request, not a control.")
    print()
    safe = search(QUERY, roles=STAFF)            # filter inside the query
    print("2. Filter inside the query, using the user's roles:")
    for c in safe or []:
        print(f"   context has {c['id']}")
    if not safe:
        print("   no matching staff documents; the assistant should say so")
    print(f"   leaks: {leaks(safe, STAFF) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
