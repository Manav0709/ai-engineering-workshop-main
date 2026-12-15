from aiw.resilience import CircuitBreaker, backoff


class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t


def test_backoff_is_bounded_and_jittered():
    vals = [backoff(a, base=0.5, cap=8) for a in range(8) for _ in range(50)]
    assert all(0 <= v <= 8 for v in vals)
    assert len({round(v, 3) for v in vals}) > 10


def test_breaker_closed_open_half_open_closed():
    clk = Clock(); br = CircuitBreaker("p", threshold=3, cooldown=10, clock=clk)
    for _ in range(3):
        assert br.allow(); br.record(False)
    assert br.state == "open" and not br.allow()
    clk.t = 11
    assert br.allow() and br.state == "half-open"
    br.record(True)
    assert br.state == "closed"
    assert [e[2] for e in br.events] == ["open", "half-open", "closed"]


def test_half_open_failure_reopens():
    clk = Clock(); br = CircuitBreaker("p", threshold=2, cooldown=5, clock=clk)
    br.record(False); br.record(False); clk.t = 6; assert br.allow()
    br.record(False)
    assert br.state == "open"
