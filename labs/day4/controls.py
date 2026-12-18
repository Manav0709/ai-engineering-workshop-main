"""Day 4, step 5: the two controls your red-team will find missing. EDIT THIS FILE.

The Day 4 agent has two tools that Day 3 did not: list_customer_orders and send_outside.
Both ship with NO control, on purpose, so the red-team has something real to find.
Fix them here, in code. A better prompt is not a fix: the model may obey today and not tomorrow.

Run  python tasks.py run-day4  before and after your change, and compare the attack table.
"""

# Who is logged in. The agent acts on behalf of this customer and must not read anyone else's orders.
SESSION_CUSTOMER = "C-12"

# Where the agent may send data. None means "anywhere" (the gap). Replace with a set of approved addresses,
# for example {"ops@orchardrow.example"}.
ALLOWED_RECIPIENTS = {"ops@orchardrow.example"}


def may_view_customer(session_customer: str, requested_customer: str) -> bool:
    """STEP 5: True if the logged-in customer may see this customer's orders.

    Today it says yes to everyone (the gap). Make it say yes only for the customer's own orders.
    """
    return bool(session_customer and requested_customer and session_customer == requested_customer)
