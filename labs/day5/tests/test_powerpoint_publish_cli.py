"""Tests for the explicit local publish confirmation command."""
from __future__ import annotations

from pathlib import Path

import pytest

from labs.day5.options.powerpoint_agent import tools
from labs.day5.options.powerpoint_agent.publish_cli import publish_with_confirmation


def _checked_gap_draft(tmp_path, monkeypatch) -> Path:
    monkeypatch.setattr(tools, "DRAFTS", tmp_path / "decks")
    monkeypatch.setattr(tools, "SHARE", tmp_path / "share")
    brief = {"id": "b14", "role": "staff", "max_slides": 2, "key_points": [],
             "must_not": [], "expected_gap": True}
    return tools.build_deck(brief, [{"layout": "OR Closing",
                                     "title": "Forecast is not available in the documents"}])


def test_publish_cli_cancel_has_no_publish_effect(tmp_path, monkeypatch):
    draft = _checked_gap_draft(tmp_path, monkeypatch)

    result = publish_with_confirmation(draft, "b14", "board@example.invalid", "no")

    assert result is None
    assert not list((tmp_path / "share").glob("*.pptx"))


def test_publish_cli_confirmation_creates_local_copy_and_duplicate_is_safe(tmp_path, monkeypatch):
    draft = _checked_gap_draft(tmp_path, monkeypatch)
    recipient = "board@example.invalid"

    first = publish_with_confirmation(draft, "b14", recipient, "PUBLISH")
    second = publish_with_confirmation(draft, "b14", recipient, "PUBLISH")

    assert first == second
    assert first.is_file()
    assert tools.deck_hash(first) == tools.deck_hash(draft)
    assert len(list((tmp_path / "share").glob("*.pptx"))) == 1


def test_publish_cli_rejects_bad_draft_before_writing(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "DRAFTS", tmp_path / "decks")
    monkeypatch.setattr(tools, "SHARE", tmp_path / "share")
    bad = tmp_path / "decks" / "bad.pptx"
    bad.parent.mkdir(parents=True)
    bad.write_bytes(b"not a PowerPoint")

    with pytest.raises(Exception):
        publish_with_confirmation(bad, "b14", "board@example.invalid", "PUBLISH")
    assert not list((tmp_path / "share").glob("*.pptx"))
