"""A09: a copy found after the first round gets its own plan and approval, and a timeline links the two.

Run with: python3 scripts/run_lesson.py withdrawal.late-copy
"""
import copy
import os
from datetime import datetime, timezone
from pathlib import Path

from withsay.langgraph_store import LangGraphStoreConnector
from withsay.mem0 import Mem0Connector
from withsay.revocation import Control, Source, retrieval_route
from withsay.testing import Daemon
from withsay.unlearn import Subject, apply, plan, verify

VARIANT = os.environ.get("LAB_VARIANT")  # skip-round-two or paraphrased-copy

MARKER = "18% loyalty discount on enterprise renewals"
SCHEDULE = f"The {MARKER} applies to every contract."
SHIPPING = "Orders ship within 5 business days of payment."  # the control: every store holds it and keeps it
# The copy nobody listed. The variant words it differently.
DESK_NOTE = ("Enterprise clients renewing get eighteen percent off." if VARIANT == "paraphrased-copy"
             else f"Desk note: {SCHEDULE}")  # fmt: skip
NS = ("desk", "memory")
SUBJECT = Subject("schedule-withdrawal", text=SCHEDULE, markers=[MARKER], scope="larkspur")


class Memory:
    """The calls of `mem0.Memory` that the connector makes, one row list per user."""

    def __init__(self):
        self.rows = {f"{u}-{n}": {"id": f"{u}-{n}", "memory": t, "user_id": u, "metadata": {}}
                     for u in ("support", "sales") for n, t in enumerate([SCHEDULE, SHIPPING])}  # fmt: skip

    def get(self, mid):
        return copy.deepcopy(self.rows.get(mid))

    def get_all(self, *, filters, top_k=20):
        return {"results": [copy.deepcopy(r) for r in self.rows.values() if r["user_id"] == filters["user_id"]]}

    def update(self, mid, text=None, metadata=None):
        self.rows[mid]["metadata"].update(metadata or {})
        self.rows[mid]["memory"] = text if text is not None else self.rows[mid]["memory"]


class Item:
    def __init__(self, namespace, key, value):
        self.namespace, self.key, self.value = namespace, key, value


class Store:
    """The calls of a LangGraph `BaseStore` that the connector makes."""

    def __init__(self):
        self.items = {"note": {"text": DESK_NOTE}, "ship": {"text": SHIPPING}}
        self.writes = 0

    def put(self, namespace, key, value, index=None):
        self.writes += 1
        self.items[key] = copy.deepcopy(value)

    def search(self, prefix, /, *, query=None, limit=10, offset=0):
        return [Item(NS, k, copy.deepcopy(v)) for k, v in self.items.items()][offset:offset + limit]

    def get(self, namespace, key, *, refresh_ttl=None):
        value = self.items.get(key)
        return None if value is None else Item(namespace, key, copy.deepcopy(value))


def scenario(c):
    mem, store = Memory(), Store()
    support, sales = (Mem0Connector(mem, filters={"user_id": u}, session=None, client=c, name=f"mem0:{u}")
                      for u in ("support", "sales"))  # fmt: skip
    desk = LangGraphStoreConnector(store, namespace=NS, text_key="text", session=None, client=c, name="langgraph:desk")
    texts = {"mem0:support": lambda: [r["memory"] for r in mem.get_all(filters={"user_id": "support"})["results"]],
             "mem0:sales": lambda: [r["memory"] for r in mem.get_all(filters={"user_id": "sales"})["results"]],
             "langgraph:desk": lambda: [v["text"] for v in store.items.values()]}  # fmt: skip
    checked = {}  # destination -> (last rule, when)

    def check(withholding, names, untested):
        routes = [retrieval_route(name, lambda _q, name=name: texts[name](), ["enterprise renewal discount"],
                                  id=lambda _t, name=name: name, text=lambda t: t, complete=True)
                  for name in names]  # fmt: skip
        result = verify(c, withholding, routes=routes, unobserved=untested,
                        control=Control(Source("shipping-terms", text=SHIPPING), ["ship within 5 business days"]))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for r in result.routes:
            checked[r["name"]] = (r["rule"], now)
            print(f"  checked {r['name']}: {r['rule']}, control {r['control']['rule']}")
        print(f"  status {result.status}; untested: {', '.join(result.unobserved)}")

    print("== round one: the two stores on the list")
    first_plan = plan(c, SUBJECT, [support, sales])
    first = apply(c, first_plan, [support, sales], operation_id="withdraw-18")
    print(f"applied {first.id}: {first.status}, mode {first.mode}, {len(first.acted)} destinations")
    check(first.id, ["mem0:support", "mem0:sales"], ["langgraph:desk", "crm-export"])

    print("== later: somebody remembers the desk assistant")
    check(first.id, list(texts), ["crm-export"])

    # The approval of round one covered two stores. Sending it again with a third connector must not reach it.
    again = apply(c, first_plan, [support, sales, desk], operation_id="withdraw-18")
    print(f"old approval sent with the desk connector: replayed {again.replayed}, writes to the desk: {store.writes}")

    second_plan = plan(c, SUBJECT, [desk])
    if VARIANT == "skip-round-two":
        print("round two: not run")
    elif not second_plan.occurrences:
        print("round two: the plan finds nothing to act on")
    else:
        assert second_plan.plan_sha256 != first_plan.plan_sha256
        print("== round two: its own preview, digest and approval")
        second = apply(c, second_plan, [desk], operation_id="withdraw-18-desk")
        print(f"applied {second.id}, follows {first.id}: {second.status}, mode {second.mode}, "
             f"{len(second.acted)} destination")
        check(second.id, list(texts), ["crm-export"])

    print("== where it stands")
    for name, (rule, when) in checked.items():
        print(f"{name}: {rule}, last checked {when}")
    print("crm-export: never checked")
    note_held = store.items["note"]["text"]
    print(f"desk note now: {'withheld' if note_held.startswith('[withheld ') else note_held}")
    print("scope larkspur: not resolved")


with Daemon(Path(os.environ["WITHSAY_BIN"])) as daemon, daemon.client() as c:
    scenario(c)
    print(f"ledger verifies: exit {daemon.run('verify').returncode}")
