"""Load the Day 2 corpus and the seed golden set. Provided; do not change.

After the OCR step (python tasks.py ocr-day2), load_corpus() also returns the two scanned documents from
results/ocr_docs.jsonl, with their titles, versions and allowed roles.
"""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data"
OCR_DOCS = Path(__file__).resolve().parents[2] / "results" / "ocr_docs.jsonl"


def load_jsonl(path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def load_corpus(path=DATA / "corpus.jsonl", include_ocr: bool = True) -> list[dict]:
    docs = load_jsonl(path)
    if Path(path) == DATA / "corpus.jsonl" and (DATA / "corpus_extra.jsonl").exists():
        docs += load_jsonl(DATA / "corpus_extra.jsonl")      # the larger, harder corpus (60 documents)
    if include_ocr and OCR_DOCS.exists():
        docs += load_jsonl(OCR_DOCS)
    return docs


def load_golden(path=DATA / "golden.jsonl") -> list[dict]:
    return load_jsonl(path)
