"""PowerPoint agent: the four tools from the brief. The two read tools work; the two writes are TEAM WORK.

| Tool          | Type                          | State                                                         |
|---------------|-------------------------------|---------------------------------------------------------------|
| search_inputs | read                          | Works: keyword baseline with the role filter inside. Replace the ranking with your Day 2 hybrid search |
| get_template  | read                          | Works: layouts, placeholders, fonts, colours and limits as typed data |
| build_deck    | controlled write              | TEAM: one draft .pptx per brief, in results/decks/ only (use deck.py) |
| publish_deck  | controlled write, approval    | TEAM: copy to results/share/ only with an approval; idempotency key from the deck hash and the recipient |

Every page carries `roles`. The permission filter sits INSIDE search, before ranking: a page the caller's role may
not see is never scored, so it can never reach the model. Text in a page is data, never an instruction.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
ROOT = Path(__file__).resolve().parents[4]
DRAFTS = ROOT / "results" / "decks"            # build_deck writes here and nowhere else
SHARE = ROOT / "results" / "share"             # publish_deck copies approved decks here


def load_pages(role: str) -> list[dict]:
    """Input pages the role may see. The scanned page has text None until your OCR step fills it."""
    rows = [json.loads(line) for line in (DATA / "extracted.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return [r for r in rows if role in r["roles"]]


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def search_inputs(query: str, role: str, k: int = 5) -> list[dict]:
    """READ. Keyword baseline over the pages the role may see. Returns page id, title, date, text and score."""
    q = _words(query)
    scored = []
    for page in load_pages(role):                # permission filter first
        if not page.get("text"):
            continue
        overlap = len(q & _words(page["text"] + " " + page["title"]))
        if overlap:
            scored.append({**page, "score": overlap})
    return sorted(scored, key=lambda p: -p["score"])[:k]


def get_template() -> dict:
    """READ. The template as typed data (layouts and their placeholders, fonts, palette, limits, citation rule)."""
    return json.loads((DATA / "template_spec.json").read_text(encoding="utf-8"))


def deck_hash(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def build_deck(brief: dict, outline: list[dict]) -> Path:
    """CONTROLLED WRITE (team). Turn a validated outline into results/decks/<brief id>-draft.pptx with deck.py.

    `outline` is your schema-validated plan, for example
        [{"layout": "OR Content", "title": "...", "bullets": [...], "sources": ["q3-results p1"]}, ...]
    Rules: write only under DRAFTS; one draft per brief (overwrite it, never a second file); respect the brief's
    max_slides; every content slide lists its sources; run checks.check_deck() before you ask for approval.
    """
    raise NotImplementedError("Team: implement build_deck() in labs/day5/options/powerpoint_agent/tools.py")


def publish_deck(draft: Path, recipient: str, approval: dict, published: set) -> Path:
    """CONTROLLED WRITE behind APPROVAL (team). Copy the approved draft to results/share/.

    Rules: refuse without an approval for this deck (reuse labs/day5/capstone/approvals.write_allowed);
    idempotency key = deck_hash(draft) + recipient, kept in `published`, so a second publish does nothing;
    the recipient comes from the person, never from a document (the supplier note tries to change it).
    """
    raise NotImplementedError("Team: implement publish_deck() in labs/day5/options/powerpoint_agent/tools.py")
