"""Resumable workflow (deck slides 20 and 23). EXERCISE 4 is yours.

A workflow is a list of named steps. After each step, record it in a state file. On a restart, skip the
steps already recorded. Each side effect must run once, even across a crash.
"""
import json
from pathlib import Path


def run_resumable(steps: list[tuple[str, callable]], state_path: Path) -> list[str]:
    """EXERCISE 4: run the named steps in order, resuming from state_path.

    - Read state_path if it exists (it holds {"done": [step names]}); otherwise start with nothing done.
    - For each step not yet done: call its function, then write the updated state to state_path
      BEFORE moving on, so a crash after the call never repeats it.
    - Return the names of the steps that ran in this call.
    """
    raise NotImplementedError("Exercise 4: implement run_resumable()")


def read_state(state_path: Path) -> dict:
    """Given: the state file, or an empty state."""
    return json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"done": []}
