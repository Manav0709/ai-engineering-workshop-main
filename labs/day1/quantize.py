"""Day 1, Step 11: quantization and local inference, measured (deck slides 7 and 8). Run with  python tasks.py quantize.

The approved local model (all-MiniLM-L6-v2, the one Day 2 uses) is stored as 32-bit floats. This step makes an
8-bit copy on YOUR laptop with ONNX Runtime's dynamic quantization, then compares the two on the Day 2 documents
and questions:

  size on disk   memory arithmetic in practice: 4 bytes a weight against 1
  load time      how long the CPU takes to open each model
  speed          milliseconds per passage on this laptop's CPU
  similarity     cosine between each passage's 32-bit and 8-bit vectors (1.0 = identical)
  agreement      do the two models return the same top-5 documents for each question? (EXERCISE 3)

It writes results/quantization.md. Everything runs offline on the CPU: no key, no cost, no GPU.
The 8-bit file goes to models/local/, which git ignores: it is yours, not part of the repository.
"""
from __future__ import annotations

import argparse
import json
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INT8_PATH = ROOT / "models" / "local" / "all-MiniLM-L6-v2-int8.onnx"
CORPUS = ROOT / "labs" / "day2" / "data" / "corpus.jsonl"
GOLDEN = ROOT / "labs" / "day2" / "data" / "golden.jsonl"


def topk_agreement(ranked_a: list[str], ranked_b: list[str], k: int = 5) -> float:
    """EXERCISE 3: the share of the top-k ids that two rankings have in common, from 0.0 to 1.0.

    Compare the first k ids of each list as SETS (order inside the top k does not matter) and divide the
    overlap by k. If either list is shorter than k, divide by the length of the shorter list instead;
    two empty lists agree completely (1.0).
    Example: ["a","b","c"] and ["b","a","d"] with k=3 share {"a","b"}: 2 / 3.
    """
    raise NotImplementedError("Exercise 3: implement topk_agreement() in labs/day1/quantize.py")


def quantize(model_bytes: bytes, out_path: Path = INT8_PATH) -> Path:
    """Write an 8-bit copy of an ONNX model: weights stored as int8, activations quantized while it runs."""
    from onnxruntime.quantization import QuantType, quantize_dynamic

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "fp32.onnx"
        src.write_bytes(model_bytes)
        quantize_dynamic(str(src), str(out_path), weight_type=QuantType.QInt8)
    return out_path


def _session(model: bytes | str):
    import onnxruntime as ort
    opts = ort.SessionOptions()
    opts.log_severity_level = 3
    return ort.InferenceSession(model, opts, providers=["CPUExecutionProvider"])


def _cos(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    return dot / (na * nb) if na and nb else 0.0


def _rank(query_vec, doc_vecs, ids) -> list[str]:
    scored = sorted(zip((_cos(query_vec, v) for v in doc_vecs), ids), key=lambda s: -s[0])
    return [i for _, i in scored]


def compare(fp32, int8, passages: list[str], ids: list[str], questions: list[str], k: int = 5) -> dict:
    """Embed the passages and questions with both embedders and measure the differences.
    fp32 and int8 are objects with .embed(list[str]) -> list[list[float]] (LocalEmbedder, or a test double)."""
    out = {}
    vecs = {}
    for name, emb in (("fp32", fp32), ("int8", int8)):
        emb.embed(passages[:1])                                   # warm-up, so the timing is fair
        t0 = time.perf_counter()
        docs = emb.embed(passages)
        out[f"{name}_ms_per_passage"] = (time.perf_counter() - t0) * 1000 / max(1, len(passages))
        vecs[name] = (docs, emb.embed(questions))
    sims = [_cos(a, b) for a, b in zip(vecs["fp32"][0], vecs["int8"][0])]
    out["mean_cosine"] = sum(sims) / len(sims) if sims else 0.0
    out["min_cosine"] = min(sims) if sims else 0.0
    try:
        agree = [topk_agreement(_rank(q32, vecs["fp32"][0], ids), _rank(q8, vecs["int8"][0], ids), k)
                 for q32, q8 in zip(vecs["fp32"][1], vecs["int8"][1])]
        out["topk_agreement"] = sum(agree) / len(agree) if agree else 1.0
    except NotImplementedError:
        out["topk_agreement"] = None                              # Exercise 3 not written yet
    return out


def render(m: dict, k: int) -> str:
    speedup = m["fp32_ms_per_passage"] / m["int8_ms_per_passage"] if m["int8_ms_per_passage"] else 0
    agree = "(Exercise 3)" if m["topk_agreement"] is None else f"{m['topk_agreement']:.0%}"
    return "\n".join([
        "# Quantization check: all-MiniLM-L6-v2, 32-bit against 8-bit (this laptop's CPU)", "",
        "| Measure | 32-bit | 8-bit |", "|---|---|---|",
        f"| Size on disk | {m['fp32_mb']:.1f} MB | {m['int8_mb']:.1f} MB ({m['int8_mb'] / m['fp32_mb']:.0%} of 32-bit) |",
        f"| Load time | {m['fp32_load_s']:.2f} s | {m['int8_load_s']:.2f} s |",
        f"| Speed | {m['fp32_ms_per_passage']:.1f} ms a passage | {m['int8_ms_per_passage']:.1f} ms a passage "
        f"({speedup:.1f}x) |", "",
        f"Similarity of each passage's two vectors: mean {m['mean_cosine']:.4f}, lowest {m['min_cosine']:.4f}.",
        f"Top-{k} documents in common across the {m['questions']} seed questions: {agree}.", "",
        "Read it: memory is parameters x bytes a weight, so 8-bit is about a quarter of 32-bit. The question is "
        "whether quality holds on YOUR task: here, whether search still finds the same documents. Write the "
        "numbers and your decision in labs/day1/docs/model_decision_record.md (local inference row)."])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-k", type=int, default=5)
    a = ap.parse_args(argv)
    from labs.day2.embedder import MODEL_DIR, LocalEmbedder, ModelMissing
    from scripts.package_models import read_model_bytes
    try:
        model = read_model_bytes(MODEL_DIR)
    except FileNotFoundError:
        raise SystemExit(str(ModelMissing("The model is not in models/all-MiniLM-L6-v2 yet: run  python tasks.py "
                                          "models  and tell the facilitator if it fails.")))
    if not INT8_PATH.exists():
        print("Quantizing to 8-bit (about a minute)...")
        quantize(model)
    m: dict = {"fp32_mb": len(model) / 1e6, "int8_mb": INT8_PATH.stat().st_size / 1e6}
    t0 = time.perf_counter()
    fp32 = LocalEmbedder()
    m["fp32_load_s"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    int8 = LocalEmbedder(session=_session(str(INT8_PATH)), tokenizer=fp32.tokenizer)
    m["int8_load_s"] = time.perf_counter() - t0
    docs = [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines() if line.strip()]
    golden = [json.loads(line) for line in GOLDEN.read_text(encoding="utf-8").splitlines() if line.strip()]
    m.update(compare(fp32, int8, [f"{d['title']}. {d['text']}" for d in docs], [d["id"] for d in docs],
                     [g["question"] for g in golden], a.k))
    m["questions"] = len(golden)
    out = render(m, a.k)
    print(out)
    Path("results").mkdir(exist_ok=True)
    Path("results/quantization.md").write_text(out + "\n", encoding="utf-8")
    print("\nSaved results/quantization.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
