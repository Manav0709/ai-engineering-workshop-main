# Model routing policy

**One sentence:** Send validated standard invoices to `mini` first, escalate validation failures or other uncertainty to `luna`, and fail closed to the finance operations review queue for unresolved, contradictory, high-value, or repeated-failure cases.

| Condition | Route to | Logged as |
|---|---|---|
| Standard document; validation and rule checks pass | `mini` | `small` |
| Validation fails after one repair | `luna` | `strong` |
| subtotal + tax does not equal total | `luna` | `strong` |
| Repeated runs disagree on a field | `luna` | `strong` |
| Document incomplete or contradictory | `luna`; if `luna` also flags review, route to a person | `strong_flagged_review` or `human` |
| Amount above limit: 10,000 invoice currency units | Human review, regardless of model output | `amount_above_limit` |
| Primary provider unavailable (breaker open) | Gateway fallback provider (`terra` for the failure drill) | `fallback_used` |
| Fallback also fails | Human review; fail closed | `human` |

Human review: who **Finance operations reviewer or designated backup**  how fast **Within one business day**  what context they see **task ID, escalation reasons, invoice record, validation result, and model outcomes; no API keys or unneeded document text**

Thresholds were decided on (date/time) **2026-12-15 before the final routed benchmark run** BEFORE the final run, from failure types: `mini` failed 40 of 150 task-runs, especially `layout3`, missing purchase orders, and INR/EUR/GBP currency cases, while `luna` retained 99.3% accuracy and `terra` reached 100%; the routed `mini -> luna` policy achieved 100% accuracy, 100% schema first pass, and 4.0% human review in the benchmark. The amount threshold was set to 10,000 currency units because it is a policy-sensitive review boundary.
