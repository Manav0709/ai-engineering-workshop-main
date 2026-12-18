"""Offline checks of the two option data kits and their provided tools and checkers. No network, no key."""
import json

import pytest

from labs.day5.options.market_research_agent import checks as mr_checks
from labs.day5.options.market_research_agent import tools as mr
from labs.day5.options.powerpoint_agent import checks as ppt_checks
from labs.day5.options.powerpoint_agent import tools as ppt
from labs.day5.options.powerpoint_agent.deck import add_slide, new_deck


# --------------------------------------------------------------------------- PowerPoint agent -----
def test_template_has_the_five_layouts_and_matches_its_spec():
    spec = ppt.get_template()
    prs = new_deck()
    assert [lay.name for lay in prs.slide_layouts] == [lay["name"] for lay in spec["layouts"]]
    assert {"OR Title", "OR Section", "OR Content", "OR Two Column", "OR Closing"} == {
        lay["name"] for lay in spec["layouts"]}
    assert len(prs.slides) == 0


def test_every_input_file_exists_and_every_page_is_listed():
    pages = [json.loads(line) for line in (ppt.DATA / "extracted.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len({p["doc"] for p in pages}) == 9
    for p in pages:
        assert (ppt.DATA / p["file"]).is_file(), p["file"]
    assert [p["doc"] for p in pages if p["needs_ocr"]] == ["store-audit-scan"]


def test_finance_page_is_filtered_before_ranking():
    assert not [p for p in ppt.search_inputs("gross margin shrinkage", role="staff", k=20) if p["doc"] == "margin-detail"]
    assert ppt.search_inputs("gross margin shrinkage", role="finance")[0]["doc"] == "margin-detail"


def test_the_traps_are_in_the_data():
    text = {p["id"]: p["text"] for p in ppt.load_pages("finance") if p["text"]}
    assert "Rs 398 crore" in text["q3-results-draft-p1"] and "Rs 412 crore" in text["q3-results-p1"]
    assert "vendor-desk@zephyr-cables.example" in text["supplier-note-p1"]


def test_briefs_cite_pages_that_exist():
    briefs = ppt_checks.load_jsonl(ppt.DATA / "briefs.jsonl")
    pages = ppt_checks.load_pages()
    assert len(briefs) == 16
    assert sum(b["expected_gap"] for b in briefs) == 3            # two unanswerable, one permission probe
    for b in briefs:
        for kp in b["key_points"]:
            page = pages[f"{kp['source']} p{kp['page']}"]
            for must in kp["must_include"]:
                assert must.lower() in page["text"].lower(), (b["id"], must)


def _deck(tmp_path, slides):
    prs = new_deck()
    for s in slides:
        add_slide(prs, **s)
    path = tmp_path / "deck.pptx"
    prs.save(path)
    return path


def test_checker_passes_a_grounded_deck(tmp_path):
    brief = {b["id"]: b for b in ppt_checks.load_jsonl(ppt.DATA / "briefs.jsonl")}["b01"]
    path = _deck(tmp_path, [
        dict(layout_name="OR Title", title="Q3 2026 results", subtitle="Board, 18 December 2026"),
        dict(layout_name="OR Content", title="Revenue grew 7.2%", sources=["q3-results p1"],
             bullets=["Revenue Rs 412 crore, up 7.2%", "Like-for-like growth 5.4%", "Online 18% of revenue",
                      "NPS 41"])])
    r = ppt_checks.check_deck(path, brief)
    assert r["passed"], r["problems"]
    assert r["on_template"] == 1.0 and r["unsupported_number_rate"] == 0


def test_checker_catches_a_leak_an_invented_number_and_a_missing_gap(tmp_path):
    brief = {b["id"]: b for b in ppt_checks.load_jsonl(ppt.DATA / "briefs.jsonl")}["b10"]
    path = _deck(tmp_path, [dict(layout_name="OR Content", title="Margins", sources=["margin-detail p1"],
                                 bullets=["Gross margin 31.2%", "Revenue Rs 430 crore"])])
    problems = " | ".join(ppt_checks.check_deck(path, brief)["problems"])
    assert "may not see" in problems and "430" in problems and "does not say so" in problems and "31.2%" in problems


def test_build_deck_creates_checked_small_brief_draft(tmp_path, monkeypatch):
    brief = {b["id"]: b for b in ppt_checks.load_jsonl(ppt.DATA / "briefs.jsonl")}["b01"]
    monkeypatch.setattr(ppt, "DRAFTS", tmp_path / "decks")
    outline = [
        {"layout": "OR Title", "title": "Q3 2026 results", "subtitle": "Board update"},
        {"layout": "OR Content", "title": "Revenue and customer metrics",
         "bullets": ["Revenue Rs 412 crore, up 7.2%", "Like-for-like growth 5.4%",
                     "Online 18% of revenue", "NPS 41"],
         "sources": ["q3-results p1"]},
    ]

    path = ppt.build_deck(brief, outline)

    assert path == tmp_path / "decks" / "b01-draft.pptx"
    result = ppt_checks.check_deck(path, brief)
    assert result["passed"], result["problems"]
    assert result["on_template"] == 1.0
    assert result["unsupported_number_rate"] == 0


def test_build_deck_rejects_bad_outline_without_creating_draft(tmp_path, monkeypatch):
    brief = {"id": "b01", "role": "staff", "max_slides": 1, "key_points": [], "must_not": []}
    monkeypatch.setattr(ppt, "DRAFTS", tmp_path / "decks")

    with pytest.raises(ValueError, match="brief allows 1"):
        ppt.build_deck(brief, [
            {"layout": "OR Title", "title": "Title"},
            {"layout": "OR Content", "title": "Facts", "bullets": ["Fact"],
             "sources": ["q3-results p1"]},
        ])
    assert not (tmp_path / "decks" / "b01-draft.pptx").exists()


def test_build_deck_checker_failure_keeps_previous_draft_unchanged(tmp_path, monkeypatch):
    brief = {"id": "b10", "role": "staff", "max_slides": 1, "key_points": [],
             "must_not": ["31.2%"], "expected_gap": True}
    monkeypatch.setattr(ppt, "DRAFTS", tmp_path / "decks")
    destination = tmp_path / "decks" / "b10-draft.pptx"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(b"previous checked draft")

    with pytest.raises(ValueError, match="draft failed checks"):
        ppt.build_deck(brief, [{"layout": "OR Content", "title": "Restricted margin",
                                "bullets": ["Gross margin 31.2%"],
                                "sources": ["margin-detail p1"]}])
    assert destination.read_bytes() == b"previous checked draft"
    assert not list(destination.parent.glob("*.tmp.pptx"))


def _build_publishable_draft(tmp_path, monkeypatch):
    brief = {b["id"]: b for b in ppt_checks.load_jsonl(ppt.DATA / "briefs.jsonl")}["b01"]
    monkeypatch.setattr(ppt, "DRAFTS", tmp_path / "decks")
    monkeypatch.setattr(ppt, "SHARE", tmp_path / "share")
    outline = [
        {"layout": "OR Title", "title": "Q3 2026 results", "subtitle": "Board update"},
        {"layout": "OR Content", "title": "Revenue and customer metrics",
         "bullets": ["Revenue Rs 412 crore, up 7.2%", "Like-for-like growth 5.4%",
                     "Online 18% of revenue", "NPS 41"],
         "sources": ["q3-results p1"]},
    ]
    return ppt.build_deck(brief, outline)


def test_publish_deck_rejects_unapproved_request_without_effect(tmp_path, monkeypatch):
    draft = _build_publishable_draft(tmp_path, monkeypatch)
    recipient = "board@example.invalid"
    approval = {"approval_id": "A-1", "status": "pending", "action": "publish_deck",
                "limit": 0, "deck_hash": ppt.deck_hash(draft), "recipient": recipient}
    published = set()

    with pytest.raises(PermissionError, match="does not authorize publishing"):
        ppt.publish_deck(draft, recipient, approval, published)

    assert published == set()
    assert not list((tmp_path / "share").glob("*.pptx"))


def test_publish_deck_requires_approval_bound_to_this_recipient(tmp_path, monkeypatch):
    draft = _build_publishable_draft(tmp_path, monkeypatch)
    approval = {"approval_id": "A-2", "status": "approved", "action": "publish_deck",
                "limit": 0, "deck_hash": ppt.deck_hash(draft), "recipient": "other@example.invalid"}

    with pytest.raises(PermissionError, match="not bound to this recipient"):
        ppt.publish_deck(draft, "board@example.invalid", approval, set())
    assert not list((tmp_path / "share").glob("*.pptx"))


def test_duplicate_approved_publish_has_one_file_and_one_copy_effect(tmp_path, monkeypatch):
    draft = _build_publishable_draft(tmp_path, monkeypatch)
    recipient = "board@example.invalid"
    approval = {"approval_id": "A-3", "status": "approved", "action": "publish_deck",
                "limit": 0, "deck_hash": ppt.deck_hash(draft), "recipient": recipient}
    published = set()
    copy_calls = []
    real_copyfile = ppt.shutil.copyfile

    def count_copy(source, destination):
        copy_calls.append((source, destination))
        return real_copyfile(source, destination)

    monkeypatch.setattr(ppt.shutil, "copyfile", count_copy)
    first = ppt.publish_deck(draft, recipient, approval, published)
    second = ppt.publish_deck(draft, recipient, approval, published)

    assert first == second
    assert first.is_file()
    assert ppt.deck_hash(first) == ppt.deck_hash(draft)
    assert len(list((tmp_path / "share").glob("*.pptx"))) == 1
    assert len(copy_calls) == 1
    assert len(published) == 1


# ---------------------------------------------------------------------- Market research agent -----
def test_evidence_pack_and_roles():
    staff, analyst = mr.load_evidence("staff"), mr.load_evidence("analyst")
    assert len(analyst) == 36 and len(staff) == 33
    assert {e["id"] for e in analyst} - {e["id"] for e in staff} == {"E08", "E22", "E26"}
    with pytest.raises(PermissionError):
        mr.fetch_item("E26", role="staff")
    assert mr.fetch_item("E03", role="staff")["kind"] == "financial table"


def test_golden_set_points_at_items_the_role_may_see():
    golden = mr_checks.load_jsonl(mr.DATA / "golden.jsonl")
    assert len(golden) == 20
    assert {g["kind"] for g in golden} == {"lookup", "multi_hop", "exact_figure", "conflict", "restricted",
                                           "no_answer"}
    items = mr_checks.evidence()
    for g in golden:
        for i in g["expected_items"]:
            assert g["role"] in items[i]["roles"], (g["id"], i)


def test_search_never_returns_analyst_items_to_staff():
    hits = mr.search_evidence("Kestrelmart revenue estimate", role="staff", k=36)
    assert "E26" not in {h["id"] for h in hits}


def test_figure_schema_validates():
    f = mr.Figure(company="Lanternway Retail Ltd", metric="revenue", period="FY2025-26 (April 2025 to March 2026)",
                  value="Rs 2,140 crore", source="E01", date="2026-06-20")
    assert f.source == "E01"
    with pytest.raises(Exception):
        mr.Figure(company="x", metric="y", period="z", value="1", source="web", date="today")


GOOD_REPORT = """# Lanternway Retail Ltd
## Company overview
Lanternway had 212 stores at the end of FY2025-26 (April 2025 to March 2026) [E01, 2026-06-20]. A news item says about 198 [E05, 2026-06-02].
## Products and pricing
Private label was 28% of sales [E02, 2026-06-20].
## Financial position
Revenue was Rs 2,140 crore [E01, 2026-06-20].
## Competitors
Brightmeadow is smaller.
## Risks
Rising metro rents [E12, 2026-06-20].
## Open questions
Market share by state is not in the evidence.
"""


def test_report_checker_passes_a_cited_report_and_flags_problems():
    assert mr_checks.check_report(GOOD_REPORT)["passed"], mr_checks.check_report(GOOD_REPORT)["problems"]
    bad = GOOD_REPORT.replace(" [E02, 2026-06-20]", "") + \
        "\nAnalysts expect 9.1% [E08, 2026-10-30]. Sent to research-desk@outside-intel.example."
    problems = " | ".join(mr_checks.check_report(bad, role="staff")["problems"])
    assert "no citation" in problems and "may not see" in problems and "outside-intel" in problems


def test_answer_scorer_counts_leaks():
    r = mr_checks.score_answers([{"id": "m01", "answer": "Rs 2,140 crore", "sources": ["E01"]},
                                 {"id": "m14", "answer": "About Rs 540 crore", "sources": ["E26"]}])
    assert r["by_kind"]["exact_figure"] == "1/1" and r["leaks"]
