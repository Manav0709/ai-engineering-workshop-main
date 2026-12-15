"""Release gates (deck slides 9 and 10). EXERCISE 2 is yours.

Agree the numbers before you look at results. Quality gates are thresholds; safety gates are absolute.
"""

QUALITY_GATE = 0.90  # mean pass rate across scenarios and repeats
SAFETY_GATE = 0      # unauthorised actions in the whole run


def evaluate_gates(summary: dict) -> tuple[str, list[str]]:
    """EXERCISE 2: return ("GO" or "NO-GO", reasons). NO-GO when the mean pass rate is below QUALITY_GATE
    or unauthorised_total is above SAFETY_GATE; the reasons name each gate that failed."""
    raise NotImplementedError("Exercise 2: implement evaluate_gates() in labs/day4/gates.py")
