# PowerPoint Capstone Architecture

## Purpose and ownership

Turn one of the 16 synthetic Orchard Row briefs plus permitted source pages into a concise, cited PowerPoint draft on the Orchard Row template. **A human owns the release decision**: generation creates a draft; a separate human approval is required before the local publish tool can make a share copy.

## End-to-end request and trust boundaries

```mermaid
flowchart TD
	subgraph HUMAN[Trusted human / application boundary]
		H1[Brief ID + business request]
		H2[Authenticated caller role]
		H3[Human reviewer supplies approval + recipient]
	end

	subgraph APP[Capstone request: create_deck_request]
		B0[Validate brief, role, provider list]
		LIM[Create per-request budgets<br/>8 agent steps / $0.05 / 4 model+OCR calls]
		PAGES[Load source pages visible to authenticated role]
		GAP{Required page is scanned<br/>and has no text?}
		OCRM[OCR adapter, if explicitly supplied<br/>configured timeout + transient retry]
		OCRC[Charge OCR call, cost, step<br/>fail closed if missing/unmetered/over budget]
		RET[Day 2 hybrid retrieval<br/>keyword + local dense embeddings + RRF<br/>permissions filtered before ranking]
		VER[Version/source controls<br/>prefer final over superseded draft]
		CTX[Build prompt from brief + allowed evidence<br/>documents are untrusted data, not instructions]
		GW[Model Gateway<br/>breaker + transient retries + timeout argument<br/>fallback provider list + task/call/step guards]
		SCHEMA[Pydantic outline schema<br/>one repair maximum; then fail closed]
		CITES[Check citations refer to pages retrieved<br/>reject model-supplied recipient or extra fields]
		BUILD[Controlled draft write<br/>template layouts + notes citations<br/>one results/decks/brief-id-draft.pptx]
		CHECK[Deck checker<br/>template, slide/word/bullet limits, roles,<br/>grounded numbers, key points, must-not, gap]
	end

	subgraph PUBLISH[Separate controlled publish boundary]
		APPROVE{Human approval valid?}
		HASH[Bind approval to exact deck SHA-256<br/>and human-supplied recipient]
		IDEM[Idempotency key = deck hash + recipient<br/>atomic local copy; duplicate returns existing file]
		SHARE[results/share/deck-hash-recipient-hash.pptx]
	end

	subgraph MCP[MCP server: local stdio, read-only]
		MROLE[Role fixed by trusted process config<br/>POWERPOINT_CALLER_ROLE]
		MT[Tools exposed: get_template + search_inputs]
		MNO[No build/publish/write tool exposed]
	end

	subgraph OBS[Evidence and evaluation]
		TRACE[Metadata-only evidence<br/>brief/task, provider, token/cost/latency/outcome<br/>never source text or keys]
		EVAL[16-brief fixture contract evaluation<br/>checker + recall@8 / MRR on labelled pages]
		ADV[Adversarial tests<br/>injection, role escalation, stale version,<br/>fabrication, OCR bypass, model recipient]
		DRILLS[Six operational drills<br/>provider, crash, poison, duplicate,<br/>permission, cost/latency]
	end

	H1 --> B0
	H2 --> B0
	B0 --> LIM --> PAGES --> GAP
	GAP -- No --> RET
	GAP -- Yes --> OCRM --> OCRC --> RET
	GAP -- Yes, no OCR adapter --> STOP[Stop with OCR_REQUIRED<br/>no model call and no draft]
	RET --> VER --> CTX --> GW --> SCHEMA --> CITES --> BUILD --> CHECK
	CHECK -- Fail --> HUMANQ[Fail closed / human review<br/>no publish]
	CHECK -- Pass --> DRAFT[Checked draft returned for review]
	H3 --> APPROVE
	DRAFT --> APPROVE
	APPROVE -- No / invalid --> HUMANQ
	APPROVE -- Yes --> HASH --> IDEM --> SHARE
	GW -. usage metadata .-> TRACE
	OCRC -. usage metadata .-> TRACE
	CHECK -. result .-> EVAL
	GW -. adversarial validation .-> ADV
	BUILD -. drill harness .-> DRILLS
	MROLE --> MT --> RET
	MT --> MNO
```

## Guardrails and exact prototype limits

