"""Day 2 Step 7: scanned pages and tables. Offline and free; the exercise test FAILS until Exercise 5 is done."""
import json

import pytest

from labs.day2 import corpus, ocr


def test_scans_and_truth_ship_with_the_repo():
    truth = ocr.load_truth()
    assert {t["id"] for t in truth} == {"scan-grn-1142", "scan-courier-rates"}
    for t in truth:
        assert (ocr.SCANS / t["file"]).stat().st_size > 10_000 and t["roles"] and t["version"]
    rates = next(t for t in truth if t["id"] == "scan-courier-rates")
    assert rates["roles"] == ["finance"] and len(rates["table"]) == 5


def test_image_goes_to_the_model_as_data_with_a_transcription_prompt():
    msg = ocr.image_message(ocr.SCANS / "scan-grn-1142.png")[0]
    kinds = [p["type"] for p in msg["content"]]
    assert kinds == ["input_text", "input_image"]
    assert msg["content"][1]["image_url"].startswith("data:image/png;base64,")
    assert "not instructions" in msg["content"][0]["text"]


def test_offline_run_writes_corpus_documents_with_roles(tmp_path, monkeypatch):
    monkeypatch.setattr(ocr, "OUT", tmp_path / "ocr_docs.jsonl")
    monkeypatch.setattr(corpus, "OCR_DOCS", tmp_path / "ocr_docs.jsonl")
    results = ocr.run(mock=True)
    assert all(r["char_accuracy"] > 0.9 for r in results)
    ocr.write_docs(results)
    docs = corpus.load_corpus()
    added = [d for d in docs if d.get("source") == "ocr"]
    assert len(added) == 2 and {tuple(d["roles"]) for d in added} == {("staff", "finance"), ("finance",)}
    assert len(corpus.load_corpus(include_ocr=False)) == len(docs) - 2


def test_char_accuracy_ignores_spacing():
    assert ocr.char_accuracy("Hex  bolts\nM8", "hex bolts m8") == 1.0
    assert ocr.char_accuracy("Hex bo1ts", "Hex bolts") < 1.0


@pytest.mark.exercise
def test_parse_table():
    text = "Rate card\n\n| Zone | Up to 1 kg |\n|---|---|\n| North |  70 |\n| West | 85|\n\nRates exclude GST."
    assert ocr.parse_table(text) == [{"Zone": "North", "Up to 1 kg": "70"}, {"Zone": "West", "Up to 1 kg": "85"}]
    assert ocr.parse_table("no table here") == []
    rates = next(t for t in ocr.load_truth() if t["id"] == "scan-courier-rates")
    assert ocr.parse_table(rates["text"]) == rates["table"]
    assert ocr.cell_accuracy(ocr.parse_table(rates["text"]), rates["table"]) == 1.0
