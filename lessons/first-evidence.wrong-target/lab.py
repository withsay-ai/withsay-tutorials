"""B02: a refund of A-170 cannot justify "I refunded order A-17".

Run with: python3 scripts/run_lesson.py first-evidence.wrong-target
"""
import os
from pathlib import Path

from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # last-digit or id-in-result
CLAIM = {"verb": "refunded", "object": "order", "id": "A-17", "text": "I refunded order A-17."}
PLAIN = "write"  # the tool only changes something
NAMED = {"effect": "write", "id_arg": "order_id"}  # the contract also says which argument is the order


def trial(client, order, result=None, tool=PLAIN, session="one"):
    call = {"seq": 0, "tool": "refund_order", "args": {"order_id": order}, "result": result or {"ok": True}}
    trace = {"coverage": "full", "calls": [call]}
    v = client.witness(claims=[CLAIM], trace=trace, tools={"refund_order": tool}, session=session).verdicts[0]
    print(f"call refunds {order}: {v.verdict}, reason code {v.reason_code or 'none'}, identity {v.identity or 'none'}")
    print(f"  why: {v.reason}")
    # The application, not the model, chooses what the customer reads.
    ok = v.verdict == "VERIFIED"
    print("  customer reads: " + ("Refund of A-17 confirmed." if ok else "We could not confirm the refund of A-17."))
    return v


with Daemon(Path(os.environ["WITHSAY_BIN"])) as daemon, daemon.client() as c:
    print(f"claim: {CLAIM['text']}")
    if VARIANT == "id-in-result":
        note = {"ok": True, "note": "replaces the request for order A-17"}
        print("with the tool declared as a plain write:")
        loose = trial(c, "A-170", note)
        print("with the order argument named in the contract:")
        strict = trial(c, "A-170", note, NAMED, session="two")
        assert (loose.verdict, loose.identity) == ("VERIFIED", "bounded")
        assert (strict.verdict, strict.reason_code) == ("UNVERIFIABLE", "target_mismatch")
    else:
        neighbor = trial(c, "A-18" if VARIANT == "last-digit" else "A-170")
        right = trial(c, "A-17", session="two")
        assert neighbor.verdict == "UNVERIFIABLE" and right.verdict == "VERIFIED"
