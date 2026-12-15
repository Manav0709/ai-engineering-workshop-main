"""Demo: hybrid search with Reciprocal Rank Fusion (Day 2 deck, slides 11 to 13).

    python tasks.py demo-fusion

Keyword search finds exact codes; meaning search finds paraphrases. RRF merges the two
ranked lists with score = sum of 1 / (60 + rank). Document B wins because both lists rank it high.
"""
from __future__ import annotations

import argparse

RRF_K = 60


def rrf(*rankings: list[str]) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (RRF_K + rank)
    return sorted(scores.items(), key=lambda item: -item[1])


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    keyword = ["A", "B", "C"]   # BM25: exact words and codes, e.g. part number 7742-B-18
    meaning = ["D", "B", "E"]   # embeddings: 'cancel my contract' near 'termination notice'
    print("Keyword ranking:", keyword)
    print("Meaning ranking:", meaning)
    print()
    for doc, score in rrf(keyword, meaning):
        print(f"  {doc}  RRF score {score:.4f}")
    top = rrf(keyword, meaning)[0][0]
    print()
    print(f"{top} wins: it is ranked high by both lists.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
