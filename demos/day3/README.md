# Day 3 demos

The facilitator runs these between the Day 3 deck slides. All are offline, free and deterministic.

| Command | Deck slides | What it shows |
|---|---|---|
| `python tasks.py demo-loop` (or `ARGS="--loop"`) | 4 to 6, 8 | An agent is a loop around a model call; step budgets and loop detection |
| `python tasks.py demo-idempotency` | 22 to 23 | A timeout on a refund, and why the server must check the idempotency key |
| `python tasks.py demo-checkpoint` | 20, 23 | A crash in the middle of a workflow, and a resume that never repeats a completed write |

The demos use a scripted model and toy data. The lab builds the same ideas on the mock orders system.
