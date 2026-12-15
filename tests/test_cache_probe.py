"""Offline check of the cache probe with a fake OpenAI client (no key, no network)."""
from types import SimpleNamespace

from aiw.config import load_settings, load_specs, spec_by_name
from aiw.providers import OpenAIResponsesProvider
from scripts import cache_probe


class FakeResponses:
    def __init__(self, caches: bool):
        self.caches, self.seen, self.calls = caches, set(), []

    def create(self, timeout=None, **args):
        self.calls.append(args)
        key = (args["model"], str(args["input"]))
        cached = 2000 if (self.caches and key in self.seen) else 0
        self.seen.add(key)
        usage = SimpleNamespace(input_tokens=2150, input_tokens_details=SimpleNamespace(cached_tokens=cached))
        return SimpleNamespace(usage=usage)


def _provider(caches):
    spec = spec_by_name(load_specs(None, load_settings()), "mini")
    client = SimpleNamespace(responses=FakeResponses(caches))
    return OpenAIResponsesProvider(spec, client=client), client


def test_prompt_is_long_enough_to_cache():
    messages = cache_probe.build_messages()
    assert sum(len(m["content"]) for m in messages) > 4 * 1024      # comfortably over 1,024 tokens


def test_probe_reports_hits_and_sends_each_variant():
    provider, client = _provider(caches=True)
    rows = cache_probe.probe_model(provider, cache_probe.build_messages(), pause=0)
    assert len(rows) == len(cache_probe.VARIANTS) * cache_probe.CALLS
    sent = client.responses.calls
    assert {c["store"] for c in sent} == {False, True}
    assert sum(1 for c in sent if c.get("prompt_cache_key") == "aiw-labs") == cache_probe.CALLS
    assert sum(1 for c in sent if "prompt_cache_key" not in c) == 2 * cache_probe.CALLS
    assert "CACHE HITS" in cache_probe.verdict(rows, provider.spec.model)


def test_probe_reports_no_hits():
    provider, _ = _provider(caches=False)
    rows = cache_probe.probe_model(provider, cache_probe.build_messages(), pause=0)
    assert "NO CACHE HITS" in cache_probe.verdict(rows, provider.spec.model)
    assert "| gpt-4o-mini |" in cache_probe.render(rows, [provider.spec.model])


def test_lab_requests_carry_the_fixed_cache_key():
    provider, _ = _provider(caches=True)
    args = provider._request_args([{"role": "user", "content": "x"}])
    assert args["prompt_cache_key"] == "aiw-labs" and args["store"] is False
