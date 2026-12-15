"""Day 1 Step 10: prompt caching. The run test is offline and free; the exercise test FAILS until Exercise 2 is done."""
import pytest

from aiw.mock import simulated_cached_tokens
from labs.day1 import caching


def test_simulator_caches_only_a_long_shared_prefix():
    long = "x" * 8000                                       # about 2,000 tokens
    assert simulated_cached_tokens("", long) == 0           # first call: nothing cached
    assert simulated_cached_tokens(long + "a", long + "b") == 1920   # 2,000 tokens, in 128-token blocks
    assert simulated_cached_tokens("y" * 3000, "y" * 3000) == 0      # 750 tokens: below the 1,024 minimum


def test_stable_prefix_first_is_cached_and_invoice_first_is_not():
    rows, spec = caching.run("mini", mock=True)
    a = [r for r in rows if r["order"] == "A"]
    b = [r for r in rows if r["order"] == "B"]
    assert a[0]["cached"] == 0 and all(r["cached"] > 0 for r in a[1:])
    assert all(r["cached"] == 0 for r in b)
    assert sum(r["cost"] for r in a) < sum(r["cost"] for r in b)


@pytest.mark.exercise
def test_cache_saving():
    # 2,000 input tokens, 1,536 cached; 0.15 full and 0.075 cached per million: saves 1,536 x 0.075 / 1e6
    assert caching.cache_saving(2000, 1536, 0.15, 0.075) == pytest.approx(0.0001152)
    assert caching.cache_saving(2000, 0, 0.15, 0.075) == 0
    assert caching.cache_saving(1000, 5000, 1.0, 0.5) == pytest.approx(0.0005)   # capped at in_tokens
    assert caching.cache_saving(1000, 500, 1.0, 1.0) == 0                          # no discount, no saving
