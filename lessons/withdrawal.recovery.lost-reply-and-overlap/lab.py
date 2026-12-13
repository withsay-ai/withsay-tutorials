"""A13: two recovery defects at the pinned core, reproduced on a real LangGraph InMemoryStore and daemon.

F01  the store write succeeds but the reply is lost: the placeholder stays and restore has nothing to do.
F02  two withdrawals cover the same text: restoring one makes the text readable while the other is still open.

Every step reads the store itself. The asserts describe the defects, so this lab fails once they are fixed.
"""

import os
from pathlib import Path

from langgraph.store.memory import InMemoryStore

from withsay import WithsayError
from withsay.langgraph_store import LangGraphStoreConnector, WithsayStruck
from withsay.testing import Daemon
from withsay.unlearn import Subject, apply, plan, restore, show

NS = ("memories", "u1")
CLAUSE = "Globex renewals get a 15% loyalty discount."
MARKER = "15% loyalty discount"
reverse = os.environ.get("LAB_VARIANT") == "reverse-order"


class LostReply(LangGraphStoreConnector):
    """Writes through the real connector, then loses the answer on the way back."""

    calls = 0

    def remove(self, action):
        self.calls += 1
        super().remove(action)
        raise TimeoutError("reply lost after the write")


def read(store, key):
    text = store.get(NS, key).value["text"]
    print(f"   store {key}: {text}")
    return text


def fresh(client, kind=LangGraphStoreConnector):
    store = InMemoryStore()
    store.put(NS, "k1", {"text": CLAUSE})
    return store, kind(store, namespace=NS, text_key="text", session=None, client=client)


def withdraw(client, label, connector, **retry):
    p = plan(client, Subject(label, text=CLAUSE, markers=[MARKER]), [connector])
    return p, apply(client, p, [connector], **retry)


def try_restore(client, wid, connector):
    try:
        done = restore(client, wid, [connector])
    except WithsayError as e:
        print(f"   restore: refused: {e}")
        return None
    print(f"   restore: {done.status}")
    return done


def control(client):
    print("== control: an ordinary withdraw and restore")
    store, connector = fresh(client)
    _, applied = withdraw(client, "control", connector)
    print(f"   apply: {applied.status}")
    assert read(store, "k1") != CLAUSE
    try_restore(client, applied.id, connector)
    assert read(store, "k1") == CLAUSE


def lost_reply(client):
    print("== F01: the write lands, the reply is lost")
    store, connector = fresh(client, LostReply)
    p, applied = withdraw(client, "lost-reply", connector, operation_id="op-lost-reply")
    print(f"   apply: {applied.status}")
    action = show(client, applied.id).actions[0]
    print(f"   recorded action: {action['state']} ({action['why']})")
    assert action["state"] == "failed"
    assert read(store, "k1") == f"[withheld {applied.id} #0]"  # written, although reported otherwise
    again = apply(client, p, [connector], operation_id="op-lost-reply")
    print(f"   retry, same operation id: {again.status}; connector calls so far: {connector.calls}")
    assert connector.calls == 1
    assert try_restore(client, applied.id, connector) is None
    assert read(store, "k1") != CLAUSE  # DEFECT: the placeholder is left behind

    print("== F01 safe alternative: your own copy, taken before apply")
    store.put(NS, "k1", {"text": CLAUSE})  # the store itself, not the guarded connector
    assert read(store, "k1") == CLAUSE
    print(f"   the withdrawal is still on record as: {show(client, applied.id).state}")
    try:
        connector.put(NS, "k9", {"text": CLAUSE})
        print("   guarded write of the same text: accepted")
    except WithsayStruck as e:
        print(f"   guarded write of the same text: refused by {e.withheld_id}")
    try:
        print(f"   restore, release only: {restore(client, applied.id, [connector], release_only=True).status}")
    except WithsayError as e:
        print(f"   restore, release only: refused: {e}")
    print(f"   the withdrawal is now on record as: {show(client, applied.id).state}")
    try:
        connector.put(NS, "k10", {"text": CLAUSE})
        print("   guarded write of the same text: accepted")
    except WithsayStruck as e:
        print(f"   guarded write of the same text: refused by {e.withheld_id}")


def overlap(client):
    first, second = ("B", "A") if reverse else ("A", "B")
    print(f"== F02: two withdrawals of the same text, restore {first} first")
    store, connector = fresh(client)
    holds = {}
    _, holds["A"] = withdraw(client, "price-a", connector)
    store.put(NS, "k2", {"text": CLAUSE})  # another writer adds a copy under the connector
    _, holds["B"] = withdraw(client, "price-b", connector)
    keys = {"A": "k1", "B": "k2"}
    assert read(store, "k1") != CLAUSE and read(store, "k2") != CLAUSE

    print(f"   restoring {first} while {second} is open")
    try_restore(client, holds[first].id, connector)
    assert read(store, keys[first]) == CLAUSE  # DEFECT: readable while the other withdrawal still applies
    assert read(store, keys[second]) != CLAUSE
    print(f"   withdrawal {second}: {show(client, holds[second].id).state}")
    try:
        connector.put(NS, "k3", {"text": CLAUSE})
        raise AssertionError("the guarded write was accepted")
    except WithsayStruck as e:
        assert e.withheld_id == holds[second].id
        print(f"   guarded write of the same text: refused by {second}, though store {keys[first]} can be read")

    print("== F02 once every copy may come back: restore the other withdrawal too")
    try_restore(client, holds[second].id, connector)
    assert read(store, "k1") == CLAUSE and read(store, "k2") == CLAUSE


def main():
    binary = Path(os.environ["WITHSAY_BIN"])
    with Daemon(binary) as daemon, daemon.client() as client:
        control(client)
        lost_reply(client)
    # A second daemon: the first one still holds the F01 withdrawal, which would refuse the same text in F02.
    with Daemon(binary) as daemon, daemon.client() as client:
        overlap(client)


if __name__ == "__main__":
    main()
