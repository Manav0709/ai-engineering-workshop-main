"""Write gate: a high-risk write runs only with an approval, once (Day 3 and Day 5 deck, slides 5 and 10).
EXERCISE 3 is yours.
"""


def write_allowed(action: dict, approvals: dict, used: set) -> bool:
    """EXERCISE 3: return True only if all of these hold:
    - action["approval_id"] is in approvals with status "approved";
    - the approval's "action" equals action["type"];
    - the approval's "limit" is at least action["amount"];
    - the approval id is not already in `used`. When it returns True, add the id to `used`, so a
      duplicate submission cannot execute the write twice.
    """
    raise NotImplementedError("Exercise 3: implement write_allowed() in labs/day5/capstone/approvals.py")
