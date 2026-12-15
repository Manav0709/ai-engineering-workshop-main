# For IT: do the workshop keys get prompt-cache hits on gpt-4o-mini?

**Who:** Gemini Solutions IT, with one of the team API keys (or the OpenAI project the team keys belong to).
**Time:** about 15 minutes. **Cost:** about US$0.02 of API usage (about US$0.05 if terra is included).
**Send back:** the file `results\cache_probe.md`, plus the three answers at the end.

## Why we ask

Prompt caching makes a repeated prompt cheaper: when the start of a request matches a recent one (1,024 tokens or more), OpenAI bills those input tokens at the lower cached price. Day 1 of the workshop measures this.

On the facilitator's key, on 12 December 2026, **gpt-4o-mini returned 0 cached tokens on every call** until the requests carried a `prompt_cache_key`, while gpt-6-luna and gpt-6.1-terra cached about 99% of the same prompt from the second call on either way. Since then every lab request carries a fixed cache key (`aiw/providers.py`). This check is **optional**: run it if you want to confirm that the team keys cache too, with and without the key.

## The routine

The repository's `python tasks.py cache-probe` repeats our test exactly. It sends the Day 1 lab's own prompt, which is about 2,100 to 2,500 input tokens with instructions, a schema and six worked examples. Every request in a set is identical. For each model it runs three sets of three calls, a second apart:

| Set | What changes | Why |
|---|---|---|
| 1 | Cache key, `store` off | Exactly what the labs send |
| 2 | No cache key, `store` off | What the labs sent before the fix |
| 3 | No cache key, `store` on | In case caching depends on stored responses in this project |

Call 1 of a set may show 0 cached tokens, because nothing is cached yet. Calls 2 and 3 should show cached tokens if caching works for that model on that key.

### Steps (PowerShell, from the repository folder)

1. Set up the repository if it is not set up yet: `py -3.12 tasks.py setup`. Python 3.11 to 3.13 works; 3.14 or later does not.
2. Put the key to test in `.env`, on the line `OPENAI_API_KEY=`. Leave `OPENAI_BASE_URL` empty unless your network sends API traffic through a gateway, and tell us if it does.
3. Run the probe for the comparison that matters:
   ```powershell
   python tasks.py cache-probe
   ```
   This tests gpt-4o-mini and gpt-6-luna. To include gpt-6.1-terra as well:
   ```powershell
   python tasks.py cache-probe ARGS="--models mini,luna,terra"
   ```
4. Read the **Verdict** lines at the end, for example:
   - `gpt-4o-mini: CACHE HITS on 2 of 6 repeat calls (cache key, store off (as the labs))`: caching works for the labs, and only with the cache key (the facilitator's result), or
   - `gpt-4o-mini: CACHE HITS on 6 of 6 repeat calls (...)`: caching works with or without the key, or
   - `gpt-4o-mini: NO CACHE HITS on 6 repeat calls, in any variant`
5. If any line says `error`, run it once more after a minute. A one-off timeout is not a result.
6. Remove the key from `.env` if this laptop is not the one it belongs to.

### What to send back

- The file `results\cache_probe.md`. It contains token counts only: no key and no prompt text.
- Which OpenAI organisation and project the key belongs to (names only, never the key).
- Whether API traffic goes through a proxy or gateway, and if so which.

## What we will do with the answer

| Your result for gpt-4o-mini | What we do |
|---|---|
| Cache hits with the cache key | Nothing: this is what the labs rely on |
| Cache hits only without the key, or with `store` on | Tell us before Monday: it changes what the lab should send |
| No cache hits in any set | Tell us: the Day 1 caching step runs on luna anyway, and we will tell participants mini does not cache on this account |
