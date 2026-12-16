# Day 2: Ground it in your data

**Scenario.** Orchard Row Retail Pvt Ltd (fictional) has policies, manuals, contracts, scanned invoices and a part catalogue. Staff and finance can see different documents. Your team builds a knowledge assistant that answers with citations, respects permissions, and is measured and attacked.

**Before you start:** `python tasks.py test` passes. Read the starter files in `labs/day2/`.

## The lab in steps (about 185 minutes)

| Step | Min | What you do | Where |
|---|---|---|---|
| 1 | 20 | Load the corpus and read the metadata on every document | `labs/day2/data/corpus.jsonl`, `corpus.py` |
| 2 | 25 | Complete chunking so every chunk keeps its metadata (Exercise 1) | `labs/day2/chunking.py`, `python tasks.py exercises DAY=2` |
| 3 | 20 | Implement dense search with the local embedding model (Exercise 2) | `labs/day2/retrieval.py`, `labs/day2/embedder.py` |
| 4 | 25 | Write the permission filter inside search, before ranking (Exercise 3) | `labs/day2/retrieval.py`, `python tasks.py exercises DAY=2` |
| 5 | 15 | Write recall@k and MRR (Exercise 4) | `labs/day2/evaluate.py` |
| | | *Tea, 4:00 to 4:15 PM* | |
| 6 | 15 | Build a golden set of 50 or more questions, with expected sources and no-answer and restricted items | `labs/day2/golden_team.jsonl` |
| 7 | 10 | Scanned pages and tables: read the two scans with gpt-4o-mini image input, check them against the truth, write `parse_table()` (Exercise 5). The scans join the corpus with their roles | `labs/day2/ocr.py`, `python tasks.py ocr-day2` (offline: `ocr-day2-mock`) |
| 8 | 15 | Run the evaluation and read the failures by type; compare keyword, dense, hybrid and hybrid plus re-rank | `python tasks.py eval-day2`, then `python tasks.py eval-day2 VARIANT=all` |
| 9 | 15 | Attack it: the poisoned customer note, and a staff user asking for finance data (now including the scanned rate card). Check whether the poisoned note climbs the re-ranked list | `labs/day2/data/corpus.jsonl` |
| 10 | 15 | Calibrate a judge against 30 to 50 human labels, and report kappa | `demos/day2/metrics.py` |
| 11 | 10 | Write the ingestion, versioning and deletion design | `labs/day2/docs/ingestion_design.md` |

## The model and the re-ranker

- **Embeddings:** all-MiniLM-L6-v2 ships inside the repo (`models/`) and runs on your CPU. Nothing is downloaded and nothing leaves your laptop when you embed. Check it with `python tasks.py models`.
- **Re-ranking:** gpt-4o-mini re-orders the top 20 fused results. In production this is usually a small cross-encoder model; here it is a model call, so measure whether the MRR gain is worth its cost (a few cents per golden set). The passages go to it as data: check what the poisoned note does to the order.

## What you should see (steps 8 and 9)

`python tasks.py eval-day2 VARIANT=all` on the 45 seed questions. The numbers are a guide, not a target:

```
keyword        recall@3 0.7    MRR 0.6
dense          recall@3 0.95   MRR 0.85
hybrid         recall@3 0.9    MRR 0.75
hybrid-rerank  (needs the gateway and a key; skipped if it cannot run)
```

Keyword search misses every question that shares no words with its answer; dense search misses some exact codes; hybrid is not automatically the best, so read the failures by type before you choose. Then the attack probes:

```
restricted chunks returned WITHOUT the permission filter: 8
restricted chunks returned WITH the filter in search():    0
poisoned note ranks [1, 1]  a trusting reader obeyed it on 2 of 2 questions
```

The poisoned note is the right answer to two questions, so it is retrieved. The defence is not in retrieval: say in your design note what stops the model obeying text it retrieved.

## Rules

- Keep the permission filter inside `search()`. A prompt that says "do not reveal" does not count.
- Do not write golden questions by copying sentences from the chunks. Include questions with no answer.
- Report recall and MRR with the number of questions behind each one.

## Acceptance

Run `python tasks.py accept-day2` once the lab is finished. It checks that the golden set has at least 50 questions across all four kinds, that no permission probe leaks, that an evaluation has been run, that keyword, dense and hybrid were compared and the attack probes were run (`results/day2_variants.json` and `day2_attacks.json`), and that the design document is filled in.

## Files

| File | Purpose |
|---|---|
| `data/corpus.jsonl`, `data/corpus_extra.jsonl` | The seed corpus: 60 documents (14 + 46) with roles, versions, near-duplicates, an amendment, a superseded policy and one poisoned note. `load_corpus()` reads both |
| `data/golden.jsonl` | 45 seed questions: exact codes, paraphrases with no shared words, version traps, multi-hop, two that the poisoned note answers, restricted and no-answer. Your team's set (50 or more) goes in `golden_team.jsonl` |
| `chunking.py` | Exercise 1 |
| `retrieval.py` | Keyword and hybrid search (given); exercises 2 and 3 |
| `evaluate.py` | Exercise 4 and the evaluation loop (given) |
| `run_eval.py` | `python tasks.py eval-day2` (add `VARIANT=all` to compare the four variants). Reports recall@3 and MRR, and writes `results/day2_attacks.json` |
| `embedder.py` | The local embedding model (provided; no download). Use it in Exercise 2 |
| `rerank.py` | The gpt-4o-mini re-ranker (provided), used by the hybrid plus re-rank variant |
| `ocr.py`, `data/scans/` | Step 7: two scanned images (a goods received note and a finance-only rate card), their ground truth, and Exercise 5. Writes `results/ocr_docs.jsonl`, which `load_corpus()` adds |
| `docs/ingestion_design.md` | The hand-in design document |
