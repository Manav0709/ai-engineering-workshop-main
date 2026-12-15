# Model benchmark report

Note: luna's price is a workshop price set by the facilitator (0.50 in, 2.50 out per million tokens), between mini and terra; it is not OpenAI's list price. Keep this note with any comparison of the three models.

Team: team_pentagons  Date: 2026-12-14  Prompt version: extract@1.0.0  Config: config/models.yaml  Prices read on: 11 Dec 2026

## Scoring rules we agreed (write these BEFORE scoring)
- A task is correct when: for a normal task, a valid record is returned, NOT flagged needs_review, and all 8 fields (supplier_name, invoice_number, invoice_date, po_number, currency, subtotal, tax, total) match the label after normalisation. For a must_review task (contradictory or ambiguous), the pipeline abstains: no record, or a record flagged needs_review. Exact match only, no partial credit.
- Normalisation (case, whitespace, number and date formats): text fields are case-insensitive with whitespace collapsed; currency is trimmed and upper-cased (ISO 4217, e.g. USD); amounts are compared as numbers rounded to 2 decimals (so "1,061.81" parsed as 1061.81 matches); dates must be ISO 8601 (YYYY-MM-DD), compared as strings; null matches only null.
- Hallucination means: a field filled with a value where the label is null (the document does not contain it). Rate = filled-but-should-be-null fields / null-expected fields, counted only when a record was returned.
- Abstention counts as: correct on must_review tasks; incorrect on normal tasks (a needs_review flag or no record on a clean invoice is a miss, sent to a person at a cost), but never counted as a hallucination.

## Results (paste results/benchmark_table.md)

| Model | Accuracy mean (min-max) | Std / Hard | Halluc. rate | Schema 1st pass | p50 / p95 latency | Cost per task | Cost per correct |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

## What failed, by type (look at the hard tasks)
|Failure type|Models affected|Example task ids|Likely cause|
|---|---|---|---|
| | | | |

## Commentary (5 lines maximum)

 