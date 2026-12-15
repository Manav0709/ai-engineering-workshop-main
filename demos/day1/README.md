# Day 1 demos

The facilitator runs these on Day 1, between the deck slides: the token count and the model comparison before morning tea, the rest from 12:15 to 1:30 PM. They use the
same toolkit, prompt and data as your lab, so what you see here is what you build in the afternoon.
You may re-run any of them later. Everything except `python tasks.py demo-contracts` and the two `try-one` commands is offline and free.

| Command | Deck slides | What it shows |
|---|---|---|
| `python tasks.py demo-tokens` | 5 | Tokens, not words, are what you pay for. Hindi and part numbers cost more than they look |
| `python tasks.py try-one MODEL=mini TASK=T018`, then `MODEL=luna` | 6 | A fast model and a reasoning model on the same credit note: tokens, thinking tokens, cost and time |
| `python tasks.py demo-cost` | 10 to 12 | Cost per correct task, the cost of a person fixing errors, and four levers that cut the bill |
| `python tasks.py try-one` | 14 | One invoice through the real pipeline: prompt version, validation, cost line |
| `python tasks.py demo-breaker`, then `python tasks.py demo-breaker-final` | 16 | A provider outage with no breaker, then with one (the real one is `aiw/resilience.py`) |
| `python tasks.py drill-mock` | 16, 32 | The gateway's breaker and fallback during a forced outage |
| `python tasks.py demo-contracts-mock` / `python tasks.py demo-contracts` | 21 to 22 | The contract rejects bad data; ambiguous and contradictory invoices go to a person, never a guess |
| `python tasks.py rehearse` | 26 | The benchmark table's shape, from simulated models |

Add `STEP=1` to pause between beats, for example `python tasks.py demo-tokens STEP=1`.

Numbers from simulated models (any `-mock` command, and `python tasks.py rehearse`) show the method only. Never quote them as results.
The contracts demo uses documents from `dev_tasks.jsonl`, never the reported test set.
