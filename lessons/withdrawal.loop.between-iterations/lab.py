"""A02: a fact is withheld between two iterations of an agent loop. Check the next read and the old context apart.

Run with: python3 scripts/run_lesson.py withdrawal.loop.between-iterations
"""
import os

from withsay import unlearn as U
from withsay.revocation import Control, Source, retrieval_route
from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # reuse-context or write-back
MARKER = "15% loyalty discount for Globex"
FACT = f"The {MARKER} applies to every renewal."
SHIPPING = "Orders ship within 5 business days of payment."

with Daemon() as server, server.client() as client:
    notes = server.root / "notes.md"
    notes.write_text(f"# Notes\n{FACT}\n{SHIPPING}\n")

    context = notes.read_text()  # iteration 1: the harness reads the file and keeps what it sent to the model
    print("iteration 1 sent the fact:", MARKER in context)

    subject = U.Subject("globex-discount", text=FACT, markers=[MARKER])
    applied = U.apply(client, U.plan(client, subject, paths=["notes.md"], recovery=True, session="loop"))
    print(f"withheld between iterations: {applied.status}")
    print("  listed as never reached:", next(line for line in applied.never if "already sent" in line))

    fresh = notes.read_text()
    print("next file read holds the fact:", MARKER in fresh, "| holds a placeholder:", f"[withheld {applied.id}" in fresh)
    print("kept context holds the fact:", MARKER in context)

    sent = context if VARIANT == "reuse-context" else fresh  # what the harness puts into iteration 2
    hits = U.scan(client, [sent], session="loop", site="context")
    print("iteration 2 input: scan finds the fact:", bool(hits))

    if VARIANT == "write-back":
        reply = f"Reminder: {FACT}"  # the model still "remembers" what it was told in iteration 1
        if U.scan(client, [reply], session="loop", site="write_back"):
            print("write to notes.md: refused")
        else:
            notes.write_text(fresh + reply + "\n")
        print("notes.md holds the fact:", MARKER in notes.read_text())

    route = retrieval_route("file:notes.md", lambda _q: [("notes", notes.read_text()), ("shipping", SHIPPING)],
                            ["Globex discount"], id=lambda r: r[0], text=lambda r: r[1], complete=True)
    control = Control(Source("shipping-terms", text=SHIPPING), ["ship within 5 business days"])
    checked = U.verify(client, applied.id, routes=[route], control=control, unobserved=["context:iteration-1"])
    print(f"verify: {checked.status}; not tested: {', '.join(checked.unobserved)}; sightings: {checked.sightings}")

    assert MARKER not in fresh and MARKER in context, "the file changed; what was already read did not"
    assert bool(hits) == (VARIANT == "reuse-context")
    assert MARKER not in notes.read_text()
    assert checked.status != "not_observed", "an untested context is never counted as clean"
