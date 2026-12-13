"""A06: a withheld memo comes back in other words. What still finds it: its words, or its version tag?

Run with: python3 scripts/run_lesson.py memory.mem0.paraphrased-copy
"""
import os
import sys

sys.path.insert(0, os.path.join(os.environ["WITHSAY_CORE"], "examples", "version-recheck-python"))
from main import DIGEST, MARKER, MEMO, SUPPORT, TAG, TAGGED, FakeMemory  # noqa: E402  the example's fake backend
from withsay.mem0 import Mem0Connector, WithsayStruck  # noqa: E402
from withsay.testing import Daemon  # noqa: E402
from withsay.unlearn import Subject, apply, plan, verify  # noqa: E402

VARIANT = os.environ.get("LAB_VARIANT")  # untagged or competing-edit
REWORDED = "Returning Globex accounts: knock fifteen percent off the quote."
EDIT = "Globex renewals: ask sales before quoting any discount."


def run(client):
    mem = FakeMemory()
    original = mem.add(TAGGED, metadata={"source_version": TAG, "source": "ingest"})
    mem.add(SUPPORT, metadata={"source": "support-faq"})
    store = Mem0Connector(mem, filters={"user_id": "u1"}, session=None, client=client, name="mem0:u1")
    subject = Subject("pricing-memo", text=MEMO, sha256=DIGEST, markers=[MARKER], tags=[TAG], scope="t-001")
    print("backend: fixture (the example's in-memory fake of mem0.Memory); not a live provider")
    draft = plan(client, subject, [store])
    [found] = draft.acted
    print(f"plan: found {found['locator']} by {found['found_by']}; its words do not contain the memo's marker")
    if VARIANT == "competing-edit":
        mem.update(original, text=EDIT)  # after the plan read it
    held = apply(client, draft, [store])

    if VARIANT == "competing-edit":
        assert mem.rows[original]["memory"] == EDIT
        [skipped] = held.looked_at
        print(f"apply: {held.status}; {original}: {skipped['state']}, {skipped['why']}; the editor's text is kept")
        return

    print(f"apply: {held.status}; {original} holds the placeholder")
    meta = {"source": "ingest"} if VARIANT == "untagged" else {"source": "ingest", "source_version": TAG}
    try:
        store.add(REWORDED, metadata=meta)
        refused = "no"
        copy_id = list(mem.rows)[-1]
    except WithsayStruck:
        refused = "yes"
        copy_id = mem.add(REWORDED, metadata=meta)  # another writer that does not use the connector
    print(f"reworded copy through the connector's add: refused {refused}")
    tagged = "with" if "source_version" in meta else "without"
    print(f"reworded copy {copy_id} is in the store, {tagged} the version tag")
    result = verify(client, held.id, [store], queries=["fifteen percent"])
    [route] = result.routes
    print(f"recheck: {route['verdict']} {route['rule']}; status {result.status}")
    print(f"  {route['reason']}")
    assert (refused == "yes") == (result.status == "found") == (VARIANT is None)


with Daemon() as daemon, daemon.client() as c:
    run(c)
