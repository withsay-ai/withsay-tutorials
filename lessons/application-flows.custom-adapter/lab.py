"""A17: a custom adapter for a made-up provider, run against the same cases in Python and TypeScript."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from withsay import WithsayError, unlearn
from withsay.protected import Intent, decide
from withsay.revocation import retrieval_route
from withsay.testing import Daemon

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures/application-flows.custom-adapter"
DATA = json.loads((FIXTURES / "cases.json").read_text(encoding="utf-8"))
TRUSTING = os.environ.get("LAB_VARIANT") == "no-readback"


class Provider:
    """The made-up store: what it holds, a search index that lags behind, and how it answers each write."""

    def __init__(self, replies):
        self.items = dict(DATA["items"])
        self.index = dict(self.items)
        self.replies = replies
        self.queue = {}
        self.writes = 0

    def update(self, key, text):
        self.writes += 1
        reply = self.replies[key]
        if reply == "rejected":
            return 409
        if reply == "accepted":
            self.queue[key] = text  # done later, if ever
            return 202
        self.items[key] = text
        if reply == "lost":
            raise TimeoutError("no reply from the provider")
        return 200

    def finish(self):
        self.items.update(self.queue)

    def reindex(self):
        self.index = dict(self.items)

    def kept(self):
        held = sum(DATA["marker"] in text for text in self.items.values())
        return f"{held}/{len(self.items)}"


class Adapter:
    """The connector. It can replace text; it cannot delete, has no vector column and cannot vouch for a search."""

    channel = "store:notes"
    can = ("placeholder",)

    def __init__(self, provider):
        self.provider = provider

    def locate(self):
        items = tuple(unlearn.Item(key, text) for key, text in self.provider.items.items())
        return unlearn.Scan(items, complete=True)

    def remove(self, action):
        status = self.provider.update(action.locator, action.placeholder)  # a lost reply raises: unknown
        if status == 409:
            return unlearn.Outcome("failed", why="rejected by the provider")
        if status == 202 and TRUSTING:
            return unlearn.Outcome("applied")  # the mistake: a promise reported as done
        readback = self.provider.items[action.locator]
        if readback != action.placeholder:
            return unlearn.Outcome("unknown", readback=readback, why="accepted, not confirmed")
        return unlearn.Outcome("applied", readback=readback)

    def read(self, action):
        """What the store holds now, for `reconcile`."""
        return unlearn.Read(True, self.provider.items[action.locator])

    def restore(self, action, original):
        self.provider.update(action.locator, original.text)
        return unlearn.Outcome("restored", readback=self.provider.items[action.locator])

    def reprobe(self, queries):
        return retrieval_route(
            self.channel, lambda _query: list(self.provider.index.items()), queries,
            id=lambda row: row[0], text=lambda row: row[1],
        )  # fmt: skip


def run_case(case):
    name = case["name"]
    provider = Provider(case["replies"])
    adapter = Adapter(provider)
    with Daemon() as daemon, daemon.client(timeout=15) as client:
        subject = unlearn.Subject("policy", text=DATA["items"]["a"], markers=[DATA["marker"]])
        plan = unlearn.plan(client, subject, [adapter])
        applied = unlearn.apply(client, plan, [adapter], operation_id="op-1")

        def verify():
            return unlearn.verify(client, applied.id, [adapter], queries=[DATA["query"]]).status

        def show():
            return unlearn.show(client, applied.id).state

        def reconcile():
            before = provider.writes
            settled = unlearn.reconcile(client, applied.id, [adapter])
            return f"reconcile={settled.status} new-writes={provider.writes - before}"

        def restore():
            try:
                restored = unlearn.restore(client, applied.id, [adapter])
            except WithsayError:
                return "restore=refused"
            return f"restore={restored.status} kept={provider.kept()}"

        if name == "duplicate-retry":
            retry = unlearn.apply(client, plan, [adapter], operation_id="op-1")
            return [f"{name:<16} apply={applied.status} retry={retry.status} replayed={yes(retry.replayed)} "
                    f"provider-writes={provider.writes} show={show()}"]  # fmt: skip
        if name == "delayed-index":
            before = verify()
            provider.reindex()
            return [f"{name:<16} apply={applied.status} verify-before-reindex={before} verify-after={verify()}"]

        provider.reindex()
        states = ",".join(a["state"] for a in applied.acted + applied.looked_at)
        rows = [f"{name:<16} apply={applied.status} actions={states} kept={provider.kept()} verify={verify()}"]
        if name == "completed":
            rows.append(f"{'':<16} {restore()}")
        if name == "accepted":
            rows.append(f"{'':<16} at once: {reconcile()}")
            provider.finish()
            rows.append(f"{'':<16} later, provider finishes: kept={provider.kept()} show={show()}")
            rows.append(f"{'':<16} {reconcile()} show={show()}")
        if name == "lost-reply":
            rows.append(f"{'':<16} before reconcile: {restore()}")
            rows.append(f"{'':<16} {reconcile()}")
            rows.append(f"{'':<16} {restore()}")  # its replies are lost too
            rows.append(f"{'':<16} {reconcile()}")
        return rows


def yes(flag):
    return "yes" if flag else "no"


CONTRACTS, TRACE = DATA["contracts"], DATA["trace"]  # a structured claim and what the trace covers


def confirm(name, client):
    """Deliver at the application boundary. A check that cannot run is a hold, never a pass."""
    try:
        result = client.witness(trace=TRACE, tools=CONTRACTS, session=name)
    except WithsayError:
        result = None
    decision = decide(
        [Intent("op-7", "cancel_order", "A-17")], CONTRACTS, TRACE, result,
        render=lambda items: f"Order {items[0].intent.target} was cancelled.",
    )  # fmt: skip
    reasons = ",".join(decision.reasons) or "-"
    return f'{name:<16} decision={decision.status} reasons={reasons} shown="{decision.text}"'


def python_rows():
    rows = [row for case in DATA["cases"] for row in run_case(case)]
    daemon = Daemon().start()
    with daemon.client(timeout=15) as client:
        rows.append(confirm("daemon-up", client))
    with daemon.client() as client:  # the application keeps the address of a daemon that is gone
        daemon.stop()
        rows.append(confirm("daemon-down", client))
    return rows


def typescript_rows():
    """Build the pinned TypeScript client in the lab directory, then run the fixture adapter with Node."""
    client = Path("client").resolve()
    source = Path(os.environ["WITHSAY_CORE"]) / "clients/typescript"
    shutil.copytree(source, client, ignore=shutil.ignore_patterns("node_modules", "dist", "build"))
    for command in (["npm", "ci", "--no-audit", "--no-fund"], ["npm", "run", "build"]):
        subprocess.run(command, cwd=client, check=True, stdout=sys.stderr)
    work = Path("ts").resolve()
    (work / "node_modules").mkdir(parents=True)
    (work / "node_modules/withsay").symlink_to(client, target_is_directory=True)
    (work / "package.json").write_text('{"type": "module"}\n', encoding="utf-8")
    shutil.copy(FIXTURES / "adapter.ts", work)
    done = subprocess.run(["node", str(work / "adapter.ts"), str(FIXTURES / "cases.json")],
                          check=True, capture_output=True, text=True)  # fmt: skip
    return done.stdout.splitlines()


if __name__ == "__main__":
    python = python_rows()
    typescript = typescript_rows()
    for language, rows in (("python", python), ("typescript", typescript)):
        print(f"== {language}")
        print("\n".join(rows))
    print("== unsupported by this adapter")
    print("delete, vector column, a route marked complete")
    assert python == typescript, "the two languages disagree"
    print("python and typescript rows: identical")
