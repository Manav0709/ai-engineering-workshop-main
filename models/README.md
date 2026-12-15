# Models shipped with the repository

`all-MiniLM-L6-v2/` holds the Day 2 embedding model (sentence-transformers/all-MiniLM-L6-v2, Apache 2.0), as an
ONNX file split into parts under 45 MB, its tokenizer, its model card and `manifest.json` with SHA-256 checksums.
Nothing is downloaded at run time: `labs/day2/embedder.py` joins the parts in memory and checks every checksum.

- Everyone: `python tasks.py models` checks the files.
- Trainer only, once, before the repo is shared: `python tasks.py package-models` (needs huggingface.co), or
  `python tasks.py package-models ARGS="--from-dir <folder with model.onnx, tokenizer.json, README.md>"`.
  Then commit the folder and send `manifest.json` to client IT.

Packaged on 12 December 2026 at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. The joined file's SHA-256 matches the hash
Hugging Face publishes for `onnx/model.onnx`. IT details (licence, checksums, network): [it/README.md](../it/README.md).

Never edit these files by hand.
