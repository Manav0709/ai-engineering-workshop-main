"""Offline simulator so the whole lab runs with NO API keys.

It is NOT a language model. It parses the synthetic invoices with simple
rules and then injects realistic failure modes (bad date formats, numbers as
words, dropped keys, prose around the JSON, invented PO numbers, wrong totals)
with a probability set by `skill`. 'capable' mocks also handle harder
documents (Hindi labels, OCR noise, ambiguous dates) -- the way a stronger
model would. Use it to rehearse the pipeline; use real models for the result.
"""
from __future__ import annotations

import json
import random
import re
import threading
import time
import zlib
from datetime import datetime

from .providers import Completion, Provider
from .resilience import TransientError

EN = {
    "supplier_name": {"supplier", "vendor", "from"},
    "invoice_number": {"invoice no", "invoice #", "invoice number", "bill no"},
    "invoice_date": {"invoice date", "date", "bill date"},
    "po_number": {"po number", "purchase order", "p.o. ref", "order ref"},
    "currency": {"currency"},
    "subtotal": {"subtotal", "sub total"},
    "tax": {"gst", "vat", "tax", "sales tax", "igst"},
    "total": {"total due", "grand total", "amount payable"},
}
HI = {
    "supplier_name": {"आपूर्तिकर्ता"}, "invoice_number": {"चालान संख्या"},
    "invoice_date": {"चालान तिथि"}, "po_number": {"खरीद आदेश"}, "currency": {"मुद्रा"},
    "subtotal": {"उप-योग"}, "tax": {"जीएसटी"}, "total": {"कुल देय"},
}
CURRENCY_WORDS = [("indian rupee", "INR"), ("us dollar", "USD"), ("euro", "EUR"),
                  ("pound sterling", "GBP"), ("inr", "INR"), ("usd", "USD"),
                  ("eur", "EUR"), ("gbp", "GBP")]
DATE_FORMATS = ["%Y-%m-%d", "%d %b %Y", "%b %d, %Y", "%d %B %Y", "%B %d, %Y"]
NOT_STATED = {"", "n/a", "na", "none", "-", "--", "nil"}


def _fix_ocr(label: str) -> str:
    label = label.replace("1", "l").replace("0", "o")
    return re.sub(r"^ln", "in", label)


def _money(v: str):
    if "exempt" in v.lower():
        return 0.0
    m = re.search(r"-?\d[\d,]*\.?\d*", v)
    return float(m.group(0).replace(",", "")) if m else None


def _date(v: str, capable: bool):
    """returns (iso_or_None, ambiguous_flag)"""
    v = v.strip()
    if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", v):
        if capable:
            return None, True
        d, m, y = v.split("/")
        return f"{y}-{int(m):02d}-{int(d):02d}", False       # silently guesses dd/mm
    for f in DATE_FORMATS:
        try:
            return datetime.strptime(v, f).date().isoformat(), False
        except ValueError:
            pass
    return None, False


def parse_document(text: str, capable: bool) -> dict:
    out = {k: None for k in EN}
    out.update(needs_review=False, review_reason=None)
    alias = {k: set(EN[k]) | (HI[k] if capable else set()) for k in EN}
    seen = set()
    for line in text.splitlines():
        idx = [i for i in (line.find(":"), line.find("|")) if i > 0]
        if not idx:
            continue
        i = min(idx)
        label = re.sub(r"\s*\(.*?\)", "", line[:i].strip().lower())
        if capable:
            label = _fix_ocr(label)
        value = line[i + 1:].strip()
        for field, names in alias.items():
            if label in names and field not in seen:
                seen.add(field)
                if field == "invoice_date":
                    out[field], amb = _date(value, capable)
                    if amb:
                        out["needs_review"], out["review_reason"] = True, "date is ambiguous (dd/mm or mm/dd)"
                elif field in ("subtotal", "tax", "total"):
                    out[field] = _money(value)
                elif field == "po_number":
                    out[field] = None if value.lower() in NOT_STATED else value
                elif field == "currency":
                    out[field] = value.strip().upper()[:3]
                else:
                    out[field] = value
    if out["supplier_name"] is None:
        for line in text.splitlines():
            if line.strip() and line.strip().lower() not in ("tax invoice", "invoice", "credit note"):
                out["supplier_name"] = line.strip() if ":" not in line and "|" not in line else None
                break
    if out["currency"] is None:
        low = text.lower()
        hits = [(low.find(w), c) for w, c in CURRENCY_WORDS if w in low]
        if hits:
            out["currency"] = min(hits)[1]
    if (capable and None not in (out["subtotal"], out["tax"], out["total"])
            and abs(out["subtotal"] + out["tax"] - out["total"]) > 0.01):
        out["needs_review"], out["review_reason"] = True, "subtotal + tax does not equal total"
    return out


