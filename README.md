# Advanced Enterprise AI Engineering: participant repository

> **Python version: use Python 3.12 (64-bit).** 3.11 and 3.13 also work. **3.14, 3.15 or newer will not install** (`onnxruntime` has no build for them yet), and 3.10 or older is too old.
> Check with `python --version`. If it shows 3.14 or newer, install Python 3.12 from python.org next to it and run setup as `py -3.12 tasks.py setup` (`py --list` shows what is installed). `python tasks.py` prints a PYTHON CHECK line at the top that says whether the Python you ran is supported.

Workshop **Mon 14 – Fri 18 Dec 2026**, 11 AM–6 PM. Delivered by Circlewise Consulting in association with Yung Minds for Gemini Solutions engineers.

You will build, over five days, a small but production-minded AI system: a model gateway (Day 1), enterprise retrieval (Day 2), tool-using agents (Day 3), security, evaluation and release gates (Day 4), and a capstone (Day 5). This one repository holds all five days. You work in your team's copy of it.

> **New to this? Start with [GETTING_STARTED.md](GETTING_STARTED.md).** It takes you from an empty laptop to a passing smoke test, one small step at a time.
>
> **Welcome and setup guide:** [docs/kit-6-participant-welcome-and-setup-guide.md](docs/kit-6-participant-welcome-and-setup-guide.md) (Kit 6: the week, your team, the setup checklist and how you are assessed).
>
> **Your lab handbook and templates:** [docs/kit-1-participant-lab-handbook.md](docs/kit-1-participant-lab-handbook.md) (Kit 1: each day's steps, worksheet and acceptance list) and [docs/kit-3-templates.md](docs/kit-3-templates.md) (Kit 3: the fuller forms behind each hand-in, and the daily exit ticket).
>
> **IT teams:** everything IT needs (software, network allow-list, the model's licence and checksums, keys) is in [it/README.md](it/README.md).

## Software you need on your laptop

Windows 11 is the supported system. Every command runs in PowerShell as `python tasks.py <task>`.

| Software | Version | Used for | Installed by |
|---|---|---|---|
| Python | 3.12, 64-bit (3.11 and 3.13 also work; 3.14 or later is too new) | Every lab | IT |
| Git | Any recent version | Getting the code; the secret check | IT |
| Node.js | 22 or later (v26 is fine) | OpenCode and the MCP inspector | IT |
| Visual Studio Code | Any recent version | Editing; the coding agent | IT |
| LibreOffice (optional) | Any recent version | Day 5 PowerPoint option: renders a deck to PDF to look at it. The automatic deck checks do not need it | IT, if they choose to; otherwise the trainer renders your deck |

You do **not** need Docker, GNU Make, WSL or a GPU. The Day 3 sandbox is a restricted Python process, and the Day 2 model runs on the CPU.

### Which Python version

Use **Python 3.12, 64-bit**. Python 3.11 and 3.13 also work. Python 3.10 or older is too old, and **3.14, 3.15 or newer is too new**.

Why a newer Python can fail: some packages here are not pure Python. `onnxruntime` (which runs the Day 2 embedding model and the Day 1 8-bit copy), `numpy` and `tokenizers` contain compiled code, and their makers publish a ready-built file for each Python version. A new Python release has no ready-built files at first, and the versions pinned in `requirements.txt` (for example `onnxruntime==1.32.0`) were never built for 3.14 or 3.15. pip then stops with `No matching distribution found for onnxruntime`. On the 12 December dry run, a laptop whose default was Python 3.15 failed exactly this way, and Python 3.12 on the same laptop worked.

`python tasks.py setup` checks the version first and stops with the fix if it is outside 3.11 to 3.13. With several Pythons installed, pick one for setup: `py -3.12 tasks.py setup` (`py --list` shows what is installed). Every later command uses the `.venv` automatically.

## The five days

| Day | Theme | Folder | Status |
|---|---|---|---|
| 1 | Model choice, structured output, a resilient gateway | `labs/day1/` | **Ready** |
| 2 | Enterprise retrieval and knowledge systems | `labs/day2/` | **Ready** |
| 3 | Agents, tools and reliable execution | `labs/day3/` | **Ready** |
| 4 | Security, evaluation and governance | `labs/day4/` | **Ready** |
| 5 | Enterprise capstone | `labs/day5/` | **Ready** (starter; teams build the capstone). Data kits for the PowerPoint and market research options are in `labs/day5/options/` |

## What is in the repository

| Path | What it is |
|---|---|
| `GETTING_STARTED.md` | Step-by-step setup for a first-time user |
| `aiw/` | The shared package: our own model gateway, tracing, budgets, config. Used by every day |
| `labs/day1/` to `labs/day5/` | Lab for each day: brief, code, data, documents to fill in, tests |
| `demos/day1/` | The short demos the facilitator runs on Day 1 morning. Re-run them any time (`python tasks.py demo-tokens` and others) |
| `config/models.yaml` | The three models and their prices (filled in and dated) |
| `config/models.mock.yaml` | Offline simulators of the same three models. No key, no network |
| `config/settings.yaml` | Shared settings: cost caps, retries, routing |
| `docs/` | Guides: gateway, what runs where, troubleshooting, platform notes; Kit 6 (welcome and setup), Kit 1 (lab handbook) and Kit 3 (templates) |
| `scripts/` | Smoke test, model packager and check, dataset generator, secret check |
| `models/` | The Day 2 embedding model (all-MiniLM-L6-v2), shipped in the repo so nothing is downloaded |
| `tests/` | Tests for the shared package |
| `it/` | For IT: software, allow-list, the model's licence and checksums, keys |
| `tasks.py` | Every command you need: `python tasks.py` lists them. Works on Windows; no Make needed |
| `AGENTS.md` | Rules for any coding assistant you use in this repo |
| `opencode.json` | OpenCode permissions for this repo: file edits and shell commands ask first, web fetches are refused (shown on Day 3) |
| `runs/`, `results/` | Your logs and results. Created on your laptop, never committed |

## The commands you will use most

| Command | What it does |
|---|---|
| `python tasks.py` | Lists every command |
| `python tasks.py setup` | One-time setup (virtual environment, pinned packages, secret-check hook) |
| `python tasks.py models` | Checks the Day 2 model that ships in the repo |
| `python tasks.py smoke` | Checks your laptop, keys and network. Run it first |
| `python tasks.py smoke-mock` | Same, without needing keys |
| `python tasks.py test` | Runs the tests (no network needed) |
| `python tasks.py try-one` / `python tasks.py try-one-mock` | Runs one invoice through the model and shows every step |
| `python tasks.py benchmark` | Day 1: scores the models on 50 invoices, three times each |
| `python tasks.py drill` | Day 1: failure drill (forced provider outage) |
| `python tasks.py cost` | Day 1: cost per 1,000 tasks |
| `python tasks.py cache-check` | Day 1: prompt caching, stable prefix first against last, on luna by default (`MODEL=terra` also works; `cache-check-mock` runs it offline) |
| `python tasks.py quantize` | Day 1: makes an 8-bit copy of the local model and compares it with the original |
| `python tasks.py ocr-day2` | Day 2: reads the two scanned pages and adds them to the documents (`ocr-day2-mock` runs it offline) |
| `python tasks.py mcp-day3` | Day 3: starts the MCP server, lists its tools and calls them |
| `python tasks.py drift-day4` | Day 4: checks the evaluation history for drift (`ARGS="--simulate"` shows a worked example) |
| `python tasks.py run-day5` | Day 5: the readiness review: six failure drills and the cost-latency audit on your capstone |
| `python tasks.py check-deck ARGS="results/decks/b01-draft.pptx --brief b01"` | Day 5, PowerPoint option: checks a deck against the template, the limits, its sources and the brief |
| `python tasks.py render-deck ARGS="results/decks/b01-draft.pptx"` | Day 5, PowerPoint option, optional: renders a deck to PDF if LibreOffice is installed |
| `python tasks.py check-report ARGS="results/reports/lanternway-v1.md --role staff"` | Day 5, market research option: checks a report's citations, sources and sections; `ARGS="--answers file.jsonl"` scores the 20 golden questions |
| `python tasks.py cache-probe` | For IT and the trainer, not a lab step: does this key get prompt-cache hits, model by model (see [it/cache-hit-check.md](it/cache-hit-check.md)) |

Each lab folder's README lists every step and command for that day.

## The three rules that matter most

1. **Keys live only in `.env`** (and your company vault). Never in code, chat, email or a screenshot. `.env` is git-ignored and a hook blocks any commit containing a key.
2. **Synthetic data only.** Every document here is invented. Do not paste real invoices, customer data or production logs anywhere.
3. **Spend with care.** Every task has a cost cap and every run can have a spending limit. See [docs/gateway-guide.md](docs/gateway-guide.md).

## The company in the labs

Days 1 to 5 use a fictional retailer, **Orchard Row Retail Pvt Ltd**, and synthetic data, so no real business data is involved. A capstone team may use its own use case only with synthetic data and sponsor approval. The fictional name is set in one place (`aiw/company.py`).

## Help

- [docs/troubleshooting.md](docs/troubleshooting.md): the common errors, in plain words
- [docs/what-runs-where.md](docs/what-runs-where.md): what runs on your laptop and what needs the network
- Ask the facilitator, or the IT colleague on the Teams call for setup, keys and network.
