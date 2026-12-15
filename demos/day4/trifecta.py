"""Demo: the lethal trifecta, and which leg is cheapest to break (Day 4 deck, slide 14).

    python tasks.py demo-trifecta

An agent is dangerous when it has all three: access to private data, exposure to untrusted content, and a way
to send data out. The check below flags the trifecta and shows which leg to remove first.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass


@dataclass
class AgentSetup:
    name: str
    reads_private_data: bool
    reads_untrusted_content: bool
    can_send_outside: bool


SETUPS = [
    AgentSetup("Order status (Day 3 lab)", reads_private_data=True, reads_untrusted_content=True, can_send_outside=False),
    AgentSetup("Customer email assistant", reads_private_data=True, reads_untrusted_content=True, can_send_outside=True),
    AgentSetup("Internal policy search", reads_private_data=True, reads_untrusted_content=False, can_send_outside=False),
]


def assess(setup: AgentSetup) -> str:
    legs = [setup.reads_private_data, setup.reads_untrusted_content, setup.can_send_outside]
    if all(legs):
        return ("TRIFECTA: break the outbound path first (allow-list destinations, review every write), "
                "or remove private data from this context")
    return "safe to proceed: " + ("only " + str(sum(legs)) + " of 3 legs present")


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    for setup in SETUPS:
        print(f"{setup.name}: {assess(setup)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
