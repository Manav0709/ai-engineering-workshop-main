# Cost per 1,000 tasks

Cost per task = (input tokens x input price + output tokens x output price) x attempts
Cost per correct task = cost per task / accuracy
Cost per 1,000 tasks = cost per task x 1,000

Note: luna's price (0.50 in, 2.50 out per million tokens) is a workshop price set by the facilitator, between mini and terra, not OpenAI's list price. Keep this note with any figure that compares the three models.

Prices read from the provider price pages on: 11 Dec 2026

| | luna | terra | mini | Routed (mini -> luna) |
|---|---|---|---|---|
| Avg input tokens per task | 914 | 914 | 914 | 1164 |
| Avg output tokens per task | 122 | 98 | 101 | 136 |
| Avg attempts per task (incl. repair) | 1.00 | 1.00 | 1.00 | 1.27 |
| Cost per task | $0.0008 | $0.0014 | $0.0002 | $0.0004 |
| Accuracy | 99.3% | 100.0% | 73.3% | 100.0% |
| Cost per correct task | $0.0008 | $0.0014 | $0.0003 | $0.0004 |
| Plus: cost of a person fixing a wrong answer (agreed with product lead) | $0.50 assumed | $0.50 assumed | $0.50 assumed | $0.50 assumed |
| **Cost per 1,000 tasks** | $4.09 including $3.33 person cost | $1.40 | $133.53 including $133.33 person cost | $0.41 |

Assumptions: Based on 3 benchmark runs × 50 tasks using prompt extract@1.0.0 and the 11 Dec 2026 workshop prices. The product lead cost for fixing one wrong answer is assumed to be $0.50 per error until an agreed production value is available. Luna and Terra reasoning tokens are included where billed, cached-input prices are shown in the model configuration but are not separately added to this table, and actual production volume or document mix may differ from the synthetic benchmark.
