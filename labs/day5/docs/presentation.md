# Defence plan (12 minutes, one assessor)

| Segment | Time | What you show | Speaker |
|---|---|---|---|
| Demo and architecture | 5 min | Show the Mermaid flow in `docs/architecture.md`; run b02 final-vs-draft conflict using the deterministic fixture and show its citations/check result. | Orchestration/retrieval owner; team assigns a person. |
| Live drill | 3 min | Recommended: permission probe or duplicate-write drill from `results/day5_drills.json`; explain the injected condition and evidence. | Quality/security owner; team assigns a person. |
| Three fixed questions | 4 min | What fails first? What does it cost per task? What would you change before real users? | Each owner answers for their component. |

Our answer to "what fails first": b08 fails closed unless the caller supplies the OCR adapter. The adapter is implemented but has only fake-provider/oracle-fixture tests; it has not been run against a live provider. Production model behavior and economics are also unverified.

Fallback if the live demo fails: show `results/day5_powerpoint_eval.json`, `results/day5_drills.json`, and the saved checked deck if present; a screen recording has not yet been captured and must be prepared before the defence.
