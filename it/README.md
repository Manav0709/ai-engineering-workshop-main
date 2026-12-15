# For IT: what this repository needs

> **Install Python 3.12, 64-bit, on every laptop** (3.11 or 3.13 also work). **Do not install 3.14, 3.15 or newer as the only Python:** the pinned `onnxruntime==1.32.0` has no build for them, so setup fails with `No matching distribution found for onnxruntime`. If a newer Python is already the default, install 3.12 next to it; participants then run `py -3.12 tasks.py setup`.

**Advanced Enterprise AI Engineering**, Gemini Solutions, Mon 14 to Fri 18 December 2026. Delivered by Circlewise Consulting in association with Yung Minds. Facilitator: Ravi Parwan.

This one repository is everything participants and IT need. It carries the code, the synthetic data, and the Day 2 language model, so nothing else is downloaded from model hubs or container registries. A laptop needs four pre-installed tools, five network destinations and no admin rights.

## At a glance

| Question | Answer |
|---|---|
| Operating system | Windows 11 (native; no WSL2) |
| Admin rights for participants | Not needed. Everything installs into a `.venv` folder inside the repository |
| Docker, WSL2, GNU Make, GPU, Tesseract | Not used |
| Size of the repository | About 111 MB, of which 90 MB is the Day 2 model. About 350 MB of Python packages lands in `.venv` at setup |
| Data | Synthetic only. No production, customer or confidential data in any lab |
| Anything listening on a network port | No. The Day 3 MCP server talks over standard input and output, not a port |
| Hugging Face access | Not needed. The model is inside the repository |

## 1. Software on each laptop

| Software | Version | Used for | Who installs |
|---|---|---|---|
| Python | **3.12, 64-bit** (3.11 and 3.13 also work; **not 3.14 or later**) | Every lab | IT (already agreed) |
| Git | Any recent version | Cloning the repository; the secret-check hook | IT (already agreed) |
| Node.js | 22 or later (v26 is fine) | OpenCode and the MCP inspector (Day 3) | IT (already agreed) |
| Visual Studio Code | Any recent version | Editing | IT (already agreed) |
| LibreOffice | Any recent version | **Optional.** Renders a Day 5 deck to PDF so a team can look at it | IT, only if IT chooses (see below) |

**Python 3.12, please, not the newest release.** Some packages (`onnxruntime`, `numpy`, `tokenizers`) ship compiled code built for each Python version, and the pinned versions have no build for Python 3.14 or later, so setup fails there with `No matching distribution found for onnxruntime`. A laptop whose default Python was 3.15 failed this way in the 12 December dry run. Python 3.12 can be installed next to a newer one; participants then run `py -3.12 tasks.py setup`.

**LibreOffice is optional and is not in the repository.** Only the Day 5 PowerPoint capstone option touches it, and its automatic checks run in Python without it. The facilitator renders decks for any team that wants to see them. It is not shipped in the repository for three reasons:

- The Windows installer is about 350 MB. GitHub refuses any file over 100 MB, and every participant would download it with every clone.
- The standard MSI installs for all users, which needs admin rights. Participants could not run it.
- The licence (Mozilla Public License 2.0) does allow redistribution, so if IT prefers to install it, use the official MSI from libreoffice.org with your normal software deployment.

`python tasks.py smoke` reports LibreOffice as optional and does not fail without it.

## 2. Python packages

`python tasks.py setup` creates `.venv` inside the repository and installs `requirements.txt` with `pip --require-hashes`. Every package is pinned to an exact version with its SHA-256 hashes, so pip refuses any file that differs from the reviewed one. No package is installed system-wide.

| Direct dependency | Why |
|---|---|
| openai | The official OpenAI SDK (Responses API) |
| pydantic, pyyaml, httpx | Data contracts, configuration, the network check |
| langfuse | Tracing to the team's Langfuse project |
| pytest, pre-commit | Tests; the hook that blocks keys and `.env` files from commits |
| onnxruntime, tokenizers, numpy, onnx | Day 1 and Day 2: run and quantize the local model on the CPU |
| mcp | Day 3: the MCP server over standard input and output |
| python-pptx, python-docx, openpyxl, pypdf | Day 5: read and write Office files and PDFs for the two document-heavy capstone options |

The full list, with every indirect dependency, is in `requirements.txt` (generated from `requirements.in` with `python tasks.py lock`). PyTorch is not used.

## 3. The local model

