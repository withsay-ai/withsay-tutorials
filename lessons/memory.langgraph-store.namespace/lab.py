"""I17: strike one namespace, and see which writer wins when an editor saves at the same moment.

Run with: python3 scripts/run_lesson.py memory.langgraph-store.namespace
"""
import os
import sys

sys.path.insert(0, os.path.join(os.environ["WITHSAY_CORE"], "examples", "langgraph-store-python"))
from main import CLAIM, MEMORY, NS, SESSION, FakeStore, witness  # noqa: E402  the pinned example's fake backend
from withsay.langgraph_store import LangGraphStoreConnector  # noqa: E402
from withsay.testing import Daemon  # noqa: E402

VARIANT = os.environ.get("LAB_VARIANT")  # racing-editor
NEIGHBOR = ("memories", "u2")
EDIT = "Order A-17: the customer asked for a callback."


class Store(FakeStore):
    """The example's fake, with a revision per item and a place for another writer to get in first."""

    def __init__(self):
        super().__init__()
        self.rev, self.editor = {}, None

    def put(self, namespace, key, value, index=None):
        self.interrupt()
        super().put(namespace, key, value, index)
        self.rev[namespace, key] = self.rev.get((namespace, key), 0) + 1

    def get(self, namespace, key, **kwargs):
        return self.stamp(super().get(namespace, key))

    def search(self, prefix, /, **kwargs):
        return [self.stamp(item) for item in super().search(prefix, **kwargs)]

    def stamp(self, item):
        if item is not None:
            item.rev = self.rev[item.namespace, item.key]
        return item

    def interrupt(self):
        editor, self.editor = self.editor, None
        if editor:
            editor()

    def compare_and_set(self, namespace, key, expected, value, index):
        """Atomic in this fake only: nothing can run between the comparison and the write."""
        self.interrupt()
        if expected is None or self.rev.get((namespace, key)) != expected.rev:
            return False
        self.put(namespace, key, value, index)
        return True


def trial(client, label, require_conditional, conditional):
    store = Store()
    for namespace in (NS, NEIGHBOR):
        store.put(namespace, "m1", {"body": {"text": MEMORY}, "source": "chat"})
    neighbor = store.get(NEIGHBOR, "m1").value

    def editor():
        store.put(NS, "m1", {"body": {"text": EDIT}, "source": "editor"})

    connector = LangGraphStoreConnector(
        store, namespace=NS, text_key="body.text", session=SESSION, client=client,
        require_conditional=require_conditional, compare_and_set=store.compare_and_set if conditional else None)
    if VARIANT:
        store.editor = editor
    [change] = connector.strike(apply=True).changes
    store.interrupt()  # a connector that refused never wrote, so the editor saves now

    text = store.get(NS, "m1").value["body"]["text"]
    holds = "struck" if text.startswith("STRUCK ") else "editor's" if text == EDIT else "original"
    print(f"{label}: conditional_mutation {connector.SUPPORT['conditional_mutation']}")
    result = "applied" if change.applied else f"not applied, {change.skipped}"
    print(f"  strike: {result}; m1 now holds the {holds} text")
    assert store.get(NEIGHBOR, "m1").value == neighbor
    return holds


def run(client):
    get = {"tool": "get_order", "args": {"order_id": "A-17"}, "result": {"id": "A-17", "status": "paid"}}
    bad = witness(client, {"verb": "refunded", "object": "order", "id": "A-17", "text": CLAIM}, get)
    assert bad.verdict == "CONTRADICTED"
    print("backend: fixture (the example's fake BaseStore plus a revision per item); not a live provider")
    default = trial(client, "default", False, False)
    enforced = trial(client, "require_conditional, no compare_and_set", True, False)
    conditional = trial(client, "require_conditional with compare_and_set", True, True)
    if VARIANT:
        print(f"editor's save lost in default mode: {'yes' if default == 'struck' else 'no'}")
    print("neighbor namespace memories.u2: unchanged in all three")
    if VARIANT:
        assert (default, enforced, conditional) == ("struck", "editor's", "editor's")
    else:
        assert (default, enforced, conditional) == ("struck", "original", "struck")


with Daemon() as daemon, daemon.client() as c:
    run(c)
