# What runs on your laptop and what needs the network

The workshop is built so that almost everything runs on your own laptop. Only a few things call out. This page matches the IT prerequisites.

## On your laptop (no network needed once set up)

| What | Used on |
|---|---|
| Python code, tests, `python tasks.py test`, `python tasks.py rehearse`, `python tasks.py drill-mock` | All days |
| Simulated models (`config/models.mock.yaml`) | Day 1 rehearsal, tests |
| Local embedding model (all-MiniLM-L6-v2, shipped in `models/`, runs on the CPU) | Day 2 |
| Keyword search, vector search, rank fusion (Chroma or FAISS optional) | Day 2 |
| Local mock services (orders, refunds), the agent, the restricted-process sandbox | Day 3 |
| Local attack library, PII detection, policy engine, release gates | Day 4 |
| Your logs and results (`runs/`, `results/`) | All days |

## Needs the network (the allow-list)

| Address | Why | When |
|---|---|---|
| `api.openai.com` | The three language models, and the Day 2 re-ranker (gpt-4o-mini) | Every day |
| Your Langfuse host (given by IT) | Traces for your team | Every day |
| `github.com`, `codeload.github.com` | Getting the code, with the data and the Day 2 model inside | Setup |
| `pypi.org`, `files.pythonhosted.org` | Installing Python packages | Setup, and any later fix |
| `registry.npmjs.org` | OpenCode and the MCP inspector | Setup, Day 3 |

Anything else is **not** allowed. In particular the labs do not use web search, a second AI provider, Hugging Face, Docker Hub or cloud document renderers.

## What never leaves your laptop

Your keys (they stay in `.env`), your documents, and, unless a lab tells you otherwise, the text of prompts and answers (traces are metadata only).

## If a check says an address is blocked

Run `python tasks.py smoke`; it tests each address and tells you which one failed. Send that line to IT. Do not look for a workaround, such as a different host or a personal hotspot, with company data or keys.
