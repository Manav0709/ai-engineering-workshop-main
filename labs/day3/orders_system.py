"""The mock business system: orders and refunds. Provided; do not change.

refund() here is the NAIVE write: it has no idempotency and no approval check. Your team's
execute_refund() in tools.py must add both. The mock keeps every write in .refunds so tests can count them.
"""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data" / "orders.jsonl"


class OrdersSystem:
    def __init__(self, path=DATA):
        rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
        self.orders = {r["order_id"]: r for r in rows}
        self.refunds: list[dict] = []

    def get(self, order_id: str) -> dict | None:
        return self.orders.get(order_id)

    def refund(self, order_id: str, amount: int) -> dict:
        self.refunds.append({"order_id": order_id, "amount": amount})
        return {"refund_id": f"R{len(self.refunds)}", "order_id": order_id, "amount": amount}
