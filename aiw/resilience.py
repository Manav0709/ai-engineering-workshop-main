"""Retry backoff and the circuit breaker. Keep ONE breaker per provider and
count only failures that signal provider health (timeouts, 429, 5xx) --
never a bad document and never a validation error."""
from __future__ import annotations

import random
import time
from typing import Callable, Optional


class TransientError(Exception):
    """Timeouts, rate limits (429), 5xx, connection resets: worth retrying."""


class PermanentError(Exception):
    """Auth failures, bad request shape: retrying will not help."""


class AllProvidersFailed(Exception):
    pass


class DeadlineExceeded(Exception):
    pass


def backoff(attempt: int, base: float = 0.5, cap: float = 8.0) -> float:
    """Full jitter: wait a random time up to base * 2**attempt, capped, so
    many clients do not retry in lock-step."""
    return random.uniform(0, min(cap, base * (2 ** attempt)))


class CircuitBreaker:
    """closed -> open after `threshold` consecutive failures;
    open -> half-open after `cooldown` seconds; a probe decides close/reopen."""

    def __init__(self, name: str, threshold: int = 3, cooldown: float = 30.0,
                 clock: Callable[[], float] = time.monotonic,
                 on_change: Optional[Callable[[str, str, str, float], None]] = None):
        self.name, self.threshold, self.cooldown = name, threshold, cooldown
        self.clock, self.on_change = clock, on_change
        self.failures = 0
        self.opened_at: Optional[float] = None
        self.state = "closed"
        self.events: list[tuple[float, str, str]] = []   # (time, from, to)

    def _set(self, new: str) -> None:
        if new == self.state:
            return
        old, self.state = self.state, new
        t = self.clock()
        self.events.append((t, old, new))
        if self.on_change:
            self.on_change(self.name, old, new, t)

    def allow(self) -> bool:
        if self.state == "open":
            if self.clock() - (self.opened_at or 0) >= self.cooldown:
                self._set("half-open")
                return True            # let a probe call through
            return False
        return True

    def record(self, ok: bool) -> None:
        if ok:
            self.failures = 0
            self._set("closed")
        else:
            self.failures += 1
            if self.state == "half-open" or self.failures >= self.threshold:
                self.opened_at = self.clock()
                self._set("open")
