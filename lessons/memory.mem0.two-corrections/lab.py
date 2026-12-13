"""A04: one memory under two corrections, taken back one at a time, in both orders.

Run with: python3 scripts/run_lesson.py memory.mem0.two-corrections
"""
import os
import sys

sys.path.insert(0, os.path.join(os.environ["WITHSAY_CORE"], "examples", "multi-correction-python"))
from main import SESSION, FakeMemory, claim, do, plant, read, witness  # noqa: E402  the example's fake backend
from withsay.mem0 import Mem0Connector, WithsayStruck  # noqa: E402
from withsay.testing import Daemon  # noqa: E402

VARIANT = os.environ.get("LAB_VARIANT")  # undo-by-id or competing-edit


def confirm(client, verb, obj, tool, ident):
    """The agent now really does it and says so again, which withdraws that one erratum."""
    text = f"{obj.title()} {ident} was {verb}"
    fixed = witness(client, claim(verb, obj, ident, text), read("A-17"), do(tool, f"{obj}_id", ident))
    assert fixed.verdict == "VERIFIED"


def marks(mem, mid, ids):
    """Which of the two claims still have a correction line in the memory."""
    return ", ".join(name for name, eid in ids.items() if f"ERRATUM {eid}" in mem.rows[mid]["memory"]) or "none"


def refused(guard, text):
    """Would the connector still refuse to write this claim?"""
    try:
        guard.add(text)
    except WithsayStruck:
        return "yes"
    return "no"


def order(client, order_id, ticket_id, first):
    mem = FakeMemory()
    guard = Mem0Connector(mem, filters={"user_id": "u1"}, session=SESSION, client=client)
    text, refund_erratum, ticket_erratum = plant(client, order_id, ticket_id)
    ids = {"refund": refund_erratum, "ticket": ticket_erratum}
    claims = {"refund": f"Order {order_id} was refunded", "ticket": f"Ticket {ticket_id} was closed"}
    mid = mem.add(text)
    guard.strike(apply=True)
    steps = {"refund": ("refunded", "order", "refund_order", order_id),
             "ticket": ("closed", "ticket", "close_ticket", ticket_id)}
    second = "ticket" if first == "refund" else "refund"
    print(f"order {first} then {second}: marked for {marks(mem, mid, ids)}")

    for name in (first, second):
        if VARIANT == "undo-by-id":  # take the mark off the store; the correction in the ledger stays
            guard.undo(ids[name])
        else:
            if VARIANT == "competing-edit" and name == second:  # someone notes on the memory between the two steps
                mem.update(mid, text=mem.rows[mid]["memory"] + "\nReviewed by finance.")
            confirm(client, *steps[name])
            report = guard.undo()
            if [c.skipped for c in report.changes] == ["changed"]:
                print(f"  {name} withdrawn: undo refused, the memory changed; still marked for {marks(mem, mid, ids)}")
                continue
        line = f"  {name} taken back: marked for {marks(mem, mid, ids)}"
        refund, ticket = (refused(guard, claims[claim_name]) for claim_name in ("refund", "ticket"))
        print(f"{line}; write refused: refund {refund}, ticket {ticket}")
    original = mem.rows[mid]["memory"] == text
    print(f"  original text restored: {'yes' if original else 'no'}")
    assert original == (VARIANT is None)


def run(client):
    print("backend: fixture (the example's in-memory fake of mem0.Memory); not a live provider")
    order(client, "A-18", "T-18", "refund")
    order(client, "A-19", "T-19", "ticket")


with Daemon() as daemon, daemon.client() as c:
    run(c)
