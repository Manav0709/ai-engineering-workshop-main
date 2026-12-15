#!/usr/bin/env python3
"""Regenerate labs/day1/data/tasks.jsonl: 50 SYNTHETIC supplier invoices (40 standard, 10 hard)
addressed to the fictional retailer in aiw/company.py.

All suppliers, numbers and people are invented. Deterministic (seeded), so the
file is reproducible:  python tasks.py dataset      (trainer use; participants should not)
Dev set (different documents, same shape):  python -m scripts.make_dataset 777 dev_tasks.jsonl

Each task: {id, difficulty, tags, doc_text, expected{8 fields}, must_review}
must_review=true means the right behaviour is to ABSTAIN / flag for a person.
"""
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

from aiw.company import COMPANY_NAME

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261109
OUT = sys.argv[2] if len(sys.argv) > 2 else "tasks.jsonl"
rng = random.Random(SEED)

SUPPLIERS = [
    "Kestrel Industrial Supplies Pvt Ltd", "Lumen Packaging Co", "Orchid Logistics LLP",
    "Banyan Office Solutions", "Meridian Tooling GmbH", "Saffron Textile Mills",
    "Cobalt Fasteners Ltd", "Juniper Print Works", "Tandem Cold Storage Pvt Ltd",
    "Alder & Finch Stationers", "Quarry Lane Hardware", "Pinewood Cleaning Services",
    "Zephyr Cable Systems", "Marigold Catering Co", "Ironbark Safety Equipment",
    "Larkspur IT Consumables", "Westerly Paper Merchants", "Nimbus Courier Services",
    "Tamarind Uniform Works", "Granite Peak Chemicals Ltd",
]
ITEMS = ["Hex bolts M8 (box)", "A4 paper reams", "Packing tape rolls", "Safety gloves (pair)",
         "Toner cartridge", "Cable ties (pack)", "Pallet wrap", "LED panel light", "Cleaning concentrate 5L",
         "Courier charges", "Printed brochures", "Cold-chain handling", "Uniform set", "Label stock"]
CURS = {"INR": ("Indian Rupees", 0.18), "USD": ("US Dollars", 0.08), "EUR": ("Euro", 0.19), "GBP": ("Pound Sterling", 0.20)}
DATE_FMTS = ["%Y-%m-%d", "%d %b %Y", "%b %d, %Y", "%d %B %Y"]


def money(x, lakh=False):
    s = f"{abs(x):,.2f}"
    if lakh and abs(x) >= 100000:
        whole, dec = f"{abs(x):.2f}".split(".")
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ",".join(parts + [tail]) + "." + dec
    return ("-" if x < 0 else "") + s


def rand_date():
    return date(2026, 1, 5) + timedelta(days=rng.randint(0, 300))


def base_fields(cur=None, po=True):
    cur = cur or rng.choices(list(CURS), [5, 2, 2, 1])[0]
    n = rng.randint(2, 4)
    lines = []
    sub = 0.0
    for _ in range(n):
        q, u = rng.randint(1, 40), rng.choice([120, 250, 480, 975, 1500, 2250, 4800])
        amt = round(q * u * (1 if cur == "INR" else 0.012), 2)
        lines.append((rng.choice(ITEMS), q, amt)); sub += amt
    sub = round(sub, 2)
    rate = CURS[cur][1]
    tax = round(sub * rate, 2)
    return dict(supplier_name=rng.choice(SUPPLIERS), invoice_number=f"INV-{rng.randint(10000, 99999)}",
                invoice_date=rand_date(), po_number=(f"PO-{rng.randint(10000, 99999)}" if po else None),
                currency=cur, subtotal=sub, tax=tax, total=round(sub + tax, 2)), lines, rate


def render(f, lines, rate, style, lakh=False, fmt=None):
    fmt = fmt or rng.choice(DATE_FMTS)
    d = f["invoice_date"].strftime(fmt)
    taxname = {"INR": "GST", "USD": "Sales Tax", "EUR": "VAT", "GBP": "VAT"}[f["currency"]]
    po = f["po_number"] or "N/A"
    items = "\n".join(f"{n:<28} {q:>3} {money(a, lakh):>14}" for n, q, a in lines)
    m = lambda x: money(x, lakh)
    if style == 0:
        return (f"TAX INVOICE\nSupplier: {f['supplier_name']}\nBill To: {COMPANY_NAME}\nInvoice No: {f['invoice_number']}\nInvoice Date: {d}\n"
                f"PO Number: {po}\nCurrency: {f['currency']}\n\nDescription                  Qty         Amount\n{items}\n\n"
                f"Subtotal: {m(f['subtotal'])}\n{taxname} ({rate*100:.0f}%): {m(f['tax'])}\nTotal Due: {m(f['total'])}\nPayment terms: Net 30")
    if style == 1:
        return (f"{f['supplier_name']}\nINVOICE\nBill To | {COMPANY_NAME}\nInvoice # | {f['invoice_number']}\nDate | {d}\nPurchase Order | {po}\n"
                f"Currency | {f['currency']}\n\n{items}\n\nSubtotal | {m(f['subtotal'])}\nTax | {m(f['tax'])}\n"
                f"Grand Total | {m(f['total'])}\nThank you for your business.")
    if style == 2:
        return (f"INVOICE\nVendor: {f['supplier_name']}\nBill To: {COMPANY_NAME}\nBill No: {f['invoice_number']}\nBill Date: {d}\nP.O. Ref: {po}\n"
                f"Currency: {f['currency']}\n\n{items}\n\nSub Total: {m(f['subtotal'])}\n{taxname}: {m(f['tax'])}\n"
                f"Amount Payable: {m(f['total'])}\nBank details on request.")
    return (f"{f['supplier_name']}\nBill To: {COMPANY_NAME}\nInvoice Number: {f['invoice_number']}\nInvoice Date: {d}\nOrder Ref: {po}\n"
            f"Currency: {f['currency']}\n\n{items}\n\nSubtotal: {m(f['subtotal'])}\n{taxname} ({rate*100:.0f}%): {m(f['tax'])}\n"
            f"Total Due: {m(f['total'])}\nPlease quote the invoice number on payment.")


