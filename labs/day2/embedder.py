"""The local embedding model for Day 2. Provided; use it in Exercise 2.

all-MiniLM-L6-v2 ships inside the repo (models/all-MiniLM-L6-v2, checked with `python tasks.py models`),
so nothing is downloaded from Hugging Face and nothing leaves your laptop when you embed. It runs on the
CPU through ONNX Runtime: no PyTorch, no GPU.

    from labs.day2.embedder import embed, cosine
    vectors = embed(["first passage", "second passage"])   # one list of 384 floats per text
    score = cosine(vectors[0], vectors[1])                 # 1.0 = same meaning, about 0 = unrelated

Using Chroma (optional): pass ChromaEmbedding() as the collection's embedding_function. Chroma's own
default embedder would try to download a model on first use, which the client network blocks.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "all-MiniLM-L6-v2"


class ModelMissing(RuntimeError):
    pass


class LocalEmbedder:
    """Tokenise, run the ONNX model, mean-pool over real tokens, scale to length 1."""

    def __init__(self, model_dir: Path = MODEL_DIR, max_length: int = 256, session=None, tokenizer=None):
        if session is None or tokenizer is None:
            session, tokenizer = self._load(Path(model_dir), max_length)
        self.session, self.tokenizer = session, tokenizer
        self.inputs = {i.name for i in session.get_inputs()}

    @staticmethod
    def _load(model_dir: Path, max_length: int):
        if not (model_dir / "manifest.json").exists():
            raise ModelMissing("The Day 2 model is not in models/all-MiniLM-L6-v2. Run  python tasks.py models  "
                               "and tell a TA if it fails.")
        import onnxruntime as ort
        from tokenizers import Tokenizer

        from scripts.package_models import read_model_bytes
        manifest = json.loads((model_dir / "manifest.json").read_text(encoding="utf-8"))
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        session = ort.InferenceSession(read_model_bytes(model_dir), opts, providers=["CPUExecutionProvider"])
        tok = Tokenizer.from_file(str(model_dir / manifest["tokenizer"]["file"]))
        tok.enable_truncation(max_length=max_length)
        tok.enable_padding(pad_id=0, pad_token="[PAD]")
        return session, tok

    def embed(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        import numpy as np
        out: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            enc = self.tokenizer.encode_batch(list(texts[i:i + batch_size]))
            ids = np.array([e.ids for e in enc], dtype=np.int64)
            mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
            feeds = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
            hidden = self.session.run(None, {k: v for k, v in feeds.items() if k in self.inputs})[0]
            if hidden.ndim == 3:                                   # token vectors: mean over real tokens
                m = mask[..., None].astype(hidden.dtype)
                hidden = (hidden * m).sum(axis=1) / np.clip(m.sum(axis=1), 1e-9, None)
            norms = np.linalg.norm(hidden, axis=1, keepdims=True)
            out.extend((hidden / np.clip(norms, 1e-12, None)).astype(float).tolist())
        return out


_default: LocalEmbedder | None = None


def embed(texts: list[str]) -> list[list[float]]:
    """Embed texts with the shared local model (loaded once per process)."""
    global _default
    if _default is None:
        _default = LocalEmbedder()
    return _default.embed(texts)


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class ChromaEmbedding:
    """An explicit embedding function for Chroma, so it never fetches its own model."""

    def __call__(self, input):  # Chroma calls it with a list of texts
        return embed(list(input))

    @staticmethod
    def name() -> str:
        return "orchard-row-local-minilm"
