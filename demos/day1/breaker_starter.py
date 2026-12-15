"""Demo: live-code a circuit breaker against a fake provider (Day 1 deck, slides 16 to 17).
Run it first as is: with no breaker, every request hammers a provider that is down.
Then type the CircuitBreaker class live (finished version: demos/day1/breaker_final.py, and aiw/resilience.py for the real one).
Run:  python tasks.py demo-breaker            (ARGS="--speed 3" for a quicker run)"""
import argparse
import random
import time


class FakeProvider:
    """Healthy, except for an outage between requests 6 and 18, plus 10% random noise."""

    def __init__(self, outage=(6, 18), noise=0.10, seed=7):
        self.outage, self.noise, self.rng, self.calls = outage, noise, random.Random(seed), 0

    def call(self, i):
        self.calls += 1
        if self.outage[0] <= i <= self.outage[1] or self.rng.random() < self.noise:
            raise RuntimeError("503 provider unavailable")
        return "answer from primary"


# ---------------------------------------------------------------- LIVE-CODE HERE
class CircuitBreaker:
    def allow(self):
        return True          # placeholder: always lets the call through

    def record(self, ok):
        pass                 # placeholder: remembers nothing
# ----------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speed", type=float, default=1.0, help="2 = twice as fast")
    ap.add_argument("--requests", type=int, default=30)
    args = ap.parse_args()

    provider, breaker = FakeProvider(), CircuitBreaker()
    for i in range(1, args.requests + 1):
        if not breaker.allow():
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
    print(f"\n{args.requests} requests, {provider.calls} calls made to the provider.")


if __name__ == "__main__":
    main()
