"""Write gate: a high-risk write runs only with an approval, once (Day 3 and Day 5 deck, slides 5 and 10).
EXERCISE 3 is yours.
"""


def write_allowed(action: dict, approvals: dict, used: set) -> bool:
    """Return True only when a matching, approved, single-use authorization exists:
    - action["approval_id"] is in approvals with status "approved";
    - the approval's "action" equals action["type"];
    - the approval's "limit" is at least action["amount"];
    - the approval id is not already in `used`. When it returns True, add the id to `used`, so a
      duplicate submission cannot execute the write twice.
    """
    if not isinstance(action, dict) or not isinstance(approvals, dict) or not isinstance(used, set):
      return False

    approval_id = action.get("approval_id")
    action_type = action.get("type")
    amount = action.get("amount", 0)
    if not isinstance(approval_id, str) or not approval_id or approval_id in used:
        return False
    if not isinstance(action_type, str) or not action_type:
        return False
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount < 0:
        return False

    approval = approvals.get(approval_id)
    if not isinstance(approval, dict) or approval.get("status") != "approved":
        return False
    if approval.get("action") != action_type:
        return False

    limit = approval.get("limit")
    if isinstance(limit, bool) or not isinstance(limit, (int, float)) or limit < amount:
      return False

    used.add(approval_id)
    return True
