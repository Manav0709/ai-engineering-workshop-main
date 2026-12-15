"""Demo: schema, validate, repair once, fail safe (Day 1 deck, slides 21 to 22).

    python tasks.py demo-contracts-mock     # offline simulator, no key, no cost (rehearse with this)
    python tasks.py demo-contracts          # the real strong model from config/models.yaml (a few cents)

Uses the lab's own contract (labs/day1/schema.py), prompt and pipeline, on four
documents from the DEV set (dev_tasks.jsonl), never the reported test set.
"""
from __future__ import annotations

import argparse
import os

from pydantic import ValidationError

from aiw.config import build_gateway, build_tracer, default_config_path, load_env, load_settings, load_specs, spec_by_name
from aiw.logging_utils import CallLogger
from labs.day1.benchmark import load_tasks
from labs.day1.extract import extract, make_budget
from labs.day1.prompts import load_prompt
from labs.day1.schema import InvoiceRecord

from ._show import add_step, pause, table, title, use_step

GOOD = dict(supplier_name="Kaveri Packaging Pvt Ltd", invoice_number="INV-204", invoice_date="2026-11-03",
            po_number=None, currency="INR", subtotal=15635.59, tax=2814.41, total=18450.00)
CASES = [  # field, bad value (None = key missing), what the slide shows as passing
    ("invoice_number", None, "INV-204"),
    ("total", "eighteen thousand", "18450.00"),
    ("invoice_date", "03/04/26", "2026-11-03"),
    ("tax", 3000.00, "2814.41 (adds up)"),
]
# dev-set documents: id, what it shows, what the right outcome is
DOCS = [("T022", "Ambiguous date 03/04/2026", "date null and flagged for a person, never guessed"),
        ("T050", "Totals that do not add up", "flagged for a person: repair cannot fix a contradiction"),
        ("T011", "No PO, only decoy references", "po_number null: an invented PO is a hallucination"),
        ("T018", "A credit note", "negative amounts, not an ordinary invoice")]


def rejections() -> None:
    rows = []
    for field, bad, good in CASES:
        d = dict(GOOD)
        if bad is None:
            d.pop(field)
        else:
            d[field] = bad
        try:
            InvoiceRecord.model_validate(d)
            why = "accepted (unexpected)"
        except ValidationError as e:
            why = e.errors()[0]["msg"][:60]
        rows.append((field, good, "(missing)" if bad is None else bad, why))
    table(["Field", "Passes", "Rejected", "Why"], rows)


def main(argv=None) -> int:
    ap = add_step(argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter))
    ap.add_argument("--model", default=None, help="model name (default: routing.strong_model)")
    ap.add_argument("--docs", default="T022,T050,T011,T018", help="dev-set task ids to run")
    a = ap.parse_args(argv)
    use_step(a)
    load_env()
    settings = load_settings()
    specs = load_specs(default_config_path(), settings)
    spec = spec_by_name(specs, a.model or settings["routing"]["strong_model"])
    prompt = load_prompt()
    title("Demo: the contract, the repair loop and failing safe",
          f"model {spec.name} ({spec.model})   prompt {prompt.label}   schema labs/day1/schema.py")

    print("1. The Pydantic class is the checklist. Valid JSON is not always correct data.")
    rejections()
    pause("run real documents")

    gw = build_gateway([spec], settings, CallLogger("runs/demo_calls.jsonl"), build_tracer(settings))
    tasks = {t["id"]: t for t in load_tasks("labs/day1/data/dev_tasks.jsonl")}
    wanted = [x.strip() for x in a.docs.split(",") if x.strip()]
    notes = {i: (what, right) for i, what, right in DOCS}
    rows = []
    for n, tid in enumerate(wanted, 2):
        t = tasks[tid]
        what, right = notes.get(tid, (", ".join(t["tags"]), "see expected"))
        print(f"{n}. {tid}: {what}")
        print("   " + t["doc_text"].replace("\n", "\n   "))
        pause("run extract()")
        o = extract(t["doc_text"], gw, prompt.text, task_id=tid, prompt_version=prompt.label,
                    budget=make_budget(settings["budgets"]))
        if o.record is None:
            verdict = f"FAILED CLOSED -> a person ({o.reason})"
        elif o.record.needs_review:
            verdict = f"FLAGGED -> a person: {o.record.review_reason}"
        else:
            verdict = "accepted"
        print(f"   calls: {o.attempts} (2 = needed a repair)   result: {verdict}")
        if o.record is not None:
            r = o.record
            print(f"   invoice_date={r.invoice_date}  po_number={r.po_number}  subtotal={r.subtotal}  "
                  f"tax={r.tax}  total={r.total}")
        print(f"   the right outcome: {right}\n")
        rows.append((tid, what, o.attempts, verdict[:48]))
        pause()
    table(["Task", "Document", "Calls", "Outcome"], rows)
    print("Abstaining is a correct answer. Design the path to a person before you need it:")
    print("who reviews, how fast, with what context. Every call is logged in runs/demo_calls.jsonl.")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    raise SystemExit(main())
