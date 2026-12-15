"""Build slides on the Orchard Row template with python-pptx. Provided, so your team spends Day 5 on the agent.

    from labs.day5.options.powerpoint_agent.deck import new_deck, add_slide
    prs = new_deck()
    add_slide(prs, "OR Title", "Q3 2026 results", subtitle="Board, 18 December 2026")
    add_slide(prs, "OR Content", "Revenue grew 7.2%", bullets=["Revenue Rs 412 crore"], sources=["q3-results p1"])
    prs.save("results/decks/b01-draft.pptx")

Layouts (data/template_spec.json): OR Title, OR Section, OR Content, OR Two Column, OR Closing.
Sources go in the speaker notes, one per line ("Source: q3-results p1"); checks.py reads them from there.
Text takes the template's fonts and colours: never set a font or a colour on a run, or the template check fails.
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation

DATA = Path(__file__).resolve().parent / "data"
TEMPLATE = DATA / "template.pptx"


def new_deck(template: Path = TEMPLATE):
    """A new, empty deck on the template (all five layouts, no slides)."""
    return Presentation(str(template))


def layout(prs, name: str):
    for lay in prs.slide_layouts:
        if lay.name == name:
            return lay
    raise KeyError(f"No layout {name!r}. The template has: {[lay.name for lay in prs.slide_layouts]}")


def _fill(placeholder, lines: list[str]) -> None:
    tf = placeholder.text_frame
    tf.text = lines[0] if lines else ""
    for line in lines[1:]:
        tf.add_paragraph().text = line


def add_slide(prs, layout_name: str, title: str, *, subtitle: str | None = None, bullets: list[str] | None = None,
              left: list[str] | None = None, right: list[str] | None = None, sources: list[str] | None = None):
    """Add one slide. Title layouts take `subtitle`; content takes `bullets`; two-column takes `left` and `right`.
    `sources` are written to the speaker notes as 'Source: <doc id> p<page>' lines."""
    slide = prs.slides.add_slide(layout(prs, layout_name))
    body = [ph for ph in slide.placeholders if ph.placeholder_format.idx != 0]
    if slide.shapes.title is not None:
        slide.shapes.title.text = title
    if layout_name in ("OR Title", "OR Section") and body:
        _fill(body[0], [subtitle or ""])
    elif layout_name == "OR Content" and body:
        _fill(body[0], bullets or [])
    elif layout_name == "OR Two Column" and len(body) >= 2:
        _fill(body[0], left or [])
        _fill(body[1], right or [])
    for ph in [ph for ph in slide.placeholders if ph.placeholder_format.idx != 0]:
        if not ph.text_frame.text.strip():           # leave no empty "Click to add text" boxes behind
            ph._element.getparent().remove(ph._element)
    if sources:
        slide.notes_slide.notes_text_frame.text = "\n".join(f"Source: {s}" for s in sources)
    return slide
