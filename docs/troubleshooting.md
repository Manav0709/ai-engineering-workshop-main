# Troubleshooting

Find your message, follow the fix. If it is not here, copy the **whole** message to the facilitator, or post it in the Teams chat (never a key).

## Setup

| Message | What it means | Fix |
|---|---|---|
| `Python 3.11 or newer is needed` | The Python you ran is too old | Run setup with a newer one: `py -3.12 tasks.py setup` |
| `python` opens the Microsoft Store | The Store shortcut is first on PATH | Use `py` instead of `python`, or ask IT (see `docs/platform-windows.md`) |
| `externally-managed-environment` | You ran `pip install` yourself | Do not. Use `python tasks.py setup`; it makes its own environment |
| `THESE PACKAGES DO NOT MATCH THE HASHES` | A download was altered or corrupted, or a proxy rewrote it | Run `python tasks.py setup` again. If it repeats, tell IT; do not bypass |
| `Could not find a version that satisfies` / timeouts on pypi | Network blocks `pypi.org` or `files.pythonhosted.org` | Run `python tasks.py smoke-mock` to see which; send it to IT |
| SSL / certificate errors | Your company inspects HTTPS | Ask IT for the company certificate file and how to set `SSL_CERT_FILE` |
| `Permission denied` on a file in the repo | Wrong folder, or a synced folder locks files | Clone into `Documents`, not OneDrive |
| `No virtual environment yet` | Setup has not run in this folder | `python tasks.py setup` |

## Keys and models

| Message | Fix |
|---|---|
| `OPENAI_API_KEY is not set` | Fill in `.env`. No spaces, no quotes |
| `HTTP 401` | Key wrong or revoked; ask your team lead |
| `HTTP 404 ... model` | Model name wrong or not enabled for your project |
| `HTTP 400 ... unsupported parameter: temperature` | In `config/models.yaml` set `temperature: null` for that model |
| `budget or quota is used up` | Tell the IT colleague on the Teams call; do not create your own key |
| `prices are 0` | The prices in `config/models.yaml` were cleared: restore them from git (`git checkout config/models.yaml`) |
| Replies cut off or `output_truncated` | Raise `max_output_tokens` or lower `reasoning_effort` |
| Very slow replies | Lower `reasoning_effort` or `--workers` |

## Langfuse

| Message | Fix |
|---|---|
| `Langfuse is not configured` | Add the three `LANGFUSE_*` values to `.env`. Everything still works without it |
| `Langfuse check failed` | Public and secret keys are from different projects, or the host is wrong. Check each value |
| Traces missing in the Langfuse screen | Wait a few seconds and refresh; check you are in **your team's** project |

## Git

| Message | Fix |
|---|---|
| Commit blocked: `possible secret` | Believe it. Remove the key from the file and commit again. If it was real, tell your team lead |
| `.env` shows in `git status` | Should not happen. Run `python tasks.py setup` again and tell the facilitator |

## Day 2 model and Day 3 sandbox

| Message | Fix |
|---|---|
| `no model in models/all-MiniLM-L6-v2` | The model has not been added to your copy yet: tell the facilitator |
| `does not match its checksum` | A model file is damaged: delete the folder and re-clone, or `git checkout models/` |
| `ModelMissing` when you run dense search | Run `python tasks.py models`, then tell the facilitator if it fails |
| A sandbox probe shows `FAIL` | Copy `results/sandbox_proof.md` to the facilitator. Do not edit `restricted_run.py` to make it pass |
| `WARNING: the memory limit could not be set` | The time limit still applies; tell the facilitator so the Windows Job Object can be checked |

## Still stuck

Run `python tasks.py smoke` and send the output. It is written to be safe to share: it never prints key values.

## Python version

The workshop needs Python 3.11, 3.12 or 3.13 (64-bit); 3.12 is the safest choice. Python 3.10 or older is too old, and 3.14 or later is too new: some packages, `onnxruntime` for the local Day 2 model, have no build for it yet, and the install stops with `No matching distribution found for onnxruntime`.

Check with `python --version`. If it is outside the range, install Python 3.12 from python.org (it can sit next to the other one), delete any half-built `.venv` folder, and run `py -3.12 tasks.py setup`. Later commands use the `.venv` automatically.
