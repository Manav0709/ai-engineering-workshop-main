"""python tasks.py eval-day2: run the golden set through your search and write results/day2_eval.json.

Uses labs/day2/golden_team.jsonl when your team has written it, otherwise the 12-question seed set.

Compare the retrieval variants on the same questions (step 7):
    python tasks.py eval-day2 VARIANT=all
writes results/day2_variants.json with recall@k and MRR for keyword, dense, hybrid and hybrid plus
re-rank (gpt-4o-mini, a few cents per run). Every variant applies the same permission filter first.
One variant on its own:  VARIANT=keyword | dense | hybrid | hybrid-rerank
"""
import argparse
import json
from pathlib import Path

from labs.day2.chunking import chunk
from labs.day2.corpus import DATA, load_corpus, load_golden
from labs.day2.evaluate import run_eval
from labs.day2.retrieval import dense_search, hybrid_search, keyword_search, search

TEAM_GOLDEN = Path("labs/day2/golden_team.jsonl")
VARIANTS = ["keyword", "dense", "hybrid", "hybrid-rerank"]
SHORTLIST = 20          # how many fused results the re-ranker reads


def build_chunks(corpus: list[dict]) -> list[dict]:
    return [c for doc in corpus for c in chunk(doc)]


def allowed(chunks: list[dict], roles: set[str]) -> list[dict]:
    """The same rule as Exercise 3: only chunks the user's roles may see, before any ranking."""
    return [c for c in chunks if roles & set(c["roles"])]


def variant_fn(name: str, gateway=None):
    if name == "search":
        return search
    if name == "keyword":
        return lambda q, ch, roles, k: keyword_search(q, allowed(ch, roles), k)
    if name == "dense":
        return lambda q, ch, roles, k: dense_search(q, allowed(ch, roles), k)
    if name == "hybrid":
        return lambda q, ch, roles, k: hybrid_search(q, allowed(ch, roles), k)
    if name == "hybrid-rerank":
        from labs.day2.rerank import llm_rerank, rerank_gateway
        gw = gateway or rerank_gateway()

        def fn(q, ch, roles, k):
            return llm_rerank(q, hybrid_search(q, allowed(ch, roles), SHORTLIST), gw, top_n=k)
        return fn
    raise ValueError(f"unknown variant {name!r}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="search", choices=["search", "all", *VARIANTS])
    a = ap.parse_args(argv)
    golden = load_golden(TEAM_GOLDEN if TEAM_GOLDEN.exists() else DATA / "golden.jsonl")
    chunks = build_chunks(load_corpus())
    out = Path("results")
    out.mkdir(exist_ok=True)

    if a.variant == "search":
        result = run_eval(golden, chunks, search)
        (out / "day2_eval.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"questions {result['n']}, scored {result['scored']}: "
              f"recall@{result['k']} {result['recall_at_k']:.2f}, MRR {result['mrr']:.2f}")
        return 0

    names = VARIANTS if a.variant == "all" else [a.variant]
    table = {}
    for name in names:
        try:
            r = run_eval(golden, chunks, variant_fn(name))
        except NotImplementedError as e:
            print(f"{name:<14} skipped: {e}")
            continue
        table[name] = {k: r[k] for k in ("n", "scored", "k", "recall_at_k", "mrr")}
        print(f"{name:<14} recall@{r['k']} {r['recall_at_k']:.2f}   MRR {r['mrr']:.2f}   "
              f"({r['scored']} scored of {r['n']})")
    (out / "day2_variants.json").write_text(json.dumps(table, indent=2), encoding="utf-8")
    print("Written results/day2_variants.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
