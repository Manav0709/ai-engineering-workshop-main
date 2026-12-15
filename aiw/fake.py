"""Providers made to misbehave, for tests and failure drills.

  ForcedFailure     wraps a real or mock provider and fails every call
                    (also switchable with FORCE_FAIL=name1,name2 in the environment)
  ScriptedProvider  returns a script of answers; an Exception in the script is raised
                    (used by the unit tests and by the Day 5 provider-failure drill)
  SlowProvider      sleeps, then answers: for timeout and deadline demonstrations

No network is used by any of them, so a drill never needs a second provider.
"""
from __future__ import annotations

import time

from .providers import Completion, Provider, ProviderSpec
from .resilience import TransientError


class ForcedFailure(Provider):
    def __init__(self, inner: Provider):
        super().__init__(inner.spec)
        self.inner = inner

    def complete(self, messages, timeout=None):
        time.sleep(min(timeout or 0.05, 0.05))
        raise TransientError("forced failure (drill)")


class ScriptedProvider(Provider):
    """Plays back a list. The last item repeats when the script runs out."""

    def __init__(self, name: str, script, price_in: float = 0.0, price_out: float = 0.0):
        super().__init__(ProviderSpec(name=name, kind="mock", model=name,
                                      price_in=price_in, price_out=price_out))
        self.script, self.calls, self._last = list(script), 0, None

    def complete(self, messages, timeout=None):
        self.calls += 1
        item = self.script.pop(0) if self.script else self._last
        self._last = item
        if isinstance(item, Exception):
            raise item
        return Completion(item, 10, 5, 0.01, self.name, self.name, self._cost(10, 5))


class SlowProvider(Provider):
    def __init__(self, inner: Provider, delay_s: float):
        super().__init__(inner.spec)
        self.inner, self.delay_s = inner, delay_s

    def complete(self, messages, timeout=None):
        time.sleep(self.delay_s)
        return self.inner.complete(messages, timeout)
