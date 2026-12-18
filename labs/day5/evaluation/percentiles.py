"""Latency percentiles for the cost-latency audit (Day 5 deck, slide 16). EXERCISE 2 is yours."""

from math import ceil, isfinite


def percentile(values: list[float], p: float) -> float:
    """Return the nearest-rank percentile; reject empty or invalid inputs."""
    if not values:
        raise ValueError("values must not be empty")
    if not isinstance(p, (int, float)) or not isfinite(p) or not 0 < p <= 100:
        raise ValueError("p must be a finite number in the range (0, 100]")
    if any(not isinstance(value, (int, float)) or not isfinite(value) for value in values):
        raise ValueError("values must contain only finite numbers")

    ordered = sorted(values)
    rank = max(1, ceil((p / 100) * len(ordered)))
    return ordered[rank - 1]
