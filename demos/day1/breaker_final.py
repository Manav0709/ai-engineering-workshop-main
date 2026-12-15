"""Demo: the finished circuit breaker (Day 1 deck, slides 16 to 17). Self-contained. The gateway's real breaker is in aiw/resilience.py.
Run:  python tasks.py demo-breaker-final       (ARGS="--speed 3" for a quicker run)
Closed: calls flow, failures counted. Open: calls skipped. Half-open: one probe decides."""
import argparse
import random
import time


class FakeProvider:
    def __init__(self, outage=(6, 18), noise=0.10, seed=7):
        self.outage, self.noise, self.rng, self.calls = outage, noise, random.Random(seed), 0

    def call(self, i):
        self.calls += 1
        if self.outage[0] <= i <= self.outage[1] or self.rng.random() < self.noise:
            raise RuntimeError("503 provider unavailable")
        return "answer from primary"


class CircuitBreaker:
    def __init__(self, threshold=3, cooldown=3.0):
        self.threshold, self.cooldown = threshold, cooldown
        self.state, self.failures, self.opened_at = "closed", 0, 0.0

    def allow(self):
        if self.state == "open":
            if time.monotonic() - self.opened_at < self.cooldown:
                return False
            self._to("half-open")              # cool-down over: let one probe through
        return True

    def record(self, ok):
        if ok:
            self.failures = 0
            if self.state == "half-open":
                self._to("closed")             # the probe worked
        else:
            self.failures += 1
            if self.state == "half-open" or self.failures >= self.threshold:
                self.opened_at = time.monotonic()
                self._to("open")

    def _to(self, new):
        print(f"      >>> breaker: {self.state} -> {new}")
        self.state = new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speed", type=float, default=1.0, help="2 = twice as fast")
    ap.add_argument("--requests", type=int, default=30)
    ap.add_argument("--threshold", type=int, default=3)
    ap.add_argument("--cooldown", type=float, default=3.0)
    args = ap.parse_args()

    provider = FakeProvider()
    breaker = CircuitBreaker(args.threshold, args.cooldown / args.speed)
    skipped = 0
    for i in range(1, args.requests + 1):
        if not breaker.allow():
            skipped += 1
            print(f"req {i:02d}  SKIPPED (breaker open) -> fallback answer")
        else:
            try:
                provider.call(i)
                breaker.record(True)
                print(f"req {i:02d}  ok")
            except RuntimeError as e:
                breaker.record(False)
                print(f"req {i:02d}  FAIL  {e}")
        time.sleep(0.35 / args.speed)
    print(f"\n{args.requests} requests: {provider.calls} calls reached the provider, {skipped} were skipped "
          f"while it recovered.")
    print(f"threshold={args.threshold}: too low flaps, too high wastes time.  "
          f"cooldown={args.cooldown}s: too short hammers the provider.")


if __name__ == "__main__":
    main()
