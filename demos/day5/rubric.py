"""Demo: the 100-point rubric and its anchors (Day 5 deck, slide 19).

    python tasks.py demo-rubric

One assessor scores each team, so every score is read against the same written anchors in both rooms:
Strong is about 80 to 100% of a criterion's points, Adequate about 55 to 79%, Developing below that.
Scores within three points of the 70 and 85 thresholds, and any release-rule fail, are checked by the
other assessor from the recording at 5:35 PM.
"""
from __future__ import annotations

import argparse

RUBRIC = [
    ("Business value and problem selection", 15),
    ("Architecture and engineering quality", 15),
    ("Agent and tool reliability", 15),
    ("Evaluation evidence", 15),
    ("Security and governance", 15),
    ("Retrieval and grounding quality", 10),
    ("Observability and operations", 10),
    ("Communication and role impact", 5),
]
THRESHOLDS = (70, 85)
CHECK_WITHIN = 3

SAMPLE = {
    "Business value and problem selection": 12, "Architecture and engineering quality": 11,
    "Agent and tool reliability": 11, "Evaluation evidence": 10, "Security and governance": 9,
    "Retrieval and grounding quality": 7, "Observability and operations": 6,
    "Communication and role impact": 4,
}


def total_points() -> int:
    return sum(points for _, points in RUBRIC)


def floors(points: int) -> tuple[int, int]:
    """Lowest Strong and lowest Adequate score, as printed in the Kit 2 anchors (80% and 55%, rounded)."""
    return int(points * 0.8 + 0.5), int(points * 0.55 + 0.5)


def band(score: int, points: int) -> str:
    strong, adequate = floors(points)
    return "Strong" if score >= strong else "Adequate" if score >= adequate else "Developing"


def anchor_ranges(points: int) -> dict[str, str]:
    strong, adequate = floors(points)
    mid = f"{adequate} to {strong - 1}" if strong - 1 > adequate else str(adequate)
    return {"Strong": f"{strong} to {points}", "Adequate": mid, "Developing": f"0 to {adequate - 1}"}


def needs_second_look(total: int, release_rule_met: bool = True) -> bool:
    return (not release_rule_met) or any(abs(total - t) <= CHECK_WITHIN for t in THRESHOLDS)


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    assert total_points() == 100, "the rubric must total 100 points"
    print(f"{'Criterion':<40}{'Pts':>4}   Strong / Adequate / Developing")
    for name, points in RUBRIC:
        r = anchor_ranges(points)
        print(f"{name:<40}{points:>4}   {r['Strong']} / {r['Adequate']} / {r['Developing']}")
    print(f"{'Total':<40}{total_points():>4}")
    print()
    total = sum(SAMPLE.values())
    print(f"Sample team: {total} of 100")
    for name, points in RUBRIC:
        print(f"  {name:<40}{SAMPLE[name]:>3}  {band(SAMPLE[name], points)}")
    flag = "yes: the other assessor reviews the recording at 5:35 PM" if needs_second_look(total) else "no"
    print(f"Within {CHECK_WITHIN} points of 70 or 85? {flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
