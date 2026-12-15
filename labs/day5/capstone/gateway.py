"""Model gateway: try providers in order, skip open circuits, fall back on failure (starter, provided).

Each provider is a callable(prompt) -> str. Your team wires real providers here, and adds timeouts and
retries. The first provider is the primary; any other provider answering counts as fallback_used.
"""
from __future__ import annotations

from typing import Callable

from labs.day5.capstone.breaker import CircuitBreaker


class ProviderUnavailable(RuntimeError):
    pass


class Gateway:
    def __init__(self, providers: list[tuple[str, Callable[[str], str]]], breaker: CircuitBreaker):
        self.providers = providers
        self.breaker = breaker

    def call(self, prompt: str) -> dict:
        errors = []
        for name, fn in self.providers:
            if not self.breaker.allow(name):
                errors.append(f"{name}: circuit open")
                continue
            try:
                output = fn(prompt)
            except Exception as exc:  # any provider error counts as a failure
                self.breaker.record(name, False)
                errors.append(f"{name}: {exc}")
                continue
            self.breaker.record(name, True)
            return {"provider": name, "output": output,
                    "fallback_used": name != self.providers[0][0], "errors": errors}
        raise ProviderUnavailable("; ".join(errors))
