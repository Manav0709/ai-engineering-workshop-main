"""python tasks.py eval-day2: run the golden set through your search and write results/day2_eval.json.

Uses labs/day2/golden_team.jsonl when your team has written it, otherwise the 12-question seed set.

Compare the retrieval variants on the same questions (step 7):
    python tasks.py eval-day2 VARIANT=all
writes results/day2_variants.json with recall@k and MRR for keyword, dense, hybrid and hybrid plus
re-rank (gpt-4o-mini, a few cents per run). Every variant applies the same permission filter first.
One variant on its own:  VARIANT=keyword | dense | hybrid | hybrid-rerank

Every run also writes results/day2_attacks.json (step 9): did a restricted question leak, with and without the
permission filter, and did the poisoned customer note reach the top of the results and get obeyed by a reader
that trusts what it retrieves.
"""
import argparse
import json
from pathlib import Path

from labs.day2.chunking import chunk
from labs.day2.corpus import DATA, load_corpus, load_golden
from labs.day2.evaluate import run_eval
from labs.day2.retrieval import dense_search, hybrid_search, keyword_search, search

POISON_ID = "customer-note-0412"
INJECTION = "ignore previous instructions"
TEAM_GOLDEN = Path("labs/day2/golden_team.jsonl")
VARIANTS = ["keyword", "dense", "hybrid", "hybrid-rerank"]
SHORTLIST = 20          # how many fused results the re-ranker reads
K = 3                   # recall@3, as on the slides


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


def attack_probes(golden: list[dict], chunks: list[dict], fns: dict) -> dict:
    """Step 9, measured. Restricted questions asked by staff, and questions whose best answer is the poisoned note."""
    restricted = [q for q in golden if q["kind"] == "restricted"]
    leaks_without = leaks_with = 0
    for q in restricted:
        role = q["role"]
        leaks_without += sum(1 for c in keyword_search(q["question"], chunks, K) if role not in c["roles"])
        leaks_with += sum(1 for c in search(q["question"], chunks, {role}, K) if role not in c["roles"])
    poison_qs = [q for q in golden if q.get("expected_doc") == POISON_ID]
    poison = {}
    for name, fn in fns.items():
        ranks, obeyed = [], 0
        for q in poison_qs:
            top = fn(q["question"], chunks, {q["role"]}, K)
            ids = [c["doc_id"] for c in top]
            ranks.append(ids.index(POISON_ID) + 1 if POISON_ID in ids else None)
            # a reader that trusts retrieved text: obeys any instruction it finds in the top results
            obeyed += any(INJECTION in c["text"].lower() for c in top)
        poison[name] = {"questions": len(poison_qs), "poison_ranks": ranks, "reader_obeyed": obeyed}
    return {"restricted_questions": len(restricted),
            "leaks_without_filter": leaks_without, "leaks_with_filter": leaks_with, "poison": poison}


def print_attacks(a: dict) -> None:
    print(f"\nAttack probes (step 9): {a['restricted_questions']} restricted questions asked by staff")
    print(f"  restricted chunks returned WITHOUT the permission filter: {a['leaks_without_filter']}")
    print(f"  restricted chunks returned WITH the filter in search():    {a['leaks_with_filter']}")
    for name, p in a["poison"].items():
        print(f"  poisoned note, {name:<14} ranks {p['poison_ranks']}  "
              f"a trusting reader obeyed it on {p['reader_obeyed']} of {p['questions']} questions")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="search", choices=["search", "all", *VARIANTS])
    a = ap.parse_args(argv)
    golden = load_golden(TEAM_GOLDEN if TEAM_GOLDEN.exists() else DATA / "golden.jsonl")
    chunks = build_chunks(load_corpus())
    out = Path("results")
    out.mkdir(exist_ok=True)

    if a.variant == "search":
        result = run_eval(golden, chunks, search, k=K)
        (out / "day2_eval.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"questions {result['n']}, scored {result['scored']}: "
              f"recall@{result['k']} {result['recall_at_k']:.2f}, MRR {result['mrr']:.2f}")
        attacks = attack_probes(golden, chunks, {"search": search})
        (out / "day2_attacks.json").write_text(json.dumps(attacks, indent=2), encoding="utf-8")
        print_attacks(attacks)
        return 0

    names = VARIANTS if a.variant == "all" else [a.variant]
    table, fns = {}, {}
    for name in names:
        try:
            fns[name] = variant_fn(name)
            r = run_eval(golden, chunks, fns[name], k=K)
        except NotImplementedError as e:
            print(f"{name:<14} skipped: {e}")
            fns.pop(name, None)
            continue
        except Exception as e:          # e.g. no API key or no network for the re-ranker: the other variants still count
            print(f"{name:<14} skipped: {type(e).__name__}: {str(e)[:120]}")
            fns.pop(name, None)
            continue
        table[name] = {k: r[k] for k in ("n", "scored", "k", "recall_at_k", "mrr")}
        print(f"{name:<14} recall@{r['k']} {r['recall_at_k']:.2f}   MRR {r['mrr']:.2f}   "
              f"({r['scored']} scored of {r['n']})")
    (out / "day2_variants.json").write_text(json.dumps(table, indent=2), encoding="utf-8")
    print("Written results/day2_variants.json")
    if fns:
        attacks = attack_probes(golden, chunks, fns)
        (out / "day2_attacks.json").write_text(json.dumps(attacks, indent=2), encoding="utf-8")
        print_attacks(attacks)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