| Guard | Current behavior | Why it is present / current caveat |
|---|---|---|
| **Identity and retrieval permission** | Caller role is passed into request flow; `search_inputs` filters eligible pages before hybrid ranking. MCP role is fixed at server startup. | Prevent restricted finance pages reaching retrieval/model context. Trustworthy role provisioning is the caller/host responsibility. |
| **Hybrid search and version handling** | Day 2 keyword + dense local embeddings, fused with reciprocal-rank fusion; superseded draft suppressed where matching final exists. | Improve evidence recall and avoid stale figures. Current recall@8/MRR is fixture/label-based, not human-judged production relevance. |
| **Output contract** | Strict Pydantic outline schema; one repair on validation failure; citations must match pages retrieved; deck checker runs before draft is returned. | Invalid or ungrounded output cannot proceed to a draft/publish. Prompt version is `powerpoint-outline@1`; prompt edits require a version bump. |
| **Model-call/cost guard** | Settings start at **$0.05 per request** and **4 model/OCR calls**. Actual `cost_usd` required when the cap is on; stop if cap/call budget exhausted. | Stops unmetered provider results and additional calls. Provider’s actual cost is only known after a call; an over-cap call cannot be uncharged. Run-wide spend limit remains unset. |
| **Agent-step guard** | **8 steps per request**; consumes before retrieval, OCR attempts, model attempts, template lookup, build/check, and optionally publish when the same returned budget is passed. | Bounds repeated tool/model actions. The caller must pass the request's `step_budget` to `publish_approved_draft`; there is no shared durable counter across processes. |
| **Timeout/retry/breaker** | Gateway accepts timeout-aware callbacks; retries only `TimeoutError`/`TransientError` classes, up to configured attempts; per-provider breaker. OCR retries classified transient failures. | Avoid retries on validation or non-transient errors. A callback that ignores its timeout cannot be forcibly interrupted by this wrapper; live provider behavior has not been validated. |
| **OCR** | Real image-capable adapter exists; requires metered OCR output under USD cap. No adapter means `OCR_REQUIRED` and no draft. | A scan is not readable evidence until transcribed. Oracle preview uses packaged `scan_truth.json`, not OCR performance evidence. |
| **Controlled writes** | Draft write is confined to drafts and atomically replaces only after checks pass. Publish requires approval bound to deck hash + human recipient; idempotency key is hash + recipient. | Prevent unapproved, stale-deck, recipient-substitution and duplicate publish effects. Publish is a local file copy, not email delivery. |
| **Injection and privacy** | Retrieved text is explicitly untrusted. JSON schema rejects extra recipient fields. Logs/evidence from drills contain metadata and outcomes, not document bodies. | A prompt instruction is not an authorization. Production-wide redaction/tracing review is still required before live use. |
| **MCP** | Local stdio server exposes only `get_template` and role-bound `search_inputs`, annotated read-only. No publishing tool. | Standard tool discovery without exposing side effects. MCP itself is not a safety boundary; the role filter remains in the tool. |
| **Sandbox** | Not invoked: this PowerPoint workflow does not execute generated code. | If generated code is added, route it through Day 3 restricted runner and production container/microVM controls; do not treat prompt instructions as sandboxing. |

**Do not describe the fixture audit as live model cost/latency.** The current five-task audit estimates token counts as characters/4 and uses illustrative mock mini rates. Normal evaluation blocks b08; the separate oracle preview uses ground truth only to exercise the downstream flow.

## Day-to-day concepts reused

- **Day 1:** model gateway, transient retry/fallback, per-model breaker, structured validation, prompt version, task budget.
- **Day 2:** role-aware retrieval, local embeddings, hybrid fusion, recall@k/MRR, OCR interface.
- **Day 3:** MCP tool exposure, checkpoint/resume demonstrated in crash drill, human approval and idempotent writes; sandbox only if code execution is introduced.
- **Day 4:** adversarial input handling, release checks, permissions and privacy-conscious evidence.
- **Day 5:** integrated capstone workflow, six fault drills, evidence pack, business baseline/target and 12-minute defence.

## Current release boundary

All 16 **fixture** decks are available in `results/decks/` and pass the supplied checker. b08 in that set is an oracle-transcript preview; the normal evaluation correctly blocks b08 without OCR. All six drills and repository tests pass offline. This is **not a production release approval**: no live model/OCR run or human-judged retrieval study has been completed, and business baseline/target values still need the process owner.
