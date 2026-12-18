# Architecture (one page, with a diagram)

| Item | Your answer |
|---|---|
| Use case and the process it changes | Convert a synthetic Orchard Row brief and source pack into a cited PowerPoint draft; a human reviewer owns release. |
| Models: primary, fallback, and why this split | Production model IDs are not selected. The request accepts provider callables; drill/evaluation providers are deterministic fixtures. Select and price-check real primary/fallback models before live use. |
| Retrieval: hybrid or not, and why | Day 2 hybrid keyword+dense reciprocal-rank fusion using the shipped local embedding model; role filtering is applied before ranking. Fixture evaluation now reports recall@k/MRR on answerable briefs; it is not a human-judged production golden set. |
| Tools: the read tools, the one controlled write, the MCP tool | Read: `search_inputs`, `get_template`; controlled writes: `build_deck`, `publish_deck`. `mcp_server.py` exposes only process-role-bound read tools; it does not expose publish. |
| Where approvals sit | After draft validation/check and human review; approval is bound to the exact deck hash and human-supplied recipient. Publishing is idempotent. |
| Where the sandbox and step budget sit | The per-request budget is 8 actions and is shared with OCR/model/build/check/publish. This agent does not execute generated code, so no sandbox is invoked; any future code-execution feature must use the Day 3 restricted runner plus production container/microVM controls. |
| Diagram file (path) | Mermaid diagram below in `labs/day5/docs/architecture.md`. |

```mermaid
flowchart LR
	H[Human brief and authenticated role] --> R[Role-filtered hybrid retrieval]
	R --> V[Version/source selection]
	V --> M[Provider returns schema-checked outline]
	M --> D[Template draft and automatic checks]
	D --> A[Human approval bound to hash and recipient]
	A --> P[Idempotent local publish]
	D --> L[Metadata-only evidence]
	P --> L
	O[Optional metered OCR adapter] -. required for b08 .-> R
```

**Current boundary:** offline contract tests and drills pass. An image-capable OCR adapter exists but has not been run against a live provider; requests block if no OCR callback is supplied. MCP is local stdio and read-only. There is no production model selection or human-judged retrieval golden set, and no agent code is executed. This architecture is not a production release approval.
