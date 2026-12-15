"""Tracing: one record per model call or step, saved two ways.

  1. Always, on your laptop:   runs/traces.jsonl   (works offline, never fails)
  2. When keys are set:        your team's Langfuse project (a web page with a trace tree)

If Langfuse cannot be reached, the run carries on and the traces are still in
runs/traces.jsonl: tracing must never break the thing it is watching.

PRIVACY: by default only METADATA goes out (name, model, tokens, cost, latency,
outcome, task id). Prompts and documents are NOT sent unless you set
TRACE_CONTENT=1. The labs use synthetic data only, but build the habit now:
Day 4 redacts and tests exactly this.

Usage
-----
    tracer = Tracer.from_env()
    with tracer.observe("extract", kind="generation", model="gpt-4o-mini", task_id="T001") as obs:
        ...do the work...
        obs.update(in_tokens=812, out_tokens=96, cost_usd=0.0002, outcome="ok")
"""
from __future__ import annotations

import atexit
import json
import os
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from .logging_utils import redact


class Obs:
    """What you hold inside `with tracer.observe(...)`. Call .update(...) to add facts."""

    def __init__(self, name: str, kind: str, model: str | None, meta: dict):
        self.name, self.kind, self.model, self.meta = name, kind, model, dict(meta)
        self.level = "DEFAULT"
        self._content: dict = {}
        self._t0 = time.monotonic()

    def update(self, **facts) -> None:
        self.meta.update(facts)

    def content(self, input=None, output=None) -> None:     # noqa: A002
        """Attach prompt/answer text. Kept only if TRACE_CONTENT=1."""
        if input is not None:
            self._content["input"] = input
        if output is not None:
            self._content["output"] = output


class Tracer:
    def __init__(self, local_path: str | Path | None = "runs/traces.jsonl", langfuse=None,
                 capture_content: bool = False, run_id: str | None = None):
        self.path = Path(local_path) if local_path else None
        self.lf = langfuse
        self.capture_content = capture_content
        self.run_id = run_id or time.strftime("%Y%m%d-%H%M%S")
        self._lock = threading.Lock()
        self._lf_warned = False
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.lf is not None:
            atexit.register(self.close)

    # ---- construction -------------------------------------------------
    @classmethod
    def from_env(cls, local_path: str | Path | None = "runs/traces.jsonl") -> "Tracer":
        """Langfuse is switched on only when its keys and host are all present."""
        capture = os.environ.get("TRACE_CONTENT", "0") == "1"
        pk, sk = os.environ.get("LANGFUSE_PUBLIC_KEY", ""), os.environ.get("LANGFUSE_SECRET_KEY", "")
        host = os.environ.get("LANGFUSE_BASE_URL", "") or os.environ.get("LANGFUSE_HOST", "")
        lf = None
        if pk and sk and host and os.environ.get("TRACING_LANGFUSE", "1") != "0":
            try:
                from langfuse import Langfuse
                lf = Langfuse(public_key=pk, secret_key=sk, base_url=host)
            except Exception as e:                                   # noqa: BLE001
                print(f"[tracing] Langfuse not started ({type(e).__name__}); traces stay in {local_path}",
                      file=sys.stderr)
        return cls(local_path, lf, capture)

    # ---- the one method you use ----------------------------------------
    @contextmanager
    def observe(self, name: str, kind: str = "span", model: str | None = None, **meta):
        obs = Obs(name, kind, model, meta)
        cm, lfobs = self._lf_enter(obs)
        exc = (None, None, None)
        try:
            yield obs
        except BaseException as e:                                   # noqa: BLE001
            obs.level = "ERROR"
            obs.meta.setdefault("outcome", "exception")
            obs.meta["error"] = redact(f"{type(e).__name__}: {e}")[:200]
            exc = sys.exc_info()
            raise
        finally:
            duration = round(time.monotonic() - obs._t0, 4)
            self._write_local(obs, duration)
            self._lf_exit(cm, lfobs, obs, exc)

    # ---- local file ----------------------------------------------------
    def _write_local(self, obs: Obs, duration: float) -> None:
        if not self.path:
            return
        row = {"ts": round(time.time(), 3), "run_id": self.run_id, "name": obs.name, "kind": obs.kind,
               "model": obs.model, "duration_s": duration, "level": obs.level, **obs.meta}
        if self.capture_content and obs._content:
            row["content"] = obs._content
        with self._lock, self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    # ---- Langfuse (every call guarded: it may never break a run) -------
    def _lf_fail(self, what: str, e: Exception) -> None:
        if not self._lf_warned:
            self._lf_warned = True
            print(f"[tracing] Langfuse {what} failed ({type(e).__name__}). Carrying on: "
                  f"traces are still saved in {self.path}", file=sys.stderr)
        self.lf = None

    def _lf_enter(self, obs: Obs):
        if self.lf is None:
            return None, None
        try:
            kw = {"name": obs.name, "as_type": "generation" if obs.kind == "generation" else "span"}
            if obs.model:
                kw["model"] = obs.model
            cm = self.lf.start_as_current_observation(**kw)
            return cm, cm.__enter__()
        except Exception as e:                                       # noqa: BLE001
            self._lf_fail("start", e)
            return None, None

    def _lf_exit(self, cm, lfobs, obs: Obs, exc) -> None:
        if cm is None:
            return
        try:
            m = obs.meta
            update = {"metadata": {k: v for k, v in m.items() if k not in ("in_tokens", "out_tokens", "cost_usd")},
                      "level": obs.level}
            if "in_tokens" in m or "out_tokens" in m:
                update["usage_details"] = {"input": int(m.get("in_tokens", 0)), "output": int(m.get("out_tokens", 0))}
            if "cost_usd" in m:
                update["cost_details"] = {"total": float(m["cost_usd"])}
            if self.capture_content and obs._content:
                update.update(obs._content)
            lfobs.update(**update)
            cm.__exit__(*exc)
        except Exception as e:                                       # noqa: BLE001
            self._lf_fail("send", e)

    def close(self) -> None:
        if self.lf is not None:
            try:
                self.lf.flush()
            except Exception as e:                                   # noqa: BLE001
                self._lf_fail("flush", e)


NULL_TRACER = Tracer(local_path=None)
