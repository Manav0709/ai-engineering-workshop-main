"""Metrics for the Day 2 lab. Parts marked EXERCISE are yours (deck slides 25 and 26).

first_hit_rank() and run_eval() are provided. Recall@k and MRR are yours to write.
Questions with no expected document (restricted or no-answer) are excluded from recall and MRR; they are
scored separately: restricted items by the permission test, no-answer items by hallucination.
"""


def recall_at_k(first_hit_ranks: list, k: int) -> float:
    """EXERCISE 4: share of questions whose first relevant chunk is in the top k. None means not found."""
    if not first_hit_ranks:
        return 0.0

    hits = sum(
        1
        for rank in first_hit_ranks
        if rank is not None and rank <= k
    )
    return hits / len(first_hit_ranks)


def mrr(first_hit_ranks: list) -> float:
    """EXERCISE 4: mean reciprocal rank, the average of 1 / rank (0 when not found)."""
    if not first_hit_ranks:
        return 0.0

    reciprocal_ranks = [
        1.0 / rank
        for rank in first_hit_ranks
        if rank is not None
    ]
    return sum(reciprocal_ranks) / len(first_hit_ranks)


def first_hit_rank(question: dict, results: list[dict]):
    """Provided: 1-based rank of the first result from the expected document, or None."""
    expected = question.get("expected_doc")
    if not expected:
        return None
    for rank, chunk in enumerate(results, start=1):
        if chunk["doc_id"] == expected:
            return rank
    return None


def run_eval(golden: list[dict], chunks: list[dict], search_fn, k: int = 5) -> dict:
    """Provided: run every question as its own role through search_fn and collect the metrics."""
    ranks = []
    for q in golden:
        results = search_fn(q["question"], chunks, {q["role"]}, k)
        ranks.append(first_hit_rank(q, results))
    scored = [r for q, r in zip(golden, ranks) if q.get("expected_doc")]
    scored_ranks = [r for q, r in zip(golden, ranks) if q.get("expected_doc")]
    return {"n": len(golden), "scored": len(scored), "k": k,
            "recall_at_k": recall_at_k(scored_ranks, k), "mrr": mrr(scored_ranks), "ranks": ranks}