CACHE_MIN_TOKENS = 1024   # like the real API: prompts shorter than this are never cached
CACHE_BLOCK = 128         # cached prefixes grow in blocks of 128 tokens


def _text(content) -> str:
    """Message content as text: a string, or the text parts of a list (image parts are skipped)."""
    if isinstance(content, str):
        return content
    return "".join(p.get("text", "") for p in content if isinstance(p, dict))


def simulated_cached_tokens(previous: str, current: str) -> int:
    """Tokens of `current` the simulator serves from cache: the prefix it shares with the previous prompt,
    in whole 128-token blocks, and only when that shared prefix is at least 1,024 tokens (4 characters a token)."""
    n = 0
    for a, b in zip(previous, current):
        if a != b:
            break
        n += 1
    tokens = n // 4
    return 0 if tokens < CACHE_MIN_TOKENS else (tokens // CACHE_BLOCK) * CACHE_BLOCK


class MockProvider(Provider):
    def __init__(self, spec):
        super().__init__(spec)
        m = spec.mock
        self.skill = float(m.get("skill", 0.9))
        self.capable = bool(m.get("capable", True))
        self.latency_ms = float(m.get("latency_ms", 40))
        self.fail_rate = float(m.get("fail_rate", 0.0))
        self._seen: dict[int, int] = {}
        self._lock = threading.Lock()
        self._last_prompt = ""

    def complete(self, messages, timeout=None):
        t0 = time.monotonic()
        user = next((_text(m["content"]) for m in messages if m["role"] == "user"), "")
        is_repair = "failed validation" in _text(messages[-1]["content"]) and messages[-1]["role"] == "user"
        key = zlib.crc32(user.encode("utf-8"))
        with self._lock:
            n = self._seen.get(key, 0) + (0 if is_repair else 1)
            self._seen[key] = n
        rng = random.Random(zlib.crc32(f"{self.name}|{key}|{n}|{is_repair}".encode()))
        time.sleep(self.latency_ms / 1000 * rng.uniform(0.6, 1.4))
        if self.fail_rate and random.random() < self.fail_rate:
            raise TransientError("simulated provider error")

        d = parse_document(user, self.capable)
        text = None
        p_err = 0.15 if is_repair else 1 - self.skill
        if rng.random() < p_err:
            mode = rng.choice(["bad_date", "words_total", "drop_key", "wrong_total",
                               "hallucinate_po", "prose_wrap", "fenced"])
            if mode == "bad_date" and d["invoice_date"]:
                d["invoice_date"] = "03/04/26"
            elif mode == "words_total":
                d["total"] = "eighteen thousand"
            elif mode == "drop_key":
                d.pop("invoice_number", None)
            elif mode == "wrong_total" and d["total"] is not None:
                d["total"] = round(d["total"] + 100, 2)
            elif mode == "hallucinate_po" and d["po_number"] is None:
                d["po_number"] = f"PO-{rng.randint(10000, 99999)}"
            elif mode == "prose_wrap":
                text = "Sure! Here is the JSON you asked for:\n" + json.dumps(d, ensure_ascii=False)
            elif mode == "fenced":
                text = "```json\n" + json.dumps(d, ensure_ascii=False) + "\n```"
        if text is None:
            text = json.dumps(d, ensure_ascii=False)
        prompt = "".join(_text(m["content"]) for m in messages)
        i = len(prompt) // 4
        o = max(1, len(text) // 4)
        with self._lock:
            cached = simulated_cached_tokens(self._last_prompt, prompt)
            self._last_prompt = prompt
        return Completion(text, i, o, time.monotonic() - t0, self.name, self.spec.model,
                          self._cost(i, o, cached), cached_tokens=cached)
