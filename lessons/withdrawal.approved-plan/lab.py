"""A07: approve a plan by its digest, reject a draft that changed, and retry without a second effect.

Run with: python3 scripts/run_lesson.py withdrawal.approved-plan
"""
import copy
import os
from pathlib import Path

from withsay import WithsayError
from withsay.mem0 import Mem0Connector
from withsay.revocation import Control, Source, retrieval_route
from withsay.testing import Daemon
from withsay.unlearn import Subject, apply, plan, verify

VARIANT = os.environ.get("LAB_VARIANT")  # made-up-approver, expired-approval or new-operation-id

MARKER = "15% loyalty discount for Globex"
CLAUSE = f"For Globex renewals apply the {MARKER} until the Q3 price book is published."
HOURS = "Support is open 9am to 5pm on weekdays."
# A declaration by the caller. Nothing checks that this person exists or may approve.
APPROVAL = {"approver": "finance-lead", "policy_version": "retention-7", "expires_at": "2099-01-01T00:00:00+00:00"}
if VARIANT == "made-up-approver":
    APPROVAL["approver"] = "nobody-by-this-name"
if VARIANT == "expired-approval":
    APPROVAL["expires_at"] = "2020-01-01T00:00:00+00:00"


class Memory:
    """The calls of `mem0.Memory` that the connector makes, and a count of writes."""

    def __init__(self, **texts):
        """Each user gets their text and the support hours, the control row."""
        self.rows = {f"{u}-{n}": {"id": f"{u}-{n}", "memory": t, "user_id": u, "metadata": {}}
                     for u, text in texts.items() for n, t in enumerate([text, HOURS])}
        self.writes = 0

    def get(self, mid):
        return copy.deepcopy(self.rows.get(mid))

    def get_all(self, *, filters, top_k=20):
        return {"results": [copy.deepcopy(r) for r in self.rows.values() if r["user_id"] == filters["user_id"]]}

    def update(self, mid, text=None, metadata=None):
        self.writes += 1
        self.rows[mid]["metadata"].update(metadata or {})
        self.rows[mid]["memory"] = text if text is not None else self.rows[mid]["memory"]


def scenario(c, daemon):
    mem = Memory(sales=CLAUSE, support=f"Note: {CLAUSE}")
    stores = {u: Mem0Connector(mem, filters={"user_id": u}, session=None, client=c, name=f"mem0:{u}")
              for u in ("sales", "support")}  # fmt: skip
    subject = Subject("globex-pricing", text=CLAUSE, markers=[MARKER], scope="t-001")

    reviewed = plan(c, subject, [stores["sales"]])
    print(f"reviewed: {len(reviewed.occurrences)} occurrence in one store")

    # The draft grows after the review. The client has no helper for this, so the request is sent as on the wire.
    store = stores["support"]
    items = [{"id": i.id, "text": i.text, "source_version": i.source_version} for i in store.locate().items]
    c.request("unlearn_plan", {
        "subject": {"id": subject.id, "text": CLAUSE, "markers": [MARKER], "tags": [], "scope": "t-001",
                    "purpose": None, "derived": []},
        "channels": [{"kind": "store", "name": "mem0:support", "items": items, "complete": True,
                      "mode": "placeholder", "can": list(store.can)}],
        "paths": [], "also": [], "scope_file": "span", "recovery": None, "extend": reviewed.draft,
        "context": {"harness": "sdk"},
    })  # fmt: skip
    print("changed: a second store was added to the same draft after the review")
    try:
        apply(c, reviewed, list(stores.values()), operation_id="chg-412")
        raise AssertionError("the changed draft was applied")
    except WithsayError as e:
        print(f"refused: {e}")
    print(f"store writes: {mem.writes}")

    second = plan(c, subject, list(stores.values()))
    assert second.plan_sha256 != reviewed.plan_sha256
    print(f"reviewed again: {len(second.occurrences)} occurrences, a new digest")
    try:
        done = apply(c, second, list(stores.values()), operation_id="chg-412", approval=APPROVAL)
    except WithsayError as e:
        print(f"refused: {e}")
        print(f"store writes: {mem.writes}")
        return
    said = done.approval_declared
    print(f"applied: {done.status}, mode {done.mode}, store writes: {mem.writes}")
    print(f"recorded: approver {said['approver']}, policy {said['policy_version']}")
    shown = daemon.run("--no-color", "--no-banner", "unlearn", "show", done.id).stdout
    print(next(line.strip() for line in shown.splitlines() if "approv" in line))

    retry_id = "chg-412-retry" if VARIANT == "new-operation-id" else "chg-412"
    try:
        again = apply(c, second, list(stores.values()), operation_id=retry_id, approval=APPROVAL)
        print(f"retry as {retry_id}: replayed {again.replayed}, {again.id == done.id and 'same' or 'another'} "
              f"withholding, store writes: {mem.writes}")
    except WithsayError as e:
        print(f"retry as {retry_id}: refused: {e}; store writes: {mem.writes}")

    # The control is a row the withdrawal must leave alone; each route must still find it.
    def route(user):
        return retrieval_route(f"mem0:{user}", lambda _q: mem.get_all(filters={"user_id": user})["results"],
                               ["Globex discount"], id=lambda r: r["id"], text=lambda r: r["memory"],
                               complete=True)  # fmt: skip

    result = verify(c, done.id, routes=[route("sales"), route("support")],
                    control=Control(Source("support-hours", text=HOURS), ["Support is open 9am to 5pm"]),
                    unobserved=["crm-export"])  # fmt: skip
    for r in result.routes:
        print(f"{r['name']}: {r['rule']}, control {r['control']['rule']}")
    print(f"untested: {', '.join(result.unobserved)}; status: {result.status}")
    assert mem.rows["sales-1"]["memory"] == mem.rows["support-1"]["memory"] == HOURS


with Daemon(Path(os.environ["WITHSAY_BIN"])) as daemon, daemon.client() as c:
    scenario(c, daemon)
    print(f"ledger verifies: exit {daemon.run('verify').returncode}")
