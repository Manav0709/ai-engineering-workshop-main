"""Demo: the defence schedule, 4:15 to 5:33 PM (Day 5 deck, slides 17 and 18).

    python tasks.py demo-defence-clock                 two rooms, six teams each
    python tasks.py demo-defence-clock ARGS="--teams 15"   what more teams would need

Each team gets 12 minutes: 5 for the demo and architecture, 3 for one live drill the assessor names,
4 for the three fixed questions. Then one minute to change over. Two rooms run in parallel, one
assessor each, and both rooms use the same questions, drill rule and rubric anchors. The business case
is scored from the one-page evidence summary handed in by 4:00 PM.
"""
from __future__ import annotations

import argparse
import math

SEGMENTS = [
    ("Demo and architecture", 5),
    ("Live drill (assessor names it)", 3),
    ("Three fixed questions", 4),
]
SLOT_MINUTES = sum(minutes for _, minutes in SEGMENTS)
CHANGEOVER = 1
ROOMS = 2
START, END = "16:15", "17:35"


def clock(minutes_from_midnight: int) -> str:
    h, m = divmod(minutes_from_midnight, 60)
    suffix = "AM" if h < 12 else "PM"
    h12 = h if 1 <= h <= 12 else (h - 12 if h > 12 else 12)
    return f"{h12}:{m:02d} {suffix}"


def _minutes(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def room_schedule(start: str = START, slots: int = 6) -> list[tuple[str, str]]:
    t = _minutes(start)
    out = []
    for _ in range(slots):
        out.append((clock(t), clock(t + SLOT_MINUTES)))
        t += SLOT_MINUTES + CHANGEOVER
    return out


def slots_that_fit(start: str = START, end: str = END) -> int:
    return (_minutes(end) - _minutes(start) + CHANGEOVER) // (SLOT_MINUTES + CHANGEOVER)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--teams", type=int, default=12)
    a = ap.parse_args(argv)
    print("Segments per team:")
    for name, minutes in SEGMENTS:
        print(f"  {name:<34}{minutes} min")
    print(f"  {'Total':<34}{SLOT_MINUTES} min, then {CHANGEOVER} min to change over")
    print()
    per_room = math.ceil(a.teams / ROOMS)
    fit = slots_that_fit()
    print(f"{a.teams} teams in {ROOMS} rooms, one assessor each: {per_room} slots per room ({fit} fit before 5:35 PM)")
    for i, (begin, end) in enumerate(room_schedule(slots=per_room), start=1):
        print(f"  Slot {i}: {begin} to {end}")
    if per_room > fit:
        print("  Too many slots: start the first one at 4:02 PM during tea, or add a slot per room at 3:20 PM.")
    print()
    print("Assessors calibrate together at 2:15 PM; they check threshold scores 5:35 to 5:45 PM.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
