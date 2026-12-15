"""The OpenAI Responses adapter, against a fake HTTP server (no network, no key)."""
import json

import httpx
import openai
import pytest
from openai import OpenAI

from aiw.providers import OpenAIResponsesProvider, ProviderSpec
from aiw.resilience import PermanentError, TransientError


def body(text="OK", status="completed", reasoning=0, i=12, o=5):
    return {"id": "resp_1", "object": "response", "created_at": 1, "status": status, "model": "m",
            "output": [{"type": "message", "id": "msg_1", "status": "completed", "role": "assistant",
                        "content": [{"type": "output_text", "text": text, "annotations": []}]}],
            "parallel_tool_calls": True, "tool_choice": "auto", "tools": [],
            "usage": {"input_tokens": i, "input_tokens_details": {"cached_tokens": 0},
                      "output_tokens": o, "output_tokens_details": {"reasoning_tokens": reasoning},
                      "total_tokens": i + o}}


def provider(handler, **spec):
    client = OpenAI(api_key="test", max_retries=0, base_url="https://example.test/v1",
                    http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    base = dict(name="x", kind="openai_responses", model="gpt-test", price_in=2.0, price_out=10.0)
    base.update(spec)
    return OpenAIResponsesProvider(ProviderSpec(**base), client=client)


MSGS = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]


def test_success_parses_text_usage_cost_and_thinking():
    p = provider(lambda r: httpx.Response(200, json=body("hello", reasoning=40, i=1000, o=500)))
    c = p.complete(MSGS)
    assert c.text == "hello" and c.in_tokens == 1000 and c.out_tokens == 500 and c.reasoning_tokens == 40
    assert c.cost_usd == pytest.approx(1000 * 2 / 1e6 + 500 * 10 / 1e6) and not c.incomplete


def test_request_shape_reasoning_and_temperature():
    seen = {}

    def handler(r):
        seen.update(json.loads(r.content))
        return httpx.Response(200, json=body())
    provider(handler, reasoning=True, reasoning_effort="low", temperature=None, max_output_tokens=4000).complete(MSGS)
    assert seen["reasoning"] == {"effort": "low"} and "temperature" not in seen
    assert seen["max_output_tokens"] == 4000 and seen["store"] is False and seen["model"] == "gpt-test"
    seen.clear()
    provider(handler, reasoning=False, temperature=0.0).complete(MSGS)
    assert "reasoning" not in seen and seen["temperature"] == 0.0


def test_truncated_response_is_flagged():
    p = provider(lambda r: httpx.Response(200, json=body("", status="incomplete")))
    assert p.complete(MSGS).incomplete


@pytest.mark.parametrize("status", [429, 500, 503])
def test_rate_limit_and_server_errors_are_transient(status):
    p = provider(lambda r: httpx.Response(status, json={"error": {"message": "slow down", "code": "rate_limit_exceeded"}}))
    with pytest.raises(TransientError):
        p.complete(MSGS)


def test_timeout_and_connection_errors_are_transient():
    def timeout(r):
        raise httpx.ReadTimeout("t", request=r)

    def conn(r):
        raise httpx.ConnectError("c", request=r)
    for h in (timeout, conn):
        with pytest.raises(TransientError):
            provider(h).complete(MSGS)


@pytest.mark.parametrize("status,code", [(401, "invalid_api_key"), (404, "model_not_found"), (400, "unsupported_parameter")])
def test_client_errors_are_permanent(status, code):
    p = provider(lambda r: httpx.Response(status, json={"error": {"message": "nope", "code": code}}))
    with pytest.raises(PermanentError):
        p.complete(MSGS)


def test_exhausted_budget_is_permanent_not_retried():
    p = provider(lambda r: httpx.Response(429, json={"error": {"message": "You exceeded your current quota",
                                                              "code": "insufficient_quota"}}))
    with pytest.raises(PermanentError) as e:
        p.complete(MSGS)
    assert "budget" in str(e.value)


def test_missing_key_is_a_clear_permanent_error(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    p = OpenAIResponsesProvider(ProviderSpec(name="x", kind="openai_responses", model="m"))
    with pytest.raises(PermanentError, match="OPENAI_API_KEY"):
        p.complete(MSGS)


def test_sdk_own_retries_are_switched_off(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    p = OpenAIResponsesProvider(ProviderSpec(name="x", kind="openai_responses", model="m"))
    assert p._get_client(5).max_retries == 0
    assert openai  # imported
