"""Cascade routing: small model first, escalate to the strong model, and send
anything still doubtful to a person.

TODO(lab): the rules below are a sensible default. Your team owns the final
policy. Decide thresholds from your Step 4 failure types, WRITE THEM DOWN in
labs/day1/docs/routing_policy.md, then run once. Do not keep nudging them to
flatter the number on the same tasks you report.

Which models play "small" and "strong" is set in config/settings.yaml -> routing.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

from aiw.gateway import Gateway
from aiw.structured import Outcome

from .extract import extract, make_budget


class Router:
    def __init__(self, small: Gateway, strong: Gateway, system_prompt: str, cfg: dict,
                 prompt_version: str | None = None, budgets: dict | None = None):
        self.small, self.strong, self.prompt = small, strong, system_prompt
        self.cfg, self.prompt_version, self.budgets = cfg, prompt_version, budgets
        self.queue = Path(cfg.get("human_queue_path") or "runs/human_queue.jsonl")
        self.queue.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _accept(self, o: Outcome) -> bool:
        return o.record is not None and not o.record.needs_review

    def _over_limit(self, o: Outcome) -> bool:
        limit = self.cfg.get("human_review_amount_limit")
        return bool(limit) and o.record is not None and o.record.total is not None \
            and abs(o.record.total) > float(limit)

    def route(self, doc_text: str, task_id: str | None = None) -> Outcome:
        total = Outcome()
        reasons: list[str] = []
        budget = make_budget(self.budgets)            # ONE cap for the whole task, small + strong together

        def add(o: Outcome):
            total.attempts += o.attempts
            total.in_tokens += o.in_tokens
            total.out_tokens += o.out_tokens
            total.reasoning_tokens += o.reasoning_tokens
            total.cost_usd += o.cost_usd
            total.latency_s += o.latency_s

        # 1. small model (optionally twice: disagreement means escalate)
        n = int(self.cfg.get("small_agreement_runs", 1))
        smalls = [extract(doc_text, self.small, self.prompt, task_id=task_id,
                          prompt_version=self.prompt_version, budget=budget) for _ in range(n)]
        for s in smalls:
            add(s)
        total.first_pass = smalls[0].first_pass
        chosen = None
        if all(self._accept(s) for s in smalls):
            if n > 1 and any(s.record.model_dump() != smalls[0].record.model_dump() for s in smalls):
                reasons.append("small_runs_disagree")
            else:
                chosen, total.route = smalls[0], "small"
        else:
            reasons.append(smalls[0].reason or "small_flagged_review")

        # 2. strong model
        if chosen is None:
            if budget is not None and budget.exhausted() == "cost_cap_exceeded":
                reasons.append("cost_cap_exceeded")           # no money left to escalate: a person decides
            else:
                st = extract(doc_text, self.strong, self.prompt, task_id=task_id,
                             prompt_version=self.prompt_version, budget=budget)
                add(st)
                if self._accept(st):
                    chosen, total.route = st, "strong"
                else:
                    reasons.append(st.reason or "strong_flagged_review")

        # 3. policy-sensitive amounts go to a person whatever the model says
        if chosen is not None and self._over_limit(chosen):
            reasons.append("amount_above_limit")
            chosen = None

        if chosen is None:
            total.route, total.record = "human", None
            total.reason = ";".join(reasons)
            with self._lock, self.queue.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"task_id": task_id, "reasons": reasons}) + "\n")
        else:
            total.record = chosen.record
        total.reasons = reasons
        return total
