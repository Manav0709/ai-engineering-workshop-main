"""The Day 2 embedding model, shipped inside the repo so no laptop ever downloads it.

TRAINER ONLY, once, on a machine that can reach huggingface.co:
    python tasks.py package-models
  downloads sentence-transformers/all-MiniLM-L6-v2 (ONNX export, tokenizer, model card) at a pinned revision,
  splits model.onnx into parts under 45 MB (GitHub refuses files over 100 MB and warns above 50 MB, and no
  Git LFS is needed this way), and writes models/all-MiniLM-L6-v2/manifest.json with SHA-256 checksums.
  Commit the folder, and send manifest.json to client IT: it names the model, the revision, the licence
  (Apache 2.0) and the checksums.

  No internet on that machine? Put model.onnx, tokenizer.json and README.md in a folder, then:
    python tasks.py package-models ARGS="--from-dir C:/path/to/folder"

EVERYONE, after setup (no download, no admin rights):
    python tasks.py models
  checks every part against the manifest.

Standard library only, so it runs before or without the .venv.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import urllib.request
from datetime import date
from pathlib import Path

REPO_ID = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "all-MiniLM-L6-v2"
PART_BYTES = 45 * 1024 * 1024
FILES = {"model.onnx": "onnx/model.onnx", "tokenizer.json": "tokenizer.json", "README.md": "README.md"}
LICENCE = "Apache-2.0"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _ssl_context():
    """Trust what the operating system trusts (Windows certificate store), as a browser does. Behind a company
    proxy or antivirus that re-signs web traffic, Python's own check fails with CERTIFICATE_VERIFY_FAILED."""
    import ssl
    try:
        import truststore                       # installed by `python tasks.py setup`
        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except ImportError:
        return ssl.create_default_context()


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ai-engineering-workshop/1.0"})
    with urllib.request.urlopen(req, timeout=120, context=_ssl_context()) as r:
        return r.read()


def pinned_revision() -> str:
    info = json.loads(_get(f"https://huggingface.co/api/models/{REPO_ID}"))
    return info["sha"]


def split(data: bytes, part_bytes: int = PART_BYTES) -> list[bytes]:
    return [data[i:i + part_bytes] for i in range(0, len(data), part_bytes)] or [b""]


def write_package(model: bytes, tokenizer: bytes, card: bytes, out_dir: Path, source: str,
                  revision: str, part_bytes: int = PART_BYTES) -> dict:
    """Write the parts, tokenizer, card and manifest. Returns the manifest."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    parts = []
    for n, chunk in enumerate(split(model, part_bytes), start=1):
        name = f"model.onnx.part{n}"
        (out_dir / name).write_bytes(chunk)
        parts.append({"file": name, "bytes": len(chunk), "sha256": sha256_bytes(chunk)})
    (out_dir / "tokenizer.json").write_bytes(tokenizer)
    (out_dir / "README.md").write_bytes(card)
    manifest = {
        "model": REPO_ID,
        "source": source,
        "revision": revision,
        "licence": LICENCE,
        "packaged_on": date.today().isoformat(),
        "onnx": {"bytes": len(model), "sha256": sha256_bytes(model), "parts": parts},
        "tokenizer": {"file": "tokenizer.json", "sha256": sha256_bytes(tokenizer)},
        "model_card": {"file": "README.md", "sha256": sha256_bytes(card)},
        "note": "Loaded offline by labs/day2/embedder.py. Nothing is downloaded at run time.",
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def read_model_bytes(model_dir: Path = MODEL_DIR) -> bytes:
    """Join the parts, checking every checksum. Raises ValueError on any mismatch."""
    manifest = json.loads((model_dir / "manifest.json").read_text(encoding="utf-8"))
    chunks = []
    for part in manifest["onnx"]["parts"]:
        data = (model_dir / part["file"]).read_bytes()
        if sha256_bytes(data) != part["sha256"]:
            raise ValueError(f"{part['file']} does not match its checksum: re-clone the repository")
        chunks.append(data)
    model = b"".join(chunks)
    if sha256_bytes(model) != manifest["onnx"]["sha256"]:
        raise ValueError("the joined model does not match its checksum: re-clone the repository")
    return model


def check(model_dir: Path = MODEL_DIR) -> int:
    manifest_path = model_dir / "manifest.json"
    if not manifest_path.exists():
        print(f"FAIL  no model in {model_dir.relative_to(model_dir.parents[1])}.")
        print("      The trainer adds it with  python tasks.py package-models  before the repo is shared.")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    try:
        model = read_model_bytes(model_dir)
        tok = (model_dir / manifest["tokenizer"]["file"]).read_bytes()
        if sha256_bytes(tok) != manifest["tokenizer"]["sha256"]:
            raise ValueError("tokenizer.json does not match its checksum: re-clone the repository")
    except (OSError, ValueError) as e:
        print(f"FAIL  {e}")
        return 1
    print(f"PASS  {manifest['model']} (revision {manifest['revision'][:12]}, {manifest['licence']}): "
          f"{len(manifest['onnx']['parts'])} parts, {len(model) / 1e6:.1f} MB, checksums match")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify the packaged model (no download)")
    ap.add_argument("--from-dir", help="package from local files instead of downloading")
    ap.add_argument("--out", default=str(MODEL_DIR))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.check:
        return check(out)
    if a.from_dir:
        src = Path(a.from_dir)
        model, tok, card = ((src / n).read_bytes() for n in ("model.onnx", "tokenizer.json", "README.md"))
        manifest = write_package(model, tok, card, out, f"local folder ({REPO_ID})", "unknown (local files)")
    else:
        try:
            rev = pinned_revision()
            base = f"https://huggingface.co/{REPO_ID}/resolve/{rev}"
            model, tok, card = (_get(f"{base}/{FILES[n]}") for n in ("model.onnx", "tokenizer.json", "README.md"))
        except OSError as e:
            print(f"Download failed ({e}). Use --from-dir with files you already have.")
            return 1
        manifest = write_package(model, tok, card, out, f"https://huggingface.co/{REPO_ID}", rev)
    print(f"Packaged {manifest['model']} into {out}: {len(manifest['onnx']['parts'])} parts. "
          "Commit the folder and send manifest.json to client IT.")
    return check(out)


if __name__ == "__main__":
    sys.exit(main())