| Item | Value |
|---|---|
| Model | sentence-transformers/all-MiniLM-L6-v2 (ONNX export), a small text-embedding model |
| Revision | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` (packaged 12 December 2026) |
| Licence | Apache 2.0. The model card is shipped beside it as `README.md` |
| Where | `models/all-MiniLM-L6-v2/`: the ONNX file in two parts under 45 MB, the tokenizer, the model card, `manifest.json` |
| SHA-256 of the whole model file | `6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452`, identical to the hash Hugging Face publishes for `onnx/model.onnx` |
| Checksums | `manifest.json` lists the SHA-256 of each part, the whole model, the tokenizer and the model card |
| Check on a laptop | `python tasks.py models` joins the parts in memory and checks every checksum |
| Network at run time | None. `HF_HUB_OFFLINE=1` is set in `.env.example`, and the code loads only from the local folder |

The model is split only to stay under GitHub's file limit, so a plain `git clone` carries it with no Git LFS. On Day 1, `python tasks.py quantize` writes an 8-bit copy to `models/local/`, which stays on the laptop and is never committed.

## 4. Network allow-list

The same destinations must work from the venue, from home and through the corporate VPN. The list is also in [`allowlist.txt`](allowlist.txt).

| Destination | Why | When |
|---|---|---|
| `api.openai.com` | The three models, including the Day 2 re-ranker and image reader | Every day |
| The Langfuse host URL (Gemini Solutions' own) | Traces for each team | Every day |
| `github.com`, `codeload.github.com` | Cloning the repository, with the data and model inside | Setup, and pulls during the week |
| `pypi.org`, `files.pythonhosted.org` | `python tasks.py setup` installs the Python packages | Setup, and any later fix |
| `registry.npmjs.org` | OpenCode and the MCP inspector | Setup, Day 3 |

Not needed: Hugging Face, Docker registries, web search, any second AI provider, any cloud document renderer.

**If a proxy inspects TLS**, its root certificate must be trusted by Python, pip, Git and npm, or these destinations exempted. Certificate errors are the most common first-day failure. `python tasks.py smoke` tests these destinations and names any that fails.

## 5. Keys and accounts

| Item | Status |
|---|---|
| Facilitator OpenAI key, all three models enabled | In hand |
| Team OpenAI keys (one project per team, all three models enabled) | Gemini Solutions IT issues them to the teams |
| Prompt-cache check on a team key (optional) | Optional: the labs now send a cache key, so caching works without it. To confirm on a team key, follow [`cache-hit-check.md`](cache-hit-check.md) (about 15 minutes) |
| Langfuse: one project per team plus one for the facilitator, keys and host URL | To be issued by Gemini Solutions |
| GitHub access for participants | To be confirmed when the repository is published |

Keys live only in each laptop's `.env` file or the client's vault, never in email or chat. `.env` is ignored by Git, and the pre-commit hook blocks any commit that contains a key.

## 6. What a participant runs, and what it should show

| Command | Expected result |
|---|---|
| `git clone <repository URL>` then `cd ai-engineering-workshop` | About 111 MB downloaded |
| `python tasks.py setup` | `Setup finished`. No admin prompt |
| `python tasks.py models` | `PASS ... 2 parts, 90.4 MB, checksums match` |
| `python tasks.py test` | All tests pass, with no network needed |
| `python tasks.py smoke` | Each destination reachable; keys found once they are in `.env` |

## 7. Security and data

- **Synthetic data only.** Every document, order, ticket, company and person in the labs is invented. The Day 4 redaction lab seeds fictitious PAN- and Aadhaar-format numbers; none is real.
- **Agent-written code** runs in the Day 3 restricted process: a fresh empty folder, no keys in its environment, file, network and process access refused by an audit hook, and time and memory limits enforced from outside through a Windows Job Object. It needs no admin rights.
- **Writes** in the labs go only to the repository's `results/` folder, and the high-risk ones need a human approval.
- **Nothing is uploaded** except calls to OpenAI and traces to Langfuse, both of synthetic data.

## 8. Before Monday: IT checklist

- [ ] The five destinations reachable from the venue, home networks and the VPN; TLS root certificate trusted, if inspected
- [ ] Team OpenAI keys issued
- [ ] Langfuse projects, keys and host URL issued
- [ ] Optional: prompt-cache check on a team key ([`cache-hit-check.md`](cache-hit-check.md)), result sent to the facilitator
- [ ] Participants can reach the repository on GitHub
- [ ] LibreOffice: install it, or leave it (either works)
- [ ] One laptop runs section 6 end to end
