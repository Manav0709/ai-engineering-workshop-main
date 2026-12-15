"""Provider adapters: the only code that talks to a model.

Two kinds are real, one is for practice:

  openai_responses  -> the OpenAI Responses API through the official `openai` SDK
  mock              -> offline simulator of the Day 1 invoice task (aiw/mock.py)
  (drills)          -> aiw/fake.py wraps or scripts providers for failure drills

Why the SDK's own retries are switched OFF (max_retries=0): the gateway owns the
retry policy (backoff with jitter, a circuit breaker, a fallback). Two layers of
retries would multiply waiting time and hide failures from the breaker.

Only timeouts, rate limits (429), 5xx and dropped connections become
TransientError. Everything else (wrong key, model not enabled, bad parameter,
budget exhausted) is a PermanentError: retrying cannot help.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Optional

from .logging_utils import redact
from .resilience import PermanentError, TransientError


@dataclass
class ProviderSpec:
    name: str                          # short label used everywhere: "luna", "mini", "terra"
    kind: str                          # openai_responses | mock
    model: str                         # the model id sent to the API
    role: str = "strong"               # strong | small (documentation; routing uses settings.yaml)
    api_key_env: str = "OPENAI_API_KEY"
    base_url: str = ""                 # empty = the SDK default (or OPENAI_BASE_URL)
    price_in: float = 0.0              # USD per million input tokens
    price_out: float = 0.0             # USD per million output tokens (reasoning tokens bill as output)
    price_cached_in: Optional[float] = None   # USD per million CACHED input tokens; None = same as price_in
    price_checked_on: str = ""
    price_note: str = ""               # shown under every table that compares models (e.g. a workshop price)
    max_output_tokens: int = 1024      # for reasoning models this INCLUDES the hidden thinking tokens
    temperature: Optional[float] = None  # None = do not send (some models fix it themselves)
    reasoning: bool = False            # True = this is a reasoning model; send reasoning effort
    reasoning_effort: Optional[str] = None   # none | minimal | low | medium | high  (filled from settings.yaml)
    timeout_s: float = 30.0
    mock: dict = field(default_factory=dict)


@dataclass
class Completion:
    text: str
    in_tokens: int
    out_tokens: int
    latency_s: float
    provider: str = ""
    model: str = ""
    cost_usd: float = 0.0
    reasoning_tokens: int = 0
    incomplete: bool = False           # the model stopped at max_output_tokens
    cached_tokens: int = 0             # input tokens served from the provider's prompt cache (part of in_tokens)


class Provider:
    def __init__(self, spec: ProviderSpec):
        self.spec = spec
        self.name = spec.name

    def _cost(self, i: int, o: int, cached: int = 0) -> float:
        """Input tokens served from the cache bill at price_cached_in (when it is set); the rest at price_in."""
        s = self.spec
        cached = max(0, min(cached, i))
        cached_price = s.price_in if s.price_cached_in is None else s.price_cached_in
        return ((i - cached) * s.price_in + cached * cached_price + o * s.price_out) / 1e6

    def complete(self, messages: list[dict], timeout: float | None = None) -> Completion:
        raise NotImplementedError


# A fixed cache key keeps repeat requests with the same prompt prefix on the same cache. Without it,
# gpt-4o-mini showed 0 cached tokens on the facilitator's key (12 Dec 2026) while luna and terra cached.
PROMPT_CACHE_KEY = "aiw-labs"


class OpenAIResponsesProvider(Provider):
    """One call = one request to client.responses.create(...).

    `client` can be injected (the tests do this with a fake HTTP transport)."""

    def __init__(self, spec: ProviderSpec, client=None):
        super().__init__(spec)
        self._client = client

    def _get_client(self, timeout: float):
        if self._client is not None:
            return self._client
        import openai                                              # imported late: keeps `python tasks.py test` light
        key = os.environ.get(self.spec.api_key_env, "")
        if not key:
            raise PermanentError(f"{self.spec.api_key_env} is not set (add it to your .env file)")
        kwargs = {"api_key": key, "max_retries": 0, "timeout": timeout}
        base = self.spec.base_url or os.environ.get("OPENAI_BASE_URL", "")
        if base:
            kwargs["base_url"] = base
        self._client = openai.OpenAI(**kwargs)
        return self._client

    def _request_args(self, messages: list[dict]) -> dict:
        s = self.spec
        args: dict = {"model": s.model, "input": messages, "max_output_tokens": s.max_output_tokens,
                      "store": False,                                # do not keep lab prompts on the server
                      "prompt_cache_key": PROMPT_CACHE_KEY}          # route identical prompts to the same cache
        if s.temperature is not None:
            args["temperature"] = s.temperature
        if s.reasoning:
            if s.reasoning_effort:
                args["reasoning"] = {"effort": s.reasoning_effort}
        return args

    def complete(self, messages, timeout=None):
        import openai
        s = self.spec
        t = timeout or s.timeout_s
        client = self._get_client(t)
        t0 = time.monotonic()
        try:
            resp = client.responses.create(timeout=t, **self._request_args(messages))
        except (openai.APITimeoutError, openai.APIConnectionError) as e:
            raise TransientError(type(e).__name__) from e
        except openai.APIStatusError as e:
            code = getattr(e, "code", None) or ""
            msg = redact(str(getattr(e, "message", "") or e))[:240]
            if e.status_code == 429 and code == "insufficient_quota":
                raise PermanentError("the project's budget or quota is used up (ask the facilitator for the "
                                     "fallback key): " + msg) from e
            if e.status_code in (408, 409, 425, 429) or e.status_code >= 500:
                raise TransientError(f"HTTP {e.status_code}") from e
            raise PermanentError(f"HTTP {e.status_code}: {msg}") from e
        latency = time.monotonic() - t0
        u = resp.usage
        i = int(getattr(u, "input_tokens", 0) or 0)
        o = int(getattr(u, "output_tokens", 0) or 0)
        details = getattr(u, "output_tokens_details", None)
        r = int(getattr(details, "reasoning_tokens", 0) or 0)
        c = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
        incomplete = getattr(resp, "status", "completed") == "incomplete"
        return Completion(resp.output_text or "", i, o, latency, self.name, s.model,
                          self._cost(i, o, c), reasoning_tokens=r, incomplete=incomplete, cached_tokens=c)


def make_provider(spec: ProviderSpec) -> Provider:
    from .fake import ForcedFailure
    if spec.kind == "openai_responses":
        p: Provider = OpenAIResponsesProvider(spec)
    elif spec.kind == "mock":
        from .mock import MockProvider
        p = MockProvider(spec)
    else:
        raise ValueError(f"unknown provider kind: {spec.kind!r} (use openai_responses or mock)")
    forced = {n.strip() for n in os.environ.get("FORCE_FAIL", "").split(",") if n.strip()}
    return ForcedFailure(p) if spec.name in forced else p
