"""Exercise tests. They FAIL until you complete the exercise (run with `python tasks.py exercises`)."""
import pytest

from labs.day2.chunking import chunk
from labs.day2.evaluate import mrr, recall_at_k
from labs.day2.retrieval import search

pytestmark = pytest.mark.exercise

DOC = {"id": "x", "title": "Travel policy", "roles": ["staff"], "version": "v2",
       "text": "Economy class for flights under six hours. Business class needs finance pre-approval."}


def test_chunks_keep_metadata_and_title():
    chunks = chunk(DOC, max_chars=60)
    assert len(chunks) >= 2
    for c in chunks:
        assert c["doc_id"] == "x" and c["version"] == "v2" and c["roles"] == ["staff"]
        assert c["id"] and c["text"].startswith("Travel policy")


def test_chunking_loses_nothing():
    joined = " ".join(c["text"] for c in chunk(DOC, max_chars=60))
    for word in DOC["text"].split():
        assert word in joined


def test_recall_and_mrr_match_slide_26():
    ranks = [1, 2, 1, 4, 3]
    assert recall_at_k(ranks, 3) == 0.8
    assert round(mrr(ranks), 2) == 0.62


def test_permission_filter_sits_inside_search():
    chunks = [
        {"id": "a#1", "doc_id": "a", "version": "v1", "roles": ["finance"], "text": "approval limit finance 5000"},
        {"id": "b#1", "doc_id": "b", "version": "v1", "roles": ["staff"], "text": "approval limit staff expenses"},
    ]
    hits = search("approval limit", chunks, {"staff"}, k=5)
    assert [c["id"] for c in hits] == ["b#1"]
