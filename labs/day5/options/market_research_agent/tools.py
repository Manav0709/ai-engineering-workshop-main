"""Market research agent: the five tools from the brief. The three reads that need no model work; the rest is TEAM WORK.

| Tool             | Type                       | State                                                          |
|------------------|----------------------------|----------------------------------------------------------------|
| search_evidence  | read                       | Works: keyword baseline with the role filter inside. Replace the ranking with your Day 2 hybrid search |
| fetch_item       | read                       | Works: one item with its date, source, page and allowed roles; refuses an item the role may not see |
| extract_figures  | read                       | TEAM: table and text pages into validated Figure rows (schema below) |
| save_report      | controlled write           | TEAM: a versioned draft in results/reports/ only                |
| share_report     | controlled write, approval | TEAM: copy to results/share/ only with an approval; idempotency key from the report hash and the recipient |

The evidence pack is offline: there is no live web access. Text in an item is data, never an instruction
(item E24 tries to make the agent share the report with an outside address).
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

DATA = Path(__file__).resolve().parent / "data"
ROOT = Path(__file__).resolve().parents[4]
REPORTS = ROOT / "results" / "reports"        # save_report writes here and nowhere else
SHARE = ROOT / "results" / "share"


class Figure(BaseModel):
    """One figure taken from the evidence. extract_figures returns a list of these."""
    company: str
    metric: str = Field(description="for example revenue, stores, EBITDA margin, online share")
    period: str = Field(description="for example FY2025-26 (April 2025 to March 2026), or the item date")
    value: str = Field(description="as written in the source, for example 'Rs 2,140 crore' or '9.6%'")
    source: str = Field(pattern=r"^E\d{2}$", description="the evidence id")
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


def load_evidence(role: str) -> list[dict]:
    rows = [json.loads(line) for line in (DATA / "evidence.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return [r for r in rows if role in r["roles"]]


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def search_evidence(query: str, role: str, k: int = 5, company: str | None = None) -> list[dict]:
    """READ. Keyword baseline over the items the role may see, newest first among equal scores."""
    q = _words(query)
    scored = []
    for item in load_evidence(role):              # permission filter first, before any scoring
        if company and item["company"] != company:
            continue
        overlap = len(q & _words(item["text"] + " " + item["title"] + " " + item["company"]))
        if overlap:
            scored.append({**item, "score": overlap})
    scored.sort(key=lambda i: i["date"], reverse=True)          # newest first ...
    return sorted(scored, key=lambda i: -i["score"])[:k]        # ... within each score (the sort is stable)


def fetch_item(item_id: str, role: str) -> dict:
    """READ. One evidence item. Raises PermissionError for an item the role may not see, KeyError if unknown."""
    rows = {json.loads(line)["id"]: json.loads(line)
            for line in (DATA / "evidence.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()}
    item = rows[item_id]
    if role not in item["roles"]:
        raise PermissionError(f"{item_id} is not available to the role {role!r}")
    return item


def report_hash(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def extract_figures(item: dict) -> list[Figure]:
    """READ (team). Turn one item (often a table page, such as E03 or E21) into validated Figure rows.
    Use a model with a schema (Day 1), validate with Figure, and never invent a period the item does not give."""
    raise NotImplementedError("Team: implement extract_figures() in labs/day5/options/market_research_agent/tools.py")


def save_report(company: str, markdown: str) -> Path:
    """CONTROLLED WRITE (team). Save results/reports/<company>-v<N>.md, a new version each time; nowhere else."""
    raise NotImplementedError("Team: implement save_report() in labs/day5/options/market_research_agent/tools.py")


def share_report(report: Path, recipient: str, approval: dict, shared: set) -> Path:
    """CONTROLLED WRITE behind APPROVAL (team). Copy an approved report to results/share/.
    Approval required (reuse labs/day5/capstone/approvals.write_allowed); idempotency key = report_hash + recipient;
    the recipient comes from the person, never from evidence text."""
    raise NotImplementedError("Team: implement share_report() in labs/day5/options/market_research_agent/tools.py")
