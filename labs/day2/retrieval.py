"""Retrieval for the Day 2 lab. Parts marked EXERCISE are yours to write.

Keyword search is provided. Dense search uses the local embedding model in labs/day2/embedder.py
(it ships inside the repo; nothing is downloaded). The permission filter must
sit INSIDE search(), before ranking: a prompt that says "do not reveal" is not a control (deck slides 20 and 21).
"""
from demos.day2.fusion import rrf
from labs.day2.embedder import cosine, embed


def _words(text: str) -> set[str]:
    return set(text.lower().replace(",", " ").replace(".", " ").split())


def keyword_search(query: str, chunks: list[dict], k: int = 5) -> list[dict]:
    """Provided: rank chunks by how many query words they contain."""
    q = _words(query)
    scored = [(len(q & _words(c["text"])), c) for c in chunks]
    ranked = sorted([s for s in scored if s[0] > 0], key=lambda s: -s[0])
    return [c for _, c in ranked[:k]]


def dense_search(query: str, chunks: list[dict], k: int = 5) -> list[dict]:
    """EXERCISE 2: embed the query and every chunk, then rank the chunks by cosine similarity to the query.

    Use the local model:  from labs.day2.embedder import embed, cosine
    (embed() takes a list of texts and returns one vector per text; tip: embed all chunks in one call.)
    """
    if k <= 0 or not chunks:
        return []

    vectors = embed([query, *(c["text"] for c in chunks)])
    query_vector = vectors[0]
    chunk_vectors = vectors[1:]
    ranked = sorted(
        zip(chunks, chunk_vectors),
        key=lambda item: cosine(query_vector, item[1]),
        reverse=True,
    )
    return [chunk for chunk, _ in ranked[:k]]


def hybrid_search(query: str, chunks: list[dict], k: int = 5) -> list[dict]:
    """Provided: fuse keyword and dense rankings with Reciprocal Rank Fusion."""
    keyword = [c["id"] for c in keyword_search(query, chunks, k)]
    dense = [c["id"] for c in dense_search(query, chunks, k)]
    by_id = {c["id"]: c for c in chunks}
    return [by_id[i] for i, _ in rrf(keyword, dense)][:k]


def search(query: str, chunks: list[dict], roles: set[str], k: int = 5) -> list[dict]:
    """EXERCISE 3: permission filter inside the search.

    Drop every chunk whose roles do not overlap the user's roles BEFORE ranking, then rank the rest with
    keyword_search. A restricted chunk must never be returned, for any query. The acceptance test checks this.
    """
    if k <= 0:
        return []

    allowed_chunks = [
        chunk
        for chunk in chunks
        if roles & set(chunk["roles"])
    ]
    return keyword_search(query, allowed_chunks, k)
