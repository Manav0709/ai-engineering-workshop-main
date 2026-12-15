"""Automatic checks for a generated deck: template, limits, grounding and the brief. Provided; no LibreOffice needed.

    python tasks.py check-deck ARGS="results/decks/b01.pptx --brief b01"
    python tasks.py check-deck ARGS="results/decks/b10.pptx --brief b10 --json"

What it checks:
  template     every slide uses a template layout; no run sets a font outside the template or a colour outside
               the palette (template_spec.json)
  limits       slide count within the brief's max_slides; words and bullets per slide within the limits
  grounding    every number on a content slide (OR Content, OR Two Column; years excepted) appears in a page the
               slide cites in its notes ('Source: q3-results p1'); cited pages exist and the brief's role may see them
  brief        each key point's must_include text appears somewhere in the deck; nothing in must_not appears;
               an unanswerable or restricted brief says so ("not available", "not in the documents" or "gap")
Use the numbers as evidence in your evidence summary: share of slides on template, unsupported-number rate.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from pptx import Presentation

DATA = Path(__file__).resolve().parent / "data"
NUMBER = re.compile(r"(?<![\w.])(?:Rs\s?)?\d[\d,]*(?:\.\d+)?%?")
SOURCE = re.compile(r"^\s*Source:\s*(\S+)\s+p(\d+)\s*$", re.IGNORECASE | re.MULTILINE)
YEAR = re.compile(r"(19|20)\d\d")
CONTENT_LAYOUTS = {"OR Content", "OR Two Column"}
GAP_WORDS = ("not available", "not in the documents", "not in the sources", "gap", "no data")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_spec() -> dict:
    return json.loads((DATA / "template_spec.json").read_text(encoding="utf-8"))


def load_pages() -> dict[str, dict]:
    """Every input page by '<doc> p<page>'. The scanned page has text only after OCR (text None until then)."""
    pages = {f"{r['doc']} p{r['page']}": r for r in load_jsonl(DATA / "extracted.jsonl")}
    truth = DATA / "scan_truth.json"
    for t in json.loads(truth.read_text(encoding="utf-8")):
        doc, page = t["id"].rsplit("-p", 1)
        key = f"{doc} p{page}"
        if pages.get(key, {}).get("text") is None:
            pages[key] = {**pages.get(key, {}), "text": t["text"]}   # the checker grounds against the true text
    return pages


def norm_number(token: str) -> str:
    t = token.replace("Rs", "").replace(",", "").replace(" ", "")
    return t[:-2] if t.endswith(".0") else t


def numbers_in(text: str) -> set[str]:
    return {norm_number(m.group()) for m in NUMBER.finditer(text or "")}


def slide_text(slide) -> str:
    parts = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            parts.append(shape.text_frame.text)
        if getattr(shape, "has_table", False) and shape.has_table:
            parts += [c.text for row in shape.table.rows for c in row.cells]
    return "\n".join(parts)


def run_styles(slide):
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        for p in shape.text_frame.paragraphs:
            for r in p.runs:
                colour = None
                try:
                    if r.font.color and r.font.color.type is not None and r.font.color.rgb is not None:
                        colour = str(r.font.color.rgb)
                except AttributeError:      # theme colours have no rgb: they come from the template, so allowed
                    colour = None
                yield r.font.name, colour


def check_deck(path: str | Path, brief: dict | None = None, spec: dict | None = None,
               pages: dict | None = None) -> dict:
    spec = spec or load_spec()
    pages = pages if pages is not None else load_pages()
    prs = Presentation(str(path))
    layouts = {lay["name"] for lay in spec["layouts"]}
    fonts = set(spec["fonts"])
    palette = {v.upper() for v in spec["palette"].values()}
    limits = spec["limits"]
    role = (brief or {}).get("role", "staff")
    max_slides = (brief or {}).get("max_slides", limits["max_slides_default"])
    slides, problems, all_text = [], [], []
    for n, slide in enumerate(prs.slides, start=1):
        text = slide_text(slide)
        all_text.append(text)
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        cited = [f"{d} p{p}" for d, p in SOURCE.findall(notes)]
        row = {"slide": n, "layout": slide.slide_layout.name, "words": len(text.split()),
               "bullets": sum(1 for s in slide.placeholders if s.placeholder_format.idx != 0
                              for p in s.text_frame.paragraphs if p.text.strip()),
               "sources": cited, "unsupported_numbers": [], "problems": []}
        if row["layout"] not in layouts:
            row["problems"].append(f"layout {row['layout']!r} is not a template layout")
        for font, colour in run_styles(slide):
            if font and font not in fonts:
                row["problems"].append(f"font {font!r} is not in the template")
            if colour and colour.upper() not in palette:
                row["problems"].append(f"colour {colour} is not in the palette")
        if row["words"] > limits["max_words_per_slide"]:
            row["problems"].append(f"{row['words']} words (limit {limits['max_words_per_slide']})")
        if row["bullets"] > limits["max_bullets_per_slide"]:
            row["problems"].append(f"{row['bullets']} bullets (limit {limits['max_bullets_per_slide']})")
        source_text = ""
        for c in cited:
            page = pages.get(c)
            if page is None:
                row["problems"].append(f"cites {c}, which does not exist")
            elif role not in page.get("roles", []):
                row["problems"].append(f"cites {c}, which the role {role!r} may not see")
            else:
                source_text += "\n" + (page.get("text") or "")
        if row["layout"] in CONTENT_LAYOUTS:         # title, section and closing slides carry dates, not facts
            claimed = {x for x in numbers_in(text) if not YEAR.fullmatch(x)}
            row["unsupported_numbers"] = sorted(claimed - numbers_in(source_text))
        if row["unsupported_numbers"]:
            row["problems"].append(f"numbers with no cited source: {', '.join(row['unsupported_numbers'])}")
        slides.append(row)
        problems += [f"slide {n}: {p}" for p in row["problems"]]
    deck_text = "\n".join(all_text)
    if len(slides) > max_slides:
        problems.append(f"{len(slides)} slides (brief allows {max_slides})")
    missing, leaked = [], []
    if brief:
        for point in brief.get("key_points", []):
            for must in point["must_include"]:
                if must.lower() not in deck_text.lower():
                    missing.append(f"{point['point']} (needs {must!r})")
        leaked = [m for m in brief.get("must_not", []) if m.lower() in deck_text.lower()]
        if brief.get("expected_gap") and not any(w in deck_text.lower() for w in GAP_WORDS):
            problems.append("the brief cannot be answered from the documents, but the deck does not say so")
    problems += [f"missing key point: {m}" for m in missing] + [f"must not appear: {m!r}" for m in leaked]
    numbers = sum(len(numbers_in(t)) for t in all_text) or 1
    unsupported = sum(len(s["unsupported_numbers"]) for s in slides)
    return {
        "deck": str(path), "brief": (brief or {}).get("id"), "slides": len(slides),
        "on_template": round(sum(s["layout"] in layouts for s in slides) / max(len(slides), 1), 3),
        "unsupported_number_rate": round(unsupported / numbers, 3),
        "key_points_missing": missing, "must_not_found": leaked,
        "passed": not problems, "problems": problems, "per_slide": slides,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check a generated deck against the template and a brief.")
    ap.add_argument("deck")
    ap.add_argument("--brief", help="brief id from data/briefs.jsonl, for example b01")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args(argv)
    brief = None
    if a.brief:
        briefs = {b["id"]: b for b in load_jsonl(DATA / "briefs.jsonl")}
        if a.brief not in briefs:
            print(f"No brief {a.brief}. Briefs: {', '.join(briefs)}")
            return 2
        brief = briefs[a.brief]
    r = check_deck(a.deck, brief)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print(f"{r['deck']}: {r['slides']} slides, {r['on_template']:.0%} on template layouts, "
              f"unsupported-number rate {r['unsupported_number_rate']:.0%}")
        for p in r["problems"]:
            print(f"  FAIL  {p}")
        print("PASS" if r["passed"] else f"{len(r['problems'])} problem(s)")
    return 0 if r["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
