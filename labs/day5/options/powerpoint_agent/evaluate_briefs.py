"""Offline contract evaluation across the 16 supplied PowerPoint briefs.

This uses deterministic, brief-derived outlines rather than a live model. It validates
retrieval permissions, citations, deck checks, and safe OCR blocking; it is not a
measurement of model quality or production cost/latency.

Run: python -m labs.day5.options.powerpoint_agent.evaluate_briefs
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

from labs.day5.capstone.app import OcrRequiredError, create_deck_request
from labs.day5.options.powerpoint_agent import checks, tools


def _fixture_outline(brief: dict) -> list[dict]:
    """Create a deterministic evaluation response from each brief's provided key points."""
    points = brief.get("key_points", [])
    if brief.get("expected_gap") and not points:
        if brief["id"] == "b10":
            title = "Finance margin details are not available to staff"
        else:
            title = "Requested information is not available in the documents"
        return [{"layout": "OR Closing", "title": title}]

    groups: dict[tuple[str, int], list[str]] = {}
    for point in points:
        groups.setdefault((point["source"], point["page"]), []).append(point["point"])
    content_slides = []
    for (source, page), bullets in groups.items():
        if brief["id"] == "b02":
            bullets.append("The final version supersedes the earlier draft.")
        content_slides.append({
            "layout": "OR Content",
            "title": f"{brief['topic']} — evidence summary",
            "bullets": bullets,
            "sources": [f"{source} p{page}"],
        })

    if brief.get("max_slides") == 1:
        if len(content_slides) != 1:
            raise ValueError(f"fixture cannot fit {brief['id']} into its one-slide limit")
        content_slides[0]["title"] = "Q3 results summary"
        return content_slides

    return [{"layout": "OR Title", "title": brief["topic"]}, *content_slides]


def _fixture_provider(outline: list[dict]):
    response = json.dumps(outline, ensure_ascii=False)

    def provide(_prompt: str) -> dict[str, Any]:
        return {"output": response, "cost_usd": 0.0}

    return provide


def _truth_ocr(page: dict, *, timeout: float = 30.0) -> dict[str, Any]:
    """Test-only oracle transcription; never use this as a real OCR result."""
    truth = json.loads((tools.DATA / "scan_truth.json").read_text(encoding="utf-8"))
    match = next((row for row in truth if row["id"] == f"{page['doc']}-p{page['page']}"), None)
    if match is None:
        raise ValueError(f"no fixture OCR truth for {page['doc']} p{page['page']}")
    return {"output": match["text"], "cost_usd": 0.0}


def evaluate_all_briefs(*, keep_drafts: bool = False, use_truth_ocr: bool = False) -> list[dict]:
    """Run all supplied briefs with deterministic fixtures; optionally retain drafts and use oracle OCR."""
    briefs = checks.load_jsonl(tools.DATA / "briefs.jsonl")
    original_drafts = tools.DRAFTS
    results = []
    def run_in(drafts_path: Path) -> None:
        nonlocal results
        tools.DRAFTS = drafts_path
        for brief in briefs:
            row = {"brief": brief["id"], "kind": brief.get("kind", "normal"), "status": None,
                   "passed": False, "problems": []}
            try:
                outline = _fixture_outline(brief)
                request = create_deck_request(
                    brief, brief.get("role", "staff"),
                    [("fixture", _fixture_provider(outline))],
                    ocr_provider=_truth_ocr if use_truth_ocr else None,
                )
                row.update({"status": "PASS" if request["check"]["passed"] else "FAIL",
                            "passed": request["check"]["passed"],
                            "slides": request["check"]["slides"],
                            "on_template": request["check"]["on_template"],
                            "unsupported_number_rate": request["check"]["unsupported_number_rate"],
                            "retrieved_pages": request["retrieved_pages"],
                            "steps_used": request["steps_used"],
                            "cost_usd": request["cost_usd"],
                            "prompt_version": request["prompt_version"],
                            "draft": str(request["draft"]) if keep_drafts else None,
                            "problems": request["check"]["problems"]})
                expected = {(point["source"], point["page"]) for point in brief.get("key_points", [])
                            if point.get("source") and point.get("page")}
                if expected:
                    retrieved_refs = []
                    for cited in request["retrieved_pages"]:
                        source, page_no = cited.rsplit(" p", 1)
                        retrieved_refs.append((source, int(page_no)))
                    hits = [rank for rank, ref in enumerate(retrieved_refs, start=1) if ref in expected]
                    row["retrieval"] = {
                        "expected_pages": len(expected),
                        "recall_at_k": len(set(retrieved_refs) & expected) / len(expected),
                        "reciprocal_rank": 1 / min(hits) if hits else 0.0,
                    }
            except OcrRequiredError as exc:
                row.update({"status": "BLOCKED_OCR", "passed": True, "problems": [str(exc)]})
            except Exception as exc:
                row.update({"status": "FAIL", "passed": False,
                            "problems": [f"{type(exc).__name__}: {exc}"]})
            results.append(row)

    try:
        if keep_drafts:
            run_in(original_drafts)
        else:
            with tempfile.TemporaryDirectory(prefix="ppt-brief-eval-") as temp_dir:
                run_in(Path(temp_dir) / "drafts")
    finally:
        tools.DRAFTS = original_drafts
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="results/day5_powerpoint_eval.json")
    parser.add_argument("--write-decks", action="store_true", help="retain every generated fixture draft in results/decks")
    parser.add_argument("--fixture-ocr", action="store_true",
                        help="use scan_truth.json as an oracle fixture for b08; not a real OCR run")
    args = parser.parse_args(argv)

    results = evaluate_all_briefs(keep_drafts=args.write_decks, use_truth_ocr=args.fixture_ocr)
    scored = [row["retrieval"] for row in results if row.get("retrieval")]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "evaluation": "deterministic_fixture_contract_check",
        "live_model_evaluated": False,
        "production_ready": False,
        "briefs": results,
        "summary": {
            "total": len(results),
            "passed_or_safely_blocked": sum(row["passed"] for row in results),
            "blocked_ocr": sum(row["status"] == "BLOCKED_OCR" for row in results),
            "failed": sum(row["status"] == "FAIL" for row in results),
            "retrieval_briefs_scored": len(scored),
            "mean_recall_at_k": round(sum(row["recall_at_k"] for row in scored) / len(scored), 4)
            if scored else None,
            "mean_reciprocal_rank": round(sum(row["reciprocal_rank"] for row in scored) / len(scored), 4)
            if scored else None,
        },
        "fixture_ocr_used": args.fixture_ocr,
        "drafts_retained": args.write_decks,
    }
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    for row in results:
        print(f"{row['brief']}: {row['status']}" +
              (f" — {'; '.join(row['problems'])}" if row["status"] != "PASS" else ""))
    print(f"\nSaved {output}. Summary: {payload['summary']}")
    print("Fixture-only contract check; not a live-model evaluation or production-readiness claim.")
    return 1 if payload["summary"]["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
