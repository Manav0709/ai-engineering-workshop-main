"""Demo: a timeout is not a failure, and the server must check the idempotency key (Day 3 deck, slides 22 to 23).

    python tasks.py demo-idempotency

The refund reaches the bank, but the reply is lost. The client sees a timeout and retries.
Without a key the customer is refunded twice. With a key the server returns the stored result.
"""
from __future__ import annotations

import argparse


class Bank:
    def __init__(self):
        self.refunds: list[tuple[str, int]] = []
        self.saved: dict[str, tuple[tuple[str, int], dict]] = {}

    def refund(self, order_id: str, amount: int, key: str | None = None) -> dict:
        if key is not None and key in self.saved:
            stored_args, stored_result = self.saved[key]
            if stored_args != (order_id, amount):
                raise ValueError("idempotency key reused with different arguments")
            return stored_result
        self.refunds.append((order_id, amount))
        result = {"refund_id": f"R{len(self.refunds)}"}
        if key is not None:
            self.saved[key] = ((order_id, amount), result)
        return result


def first_attempt_times_out(bank: Bank, order_id: str, amount: int, key: str | None) -> None:
    bank.refund(order_id, amount, key=key)              # it happened on the server ...
    raise TimeoutError("no reply from the bank")         # ... but the client never heard back


def run(with_key: bool) -> int:
    bank = Bank()
    key = "run-77:refund:55210001" if with_key else None
    try:
        first_attempt_times_out(bank, "55210001", 4200, key)
    except TimeoutError:
        bank.refund("55210001", 4200, key=key)            # the client retries
    return len(bank.refunds)


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    print("Without an idempotency key: refunds issued =", run(with_key=False), "(customer paid back twice)")
    print("With an idempotency key:    refunds issued =", run(with_key=True), "(the retry returns the stored result)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
