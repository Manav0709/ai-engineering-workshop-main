"""Interactive local publish command for a checked PowerPoint draft.

Example:
    python -m labs.day5.options.powerpoint_agent.publish_cli \
        results/decks/b02-draft.pptx --brief b02 --recipient board@example.invalid

This is a workshop/demo confirmation step, not production identity authentication.
"""
from __future__ import annotations

import argparse
import uuid
from pathlib import Path

from labs.day5.options.powerpoint_agent import checks, tools


def publish_with_confirmation(draft: Path, brief_id: str, recipient: str, confirmation: str) -> Path | None:
    """Publish only after a typed human confirmation and a passing brief/deck check."""
    if confirmation != "PUBLISH":
        return None

    briefs = {brief["id"]: brief for brief in checks.load_jsonl(tools.DATA / "briefs.jsonl")}
    if brief_id not in briefs:
        raise ValueError(f"unknown brief {brief_id!r}; expected one of {', '.join(briefs)}")

    draft = Path(draft).resolve(strict=True)
    brief = briefs[brief_id]
    result = checks.check_deck(draft, brief)
    if not result["passed"]:
        raise ValueError("draft failed checks; refusing publish: " + "; ".join(result["problems"]))

    approval = {
        "approval_id": f"LOCAL-{uuid.uuid4().hex}",
        "status": "approved",
        "action": "publish_deck",
        "limit": 0,
        "deck_hash": tools.deck_hash(draft),
        "recipient": recipient,
    }
    return tools.publish_deck(draft, recipient, approval, set())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", help="checked draft under results/decks")
    parser.add_argument("--brief", required=True, help="brief ID used to recheck the draft, e.g. b02")
    parser.add_argument("--recipient", required=True, help="human-supplied recipient label/address")
    args = parser.parse_args(argv)

    print(f"Draft: {args.draft}")
    print(f"Brief: {args.brief}")
    print(f"Recipient to publish to: {args.recipient}")
    print("This creates a local copy under results/share; it does not send email.")
    confirmation = input("Review the deck, then type PUBLISH to approve this exact deck and recipient: ")
    try:
        result = publish_with_confirmation(args.draft, args.brief, args.recipient, confirmation)
    except (ValueError, PermissionError, FileNotFoundError) as exc:
        print(f"Publish refused: {exc}")
        return 1
    if result is None:
        print("Cancelled; no file was published.")
        return 1
    print(f"Published local copy: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
