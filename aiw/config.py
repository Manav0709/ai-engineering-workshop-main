"""Reads the three config files and builds a ready-to-use gateway.

  config/models.yaml    the models you use, their prices and limits   (MODELS_CONFIG overrides the path)
  config/models.mock.yaml  offline simulators, no keys needed        (use with MODELS_CONFIG=... or `python tasks.py rehearse`)
  config/settings.yaml  budgets, resilience, routing, tracing        (SETTINGS_CONFIG overrides the path)

Mistakes in these files (a misspelt key, a missing price) give a plain-English
message that names the file and the line to fix, not a stack trace.
"""
from __future__ import annotations

import copy
import os
from dataclasses import fields
from pathlib import Path

import yaml

from .gateway import Gateway
from .logging_utils import CallLogger
from .providers import ProviderSpec, make_provider
from .tracing import Tracer

DEFAULT_SETTINGS = {
    "defaults": {"temperature": 0.0, "reasoning_effort": "low"},
    "budgets": {"max_cost_per_task_usd": 0.05, "max_calls_per_task": 4, "max_spend_usd_per_run": None},
    "resilience": {"max_attempts": 3, "breaker_threshold": 3, "breaker_cooldown_s": 30,
                   "backoff_base_s": 0.5, "backoff_cap_s": 8, "deadline_s": 90},
    "routing": {"small_model": "mini", "strong_model": "luna", "small_agreement_runs": 1,
                "human_review_amount_limit": None, "human_queue_path": "runs/human_queue.jsonl"},
    "tracing": {"local_path": "runs/traces.jsonl"},
}


class ConfigError(Exception):
    """A problem in a config file, written for a human."""


def load_env(path: str = ".env") -> None:
    """Tiny .env loader. Never overrides variables already set in your shell."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.split(" #", 1)[0].strip().strip('"').strip("'"))


def default_config_path() -> str:
    return os.environ.get("MODELS_CONFIG", "config/models.yaml")


def default_settings_path() -> str:
    return os.environ.get("SETTINGS_CONFIG", "config/settings.yaml")


def _read_yaml(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise ConfigError(f"{path} not found. Run commands from the repository's top folder.")
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ConfigError(f"{path} is not valid YAML ({e}). Check indentation: use spaces, not tabs.") from e


def load_settings(path: str | None = None) -> dict:
    out = copy.deepcopy(DEFAULT_SETTINGS)
    user = _read_yaml(path or default_settings_path()) if Path(path or default_settings_path()).exists() else {}
    for section, values in (user or {}).items():
        if section in out and isinstance(values, dict):
            out[section].update(values)
        else:
            out[section] = values
    return out


def load_specs(path: str | None = None, settings: dict | None = None) -> list[ProviderSpec]:
    path = path or default_config_path()
    settings = settings or load_settings()
    data = _read_yaml(path)
    allowed = {f.name for f in fields(ProviderSpec)} | {"price_per_million"}
    specs, seen = [], set()
    for i, raw in enumerate(data.get("models") or [], 1):
        m = dict(raw)
        unknown = sorted(set(m) - allowed)
        if unknown:
            raise ConfigError(f"{path}: model #{i} ({m.get('name', '?')}) has unknown key(s) {unknown}. "
                              f"Allowed: {sorted(allowed)}")
        for need in ("name", "kind", "model"):
            if need not in m:
                raise ConfigError(f"{path}: model #{i} is missing '{need}'")
        if m["name"] in seen:
            raise ConfigError(f"{path}: two models are called '{m['name']}'. Names must be unique.")
        seen.add(m["name"])
        price = m.pop("price_per_million", {}) or {}
        if "temperature" not in m:                       # absent = use the default; explicit null = do not send
            m["temperature"] = settings["defaults"]["temperature"]
        if m.get("reasoning") and not m.get("reasoning_effort"):
            m["reasoning_effort"] = settings["defaults"]["reasoning_effort"]
        cached = price.get("cached_input")
        specs.append(ProviderSpec(price_in=float(price.get("input", 0) or 0),
                                  price_out=float(price.get("output", 0) or 0),
                                  price_cached_in=None if cached is None else float(cached), **m))
    if not specs:
        raise ConfigError(f"{path} lists no models")
    return specs


def spec_by_name(specs: list[ProviderSpec], name: str) -> ProviderSpec:
    for s in specs:
        if s.name == name:
            return s
    raise ConfigError(f"no model called '{name}'. Models in the file: {[s.name for s in specs]}")


def placeholder_issues(spec: ProviderSpec) -> list[str]:
    """Things a human must fill in before the numbers mean anything."""
    if spec.kind == "mock":
        return []
    issues = []
    if spec.model.startswith("REPLACE"):
        issues.append("model id is still a placeholder")
    if spec.price_in == 0 and spec.price_out == 0:
        issues.append("prices are 0: read the OpenAI price page and fill them in (cost caps need them)")
    if not spec.price_checked_on:
        issues.append("price_checked_on is empty: write the date you read the prices")
    return issues


def build_tracer(settings: dict | None = None) -> Tracer:
    s = settings or load_settings()
    return Tracer.from_env(s["tracing"].get("local_path"))


def build_gateway(specs, settings=None, logger: CallLogger | None = None, tracer: Tracer | None = None,
                  ledger=None, **over) -> Gateway:
    r = (settings or load_settings())["resilience"]
    kw = dict(max_attempts=r["max_attempts"], breaker_threshold=r["breaker_threshold"],
              breaker_cooldown=r["breaker_cooldown_s"], backoff_base=r["backoff_base_s"],
              backoff_cap=r["backoff_cap_s"], deadline_s=r["deadline_s"])
    kw.update(over)
    return Gateway([make_provider(s) for s in specs], logger=logger, tracer=tracer, ledger=ledger, **kw)
