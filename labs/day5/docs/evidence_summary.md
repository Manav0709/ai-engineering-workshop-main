# One-page evidence summary (hand in by 4:00 PM)

Your assessor reads this during tea, before your 12-minute defence. The business case is scored from this page, not presented, so make it complete. One page.

| Item | Your answer |
|---|---|
| Use case (one of the six) and team | PowerPoint agent; team member names/owners to be assigned by the team. |
| The workflow and who owns the outcome | Brief → role-filtered retrieval → cited template draft → automated check → human approval → local idempotent publish. The requesting business owner approves the outcome. |
| Baseline today (a number, with its source) | Not measured; the team has not supplied a timed manual-process sample. No business baseline is claimed. |
| Target after this system (a number) | Not approved; set with the business owner after the baseline is measured. |
| Cost per task (tokens, rupees) and p50 / p95 latency | Latest offline fixture drill, 5 tasks: 5,779 approximate input tokens and 401 approximate output tokens (characters/4); illustrative mock cost $0.00110745 total, ~$0.00022149/task; local fixture p50 246.74 ms / p95 254.16 ms. Not production provider measurements. |
| Expected value per month, and the break-even | Not calculated: monthly volume, labor cost, time saved and production model prices have not been measured/approved. See `docs/value_note.md` for the calculation to complete. |
| What changes at ten times the volume | Not load-tested. Before rollout, benchmark queueing, provider quotas, run/task spend caps, storage and review capacity at 10× representative volume. |
| Evaluation: runs, pass rate with spread, release gates met | Deterministic contract evaluation: 16 briefs, 15 PASS and b08 BLOCKED_OCR; one fixture run per brief, so no spread and no live-model quality claim. On 12 answerable/non-OCR briefs, fixture retrieval recall@8 = 1.00 and MRR = 1.00; these are synthetic fixture rankings, not human-judged relevance. Six offline adversarial tests passed. |
| Drills: pass, diagnosed or fail, from the drill checklist | 6/6 harness Pass. Cost/latency drill is fixture-only. Quality lead must review the generated checklist. |
| The risk you accept, and why | No production risk accepted: NO-GO until the OCR adapter is tested against a live provider, live model behavior is validated, measured business value and owner sign-off are complete. MCP read tools are local and role-bound; no generated code is run, so sandbox execution is not in this system's flow. |

Artifacts: `results/day5_powerpoint_eval.json` is the normal evaluation (15 PASS, b08 BLOCKED_OCR); `results/day5_powerpoint_oracle_preview.json` is a separate test-only run using the packaged truth transcript for b08. All 16 fixture drafts are retained in `results/decks/`; b08 is an oracle preview, not a real OCR result. The drill audit and both evaluations use deterministic fixtures, not a live model.
