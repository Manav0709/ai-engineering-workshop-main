"""Circuit breaker for model providers (Day 1 and Day 5 deck, slide 4). EXERCISE 1 is yours.

A provider that fails repeatedly is taken out of rotation for a while, so the system fails over fast
instead of waiting on a dead service.
"""


class CircuitBreaker:
    def __init__(self, threshold: int = 3):
        self.threshold = threshold
        self.failures: dict[str, int] = {}

    def allow(self, name: str) -> bool:
        """EXERCISE 1: False once `threshold` consecutive failures have been recorded for `name`."""
        raise NotImplementedError("Exercise 1: implement CircuitBreaker.allow() in labs/day5/capstone/breaker.py")

    def record(self, name: str, ok: bool) -> None:
        """EXERCISE 1: a success resets the count for `name`; a failure adds one."""
        raise NotImplementedError("Exercise 1: implement CircuitBreaker.record() in labs/day5/capstone/breaker.py")
