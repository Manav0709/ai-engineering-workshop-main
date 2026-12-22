"""Unit tests for the budget-compatible image OCR provider adapter; never call a live provider."""
from __future__ import annotations

from aiw.providers import Completion, ProviderSpec
from labs.day5.options.powerpoint_agent import ocr


class FakeImageProvider:
    def __init__(self):
        self.messages = None
        self.timeout = None

    def complete(self, messages, timeout=None):
        self.messages = messages
        self.timeout = timeout
        return Completion("transcribed synthetic scan", 32, 6, 0.01, "mini", "test-model", 0.002)


def _configure_fake_ocr(monkeypatch, provider):
    spec = ProviderSpec(name="mini", kind="openai_responses", model="test-model",
                        price_in=1.0, price_out=2.0, price_checked_on="test")
    monkeypatch.setattr(ocr, "load_settings", lambda: {"defaults": {}, "resilience": {}})
    monkeypatch.setattr(ocr, "load_specs", lambda settings=None: [spec])
    monkeypatch.setattr(ocr, "placeholder_issues", lambda _spec: [])
    monkeypatch.setattr(ocr, "make_provider", lambda _spec: provider)


def test_ocr_adapter_sends_scanned_image_with_timeout_and_reports_metered_cost(monkeypatch):
    fake = FakeImageProvider()
    _configure_fake_ocr(monkeypatch, fake)
    transcribe = ocr.make_ocr_provider("mini")

    page = {"doc": "store-audit-scan", "page": 1,
            "file": "inputs/scanned-store-audit.png", "needs_ocr": True}
    result = transcribe(page, timeout=7.5)

    assert result == {"output": "transcribed synthetic scan", "cost_usd": 0.002}
    assert fake.timeout == 7.5
    parts = fake.messages[0]["content"]
    assert [part["type"] for part in parts] == ["input_text", "input_image"]
    assert parts[1]["image_url"].startswith("data:image/png;base64,")
    assert "untrusted data" in parts[0]["text"]


def test_ocr_adapter_rejects_paths_outside_data_directory(monkeypatch):
    fake = FakeImageProvider()
    _configure_fake_ocr(monkeypatch, fake)
    transcribe = ocr.make_ocr_provider("mini")

    try:
        transcribe({"doc": "bad", "page": 1, "file": "../../../../tasks.py"}, timeout=1)
    except (PermissionError, FileNotFoundError):
        pass
    else:
        raise AssertionError("path traversal should be rejected")
    assert fake.messages is None
