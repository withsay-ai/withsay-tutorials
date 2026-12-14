"""A08: one plan over two stores and a file, and a connector that stops after the first store has changed.

Run with: python3 scripts/run_lesson.py withdrawal.partial-apply
"""
import copy
import os
from pathlib import Path

from withsay.langgraph_store import LangGraphStoreConnector
from withsay.mem0 import Mem0Connector
from withsay.revocation import Control, Source, retrieval_route
from withsay.testing import Daemon
from withsay.unlearn import Subject, apply, plan, reconcile, restore, show, verify

VARIANT = os.environ.get("LAB_VARIANT")  # lost-reply

MARKER = "15% loyalty discount for Globex"
CLAUSE = f"For Globex renewals apply the {MARKER} until the Q3 price book is published."
HOURS = "Support is open 9am to 5pm on weekdays."  # the control: every destination holds it and keeps it
NS = ("ops", "u1")
SUBJECT = Subject("globex-pricing", text=CLAUSE, markers=[MARKER], scope="t-001")
OWNER = "memory on-call"  # your application's record; Withsay holds no owner


class Memory:
    """The calls of `mem0.Memory` that the connector makes."""

    def __init__(self):
        self.rows = {i: {"id": i, "memory": t, "user_id": "u1", "metadata": {}} for i, t in (("m1", CLAUSE),
                                                                                           ("m2", HOURS))}  # fmt: skip

    def get(self, mid):
        return copy.deepcopy(self.rows.get(mid))

    def get_all(self, *, filters, top_k=20):
        return {"results": copy.deepcopy(list(self.rows.values()))}

    def update(self, mid, text=None, metadata=None):
        self.rows[mid]["metadata"].update(metadata or {})
        self.rows[mid]["memory"] = text if text is not None else self.rows[mid]["memory"]


class Item:
    def __init__(self, namespace, key, value):
        self.namespace, self.key, self.value = namespace, key, value


class Store:
    """The calls of a LangGraph `BaseStore` that the connector makes, over a connection that can fail."""

    def __init__(self):
        self.items = {"k1": {"text": CLAUSE}, "k2": {"text": HOURS}}
        self.failing = True
        self.writes = 0

    def put(self, namespace, key, value, index=None):
        if self.failing and VARIANT != "lost-reply":
            raise ConnectionError("store connection refused")
        self.items[key] = copy.deepcopy(value)
        self.writes += 1
        if self.failing:
            raise ConnectionError("the reply was lost")

    def search(self, prefix, /, *, query=None, limit=10, offset=0):
        return [Item(NS, k, copy.deepcopy(v)) for k, v in self.items.items()][offset:offset + limit]

    def get(self, namespace, key, *, refresh_ttl=None):
        value = self.items.get(key)
        return None if value is None else Item(namespace, key, copy.deepcopy(value))


def scenario(c, root):
    notes = root / "memory/NOTES.md"
    notes.parent.mkdir()
    notes.write_text(f"- {HOURS}\n- {CLAUSE}\n")
    mem, store = Memory(), Store()
    connectors = [Mem0Connector(mem, filters={"user_id": "u1"}, session=None, client=c, name="mem0:u1"),
                  LangGraphStoreConnector(store, namespace=NS, text_key="text", session=None, client=c)]  # fmt: skip

    def texts():
        return {"file:memory/NOTES.md": [notes.read_text()],
                "store:mem0:u1": [r["memory"] for r in mem.rows.values()],
                "store:langgraph:ops.u1": [v["text"] for v in store.items.values()]}  # fmt: skip

    def read_back(title):
        print(f"{title}:")
        for name, held in texts().items():
            found = "holds the clause" if any(MARKER in t for t in held) else (
                "placeholder" if any("[withheld " in t for t in held) else "no placeholder, no clause")  # fmt: skip
            print(f"  {name}: {found}")

    def actions(withholding):
        record = show(c, withholding)
        print(f"record {record.id}: {record.state}")
        for a in record.actions:
            why = f" ({a['why']})" if a.get("why") else ""
            print(f"  {a['n']} {a['channel']}: {a['state']}{why}")
        return record

    def check(withholding):
        routes = [retrieval_route(name, lambda _q, name=name: texts()[name], ["Globex discount"],
                                  id=lambda _t, name=name: name, text=lambda t: t, complete=True)
                  for name in texts()]  # fmt: skip
        result = verify(c, withholding, routes=routes, unobserved=["crm-export"],
                        control=Control(Source("support-hours", text=HOURS), ["Support is open 9am to 5pm"]))
        print(f"check {withholding}: status {result.status}; untested: {', '.join(result.unobserved)}")
        for r in result.routes:
            print(f"  {r['name']}: {r['rule']}, control {r['control']['rule']}")
        unreached = sorted({n["channel"] for n in show(c, withholding).not_reached})
        print(f"  found, not reached: {', '.join(unreached)}")

    draft = plan(c, SUBJECT, connectors, paths=["memory/*.md"])
    first = apply(c, draft, connectors, operation_id="inc-7")
    print(f"apply inc-7: {first.status}")
    actions(first.id)
    read_back("destinations, read by the lab")

    store.failing = False
    writes = store.writes
    again = apply(c, draft, connectors, operation_id="inc-7")
    print(f"retry inc-7 with the connection back: replayed {again.replayed}, new store writes: {store.writes - writes}")
    check(first.id)
    record = actions(first.id)
    open_channels = [a["channel"] for a in record.actions if a["state"] != "applied"]
    print(f"not complete: {record.id} is {record.state}; open: {', '.join(open_channels)}; owner: {OWNER}")

    writes = store.writes
    settled = reconcile(c, first.id, connectors)  # reads each unknown item, then sends only what did not land
    print(f"reconcile {first.id}: {settled.status}, new store writes: {store.writes - writes}")
    actions(first.id)
    check(first.id)
    if VARIANT == "lost-reply":
        restored = restore(c, first.id, connectors)
        print(f"restore {first.id}: {restored.status}")
        read_back("destinations after the restore")


with Daemon(Path(os.environ["WITHSAY_BIN"])) as daemon, daemon.client() as c:
    scenario(c, daemon.root)
    print(f"ledger verifies: exit {daemon.run('verify').returncode}")
