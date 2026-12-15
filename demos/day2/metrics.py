"""Demo: recall@k, MRR and Cohen's kappa (Day 2 deck, slides 25 to 28).

    python tasks.py demo-metrics

Pure arithmetic, offline and free. The numbers match the worked example on slide 26.
"""
from __future__ import annotations

import argparse


def recall_at_k(first_hit_ranks: list[int | None], k: int) -> float:
    """Share of questions whose first relevant passage sits in the top k. None = not retrieved."""
    hits = sum(1 for r in first_hit_ranks if r is not None and r <= k)
    return hits / len(first_hit_ranks)


def mrr(first_hit_ranks: list[int | None]) -> float:
    """Mean reciprocal rank: the average of 1 / rank of the first relevant passage."""
    return sum((1 / r) if r else 0.0 for r in first_hit_ranks) / len(first_hit_ranks)


def cohens_kappa(agree: int, n: int, chance: float) -> float:
    """Agreement corrected for chance: (observed - chance) / (1 - chance)."""
    observed = agree / n
    return (observed - chance) / (1 - chance)


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    ranks = [1, 2, 1, 4, 3]
    print("Retrieval, five questions, first relevant passage at ranks", ranks)
    print(f"  recall@3 = {recall_at_k(ranks, 3):.2f}   (4 of 5 found in the top 3)")
    print(f"  MRR      = {mrr(ranks):.2f}")
    print()
    print("Judge calibration: 40 of 50 answers agree with humans, chance agreement 0.54")
    print(f"  kappa    = {cohens_kappa(40, 50, 0.54):.2f}   (moderate to substantial; see slide 28)")
    print()
    print("Report the number of questions behind every metric. Fifty items is a small sample.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