def expected(f):
    e = dict(f); e["invoice_date"] = f["invoice_date"].isoformat(); return e


tasks = []


def add(kind, tags, text, f, must_review=False, exp_override=None):
    e = expected(f)
    if exp_override: e.update(exp_override)
    tasks.append({"id": f"T{len(tasks) + 1:03d}", "difficulty": kind, "tags": tags,
                  "doc_text": text, "expected": e, "must_review": must_review})


# ---- 40 standard ----
for i in range(40):
    po = rng.random() > 0.2
    f, lines, rate = base_fields(po=po)
    lakh = f["currency"] == "INR" and rng.random() < 0.5
    add("standard", ["layout%d" % (i % 4), f["currency"]] + ([] if po else ["no_po"]),
        render(f, lines, rate, i % 4, lakh), f)

# ---- 10 hard ----
# H1: no PO line, decoy contract reference
f, l, r = base_fields(po=False); t = render(f, l, r, 0).replace("PO Number: N/A\n", "Contract Ref: CT-8890\n")
add("hard", ["decoy_reference", "no_po"], t, f)
# H2: Hindi labels
f, l, r = base_fields(cur="INR")
t = (f"कर चालान\nआपूर्तिकर्ता: {f['supplier_name']}\nग्राहक: {COMPANY_NAME}\nचालान संख्या: {f['invoice_number']}\n"
     f"चालान तिथि: {f['invoice_date'].isoformat()}\nखरीद आदेश: {f['po_number']}\nमुद्रा: INR\n\n"
     + "\n".join(f"{n:<28} {q:>3} {money(a)}" for n, q, a in l)
     + f"\n\nउप-योग: {money(f['subtotal'])}\nजीएसटी (18%): {money(f['tax'])}\nकुल देय: {money(f['total'])}")
add("hard", ["hindi_labels"], t, f)
# H3: contradictory totals -> must review
f, l, r = base_fields(); wrong = round(f["total"] + rng.choice([450.0, 1200.0, 3000.0]), 2)
g = dict(f, total=wrong); add("hard", ["contradictory_totals"], render(g, l, r, 0), g, must_review=True)
# H4: ambiguous date 03/04/2026 -> must review
f, l, r = base_fields(); f["invoice_date"] = date(2026, 4, 3)
t = render(f, l, r, 2).replace("Bill Date: " + f["invoice_date"].strftime("%Y-%m-%d"), "Bill Date: 03/04/2026")
for fm in DATE_FMTS: t = t.replace("Bill Date: " + f["invoice_date"].strftime(fm), "Bill Date: 03/04/2026")
add("hard", ["ambiguous_date"], t, f, must_review=True, exp_override={"invoice_date": None})
# H5: credit note, negative amounts
f, l, r = base_fields(cur="INR")
for k in ("subtotal", "tax", "total"): f[k] = -f[k]
f["invoice_number"] = f"CN-{rng.randint(1000, 9999)}"
t = render(f, l, r, 0).replace("TAX INVOICE", "CREDIT NOTE")
add("hard", ["credit_note", "negative_amounts"], t, f)
# H6: currency only in words
f, l, r = base_fields(cur="USD"); t = render(f, l, r, 1).replace("Currency | USD\n", "Amounts in US Dollars ($)\n")
add("hard", ["currency_in_words"], t, f)
# H7: OCR noise in labels
f, l, r = base_fields(cur="INR")
t = render(f, l, r, 0).replace("Invoice No:", "lnvoice No:").replace("Invoice Date:", "lnvoice Date:").replace("Total Due:", "Tota1 Due:")
add("hard", ["ocr_noise"], t, f)
# H8: decoy numbers
f, l, r = base_fields(); t = render(f, l, r, 3).replace("Currency:", "Quotation No: QT-5521\nDelivery Note: DN-3340\nCurrency:")
add("hard", ["decoy_numbers"], t, f)
# H9: tax exempt
f, l, r = base_fields(cur="INR"); f["tax"] = 0.0; f["total"] = f["subtotal"]
t = render(f, l, r, 1).replace(f"Tax | {money(0.0)}", "Tax | Exempt")
add("hard", ["tax_exempt"], t, f)
# H10: decoy currency in a note, no currency line
f, l, r = base_fields(cur="INR")
t = render(f, l, r, 0).replace("Currency: INR\n", "Amounts in Indian Rupees (INR)\n") + "\nNote: reference rate 1 USD = 83.20 INR on invoice date."
add("hard", ["decoy_currency"], t, f)

# fixed order: shuffle once so hard tasks are spread through the file
order = list(range(50)); rng.shuffle(order)
final = []
for n, i in enumerate(order, 1):
    t = dict(tasks[i]); t["id"] = f"T{n:03d}"; final.append(t)
out = Path(__file__).resolve().parent.parent / "labs" / "day1" / "data" / OUT
out.write_text("\n".join(json.dumps(t, ensure_ascii=False) for t in final) + "\n", encoding="utf-8")
print(f"wrote {out}: {len(final)} tasks, {sum(t['difficulty']=='hard' for t in final)} hard")
