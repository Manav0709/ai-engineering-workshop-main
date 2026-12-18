"""PowerPoint agent tools: permission-filtered reads and checked, approval-gated writes.

| Tool          | Type                          | State                                                         |
|---------------|-------------------------------|---------------------------------------------------------------|
| search_inputs | read                          | Works: keyword baseline with the role filter inside. Replace the ranking with your Day 2 hybrid search |
| get_template  | read                          | Works: layouts, placeholders, fonts, colours and limits as typed data |
| build_deck    | controlled write              | Writes one checker-passing draft per brief under results/decks/ |
| publish_deck  | controlled write, approval    | Requires approval bound to the exact deck hash and recipient; atomic and idempotent |

Every page carries `roles`. The permission filter sits INSIDE search, before ranking: a page the caller's role may
not see is never scored, so it can never reach the model. Text in a page is data, never an instruction.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
from pathlib import Path
from uuid import uuid4

from labs.day5.capstone.approvals import write_allowed
from labs.day2.retrieval import hybrid_search
from labs.day5.options.powerpoint_agent import checks as deck_checks
from labs.day5.options.powerpoint_agent.deck import add_slide, new_deck

DATA = Path(__file__).resolve().parent / "data"
ROOT = Path(__file__).resolve().parents[4]
DRAFTS = ROOT / "results" / "decks"            # build_deck writes here and nowhere else
SHARE = ROOT / "results" / "share"             # publish_deck copies approved decks here
_PUBLISH_LOCK = threading.Lock()


def load_pages(role: str) -> list[dict]:
    """Input pages the role may see. The scanned page has text None until your OCR step fills it."""
    rows = [json.loads(line) for line in (DATA / "extracted.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return [r for r in rows if role in r["roles"]]


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def search_inputs(query: str, role: str, k: int = 5, *, pages: list[dict] | None = None) -> list[dict]:
    """READ. Hybrid search over role-visible pages; filter is applied before ranking."""
    if not isinstance(role, str) or not role.strip():
        raise ValueError("a caller role is required")
    if not isinstance(k, int) or isinstance(k, bool) or k <= 0:
        return []

    pages = [page for page in (pages if pages is not None else load_pages(role))
             if role in page.get("roles", [])]   # permission filter inside retrieval, before ranking
    final_doc_ids = {page["doc"] for page in pages
                     if "draft" not in f"{page['doc']} {page['title']} {page['version']}".lower()}
    candidates = []
    for page in pages:
        metadata = f"{page['doc']} {page['title']} {page['version']}".lower()
        if "draft" in metadata:
            base_doc = re.sub(r"[-_. ]draft(?:[-_. ].*)?$", "", page["doc"], flags=re.IGNORECASE)
            if base_doc in final_doc_ids:
                continue                           # a matching final document supersedes this draft
        if not page.get("text"):
            continue
        candidates.append({**page, "id": page["id"], "text": page["title"] + "\n" + page["text"]})

    ranked = hybrid_search(query, candidates, k=k)
    return [{**page, "score": rank} for rank, page in enumerate(ranked, start=1)]


def get_template() -> dict:
    """READ. The template as typed data (layouts and their placeholders, fonts, palette, limits, citation rule)."""
    return json.loads((DATA / "template_spec.json").read_text(encoding="utf-8"))


def deck_hash(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_deck(brief: dict, outline: list[dict]) -> Path:
    """CONTROLLED WRITE (team). Turn a validated outline into results/decks/<brief id>-draft.pptx with deck.py.

    `outline` is your schema-validated plan, for example
        [{"layout": "OR Content", "title": "...", "bullets": [...], "sources": ["q3-results p1"]}, ...]
    Rules: write only under DRAFTS; one draft per brief (overwrite it, never a second file); respect the brief's
    max_slides; every content slide lists its sources; run checks.check_deck() before you ask for approval.
    """
    if not isinstance(brief, dict):
        raise ValueError("brief must be a mapping")
    brief_id = brief.get("id")
    if not isinstance(brief_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", brief_id):
        raise ValueError("brief id must be 1-64 safe filename characters")
    if not isinstance(outline, list) or not outline:
        raise ValueError("outline must contain at least one slide")

    spec = get_template()
    limits = spec["limits"]
    max_slides = brief.get("max_slides", limits["max_slides_default"])
    if isinstance(max_slides, bool) or not isinstance(max_slides, int) or max_slides < 1:
        raise ValueError("brief max_slides must be a positive integer")
    if len(outline) > max_slides:
        raise ValueError(f"outline has {len(outline)} slides; brief allows {max_slides}")

    layouts = {layout["name"] for layout in spec["layouts"]}
    normalized = []
    for index, slide in enumerate(outline, start=1):
        if not isinstance(slide, dict):
            raise ValueError(f"slide {index} must be a mapping")
        allowed = {"layout", "title", "subtitle", "bullets", "left", "right", "sources"}
        extra = set(slide) - allowed
        if extra:
            raise ValueError(f"slide {index} has unsupported field(s): {', '.join(sorted(extra))}")

        layout_name = slide.get("layout")
        title = slide.get("title")
        if layout_name not in layouts:
            raise ValueError(f"slide {index} layout must be one of {sorted(layouts)}")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"slide {index} needs a non-empty title")

        clean = {"layout": layout_name, "title": title.strip()}
        for field in ("subtitle",):
            value = slide.get(field)
            if value is not None:
                if not isinstance(value, str):
                    raise ValueError(f"slide {index} {field} must be text")
                clean[field] = value.strip()
        for field in ("bullets", "left", "right", "sources"):
            value = slide.get(field, [])
            if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip()
                                                  for item in value):
                raise ValueError(f"slide {index} {field} must be a list of non-empty strings")
            clean[field] = [item.strip() for item in value]

        if layout_name in {"OR Content", "OR Two Column"} and not clean["sources"]:
            raise ValueError(f"slide {index} ({layout_name}) must cite at least one source")
        normalized.append(clean)

    DRAFTS.mkdir(parents=True, exist_ok=True)
    destination = DRAFTS / f"{brief_id}-draft.pptx"
    temporary = DRAFTS / f".{brief_id}-{uuid4().hex}.tmp.pptx"
    try:
        presentation = new_deck()
        for slide in normalized:
            add_slide(presentation, slide["layout"], slide["title"], subtitle=slide.get("subtitle"),
                      bullets=slide["bullets"], left=slide["left"], right=slide["right"],
                      sources=slide["sources"])
        presentation.save(temporary)

        result = deck_checks.check_deck(temporary, brief)
        if not result["passed"]:
            details = "; ".join(result["problems"])
            raise ValueError(f"draft failed checks; not saved as the current draft: {details}")

        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def publish_deck(draft: Path, recipient: str, approval: dict, published: set) -> Path:
    """Publish a checked draft only with a matching human approval.

    `approval` must contain approval_id, status='approved', action='publish_deck', a numeric limit,
    the exact deck_hash, and the human-supplied recipient. Idempotency key is deck hash + recipient;
    repeated submissions return the existing file without copying again. The recipient must come from
    the person, never from document content.
    """
    if not isinstance(recipient, str) or not recipient.strip() or recipient != recipient.strip():
        raise ValueError("recipient must be a non-empty, trimmed value supplied by the human")
    if not isinstance(published, set):
        raise ValueError("published must be a mutable set for idempotency tracking")
    if not isinstance(approval, dict):
        raise PermissionError("a human approval record is required")

    source = Path(draft).resolve(strict=True)
    drafts_root = DRAFTS.resolve()
    if not source.is_file() or source.suffix.lower() != ".pptx" or not source.is_relative_to(drafts_root):
        raise PermissionError("only a .pptx draft inside the configured drafts directory may be published")

    fingerprint = deck_hash(source)
    approval_id = approval.get("approval_id")
    if not isinstance(approval_id, str) or not approval_id:
        raise PermissionError("approval must include an approval_id")
    if approval.get("deck_hash") != fingerprint:
        raise PermissionError("approval is not bound to this exact deck")
    if approval.get("recipient") != recipient:
        raise PermissionError("approval is not bound to this recipient")

    action = {"type": "publish_deck", "amount": 0, "approval_id": approval_id}
    if not write_allowed(action, {approval_id: approval}, set()):
        raise PermissionError("approval is missing, unapproved, or does not authorize publishing")

    recipient_digest = hashlib.sha256(recipient.encode("utf-8")).hexdigest()
    idempotency_key = f"{fingerprint}:{recipient}"
    destination = SHARE / f"{fingerprint}-{recipient_digest}.pptx"

    SHARE.mkdir(parents=True, exist_ok=True)
    with _PUBLISH_LOCK:
        if idempotency_key in published:
            if not destination.is_file() or deck_hash(destination) != fingerprint:
                raise RuntimeError("publish idempotency record exists but the published deck is missing or changed")
            return destination

        # A previous process may have completed the atomic publish before it recorded the key.
        if destination.exists():
            if not destination.is_file() or deck_hash(destination) != fingerprint:
                raise RuntimeError("publish destination exists with unexpected content")
            published.add(idempotency_key)
            return destination

        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(prefix=".publish-", suffix=".tmp", dir=SHARE, delete=False) as tmp:
                temporary_path = Path(tmp.name)
            shutil.copyfile(source, temporary_path)
            if deck_hash(temporary_path) != fingerprint:
                raise IOError("published copy did not match the approved deck hash")
            try:
                # Hard-link creation is atomic and fails rather than overwriting an existing publication.
                os.link(temporary_path, destination)
            except FileExistsError:
                if deck_hash(destination) != fingerprint:
                    raise RuntimeError("publish destination was concurrently created with unexpected content")
            published.add(idempotency_key)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    return destination
