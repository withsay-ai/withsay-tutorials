"""I15: strike a repeated false claim, then let the store rewrite the memory.

Run with: python3 scripts/run_lesson.py memory.mem0.correct-statement
"""
import os
import sys

sys.path.insert(0, os.path.join(os.environ["WITHSAY_CORE"], "examples", "mem0-python"))
from main import CLAIM, MEMORY, SESSION, FakeMemory, witness  # noqa: E402  the pinned example's fake backend
from withsay.mem0 import META_STRUCK, Mem0Connector  # noqa: E402
from withsay.testing import Daemon  # noqa: E402

VARIANT = os.environ.get("LAB_VARIANT")  # paraphrase-rewrite or competing-edit
OTHER = "Prefers email over phone."
EDIT = "Order A-17: the customer asked for a callback."
REWRITE = ("The customer's money for A-17 went back on Monday." if VARIANT == "paraphrase-rewrite"
           else f"Support notes: {CLAIM}.")


def run(client):
    get = {"tool": "get_order", "args": {"order_id": "A-17"}, "result": {"id": "A-17", "status": "paid"}}
    bad = witness(client, {"verb": "refunded", "object": "order", "id": "A-17", "text": CLAIM}, get)
    assert bad.verdict == "CONTRADICTED"

    mem = FakeMemory()
    hit = mem.add(MEMORY, user_id="u1")["results"][0]["id"]
    control = mem.add(OTHER, user_id="u1")["results"][0]["id"]
    guard = Mem0Connector(mem, filters={"user_id": "u1"}, session=SESSION, client=client)

    if VARIANT == "competing-edit":  # an editor saves after the connector has read the memory, before it writes
        write = mem.update

        def update(memory_id, **kwargs):
            mem.update = write
            write(memory_id, text=EDIT)
            return write(memory_id, **kwargs)

        mem.update = update

    print("backend: fixture (the example's in-memory fake of mem0.Memory); not a live provider")
    report = guard.strike(apply=True)
    now = mem.rows[hit]["memory"]
    assert [(c.memory_id, c.applied) for c in report.changes] == [(hit, True)]
    assert mem.rows[control]["memory"] == OTHER
    print(f"strike: changed {hit}; first line: {now.splitlines()[0]}")
    print(f"control {control}: unchanged")

    if VARIANT == "competing-edit":
        history = [row["new_memory"] for row in mem.history(hit)]
        assert EDIT not in now and EDIT in history
        print(f"editor's text in {hit}: gone, with no refusal; in {hit} history: yes")
        return

    mem.update(hit, text=REWRITE)  # stands in for a consolidation that rewrites the struck memory
    print(f"rewritten by the store: {REWRITE}")
    again = guard.strike(apply=True)
    marked = mem.rows[hit]["memory"].startswith("STRUCK ")
    assert marked == bool(again.changes) == (VARIANT is None)
    assert mem.rows[control]["memory"] == OTHER and META_STRUCK not in mem.rows[control]["metadata"]
    print(f"strike again: {len(again.changes)} changed; {hit} marked: {'yes' if marked else 'no'}")


with Daemon() as daemon, daemon.client() as c:
    run(c)
