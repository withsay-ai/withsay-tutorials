"""A13: a lost reply and two overlapping withdrawals, on a real LangGraph InMemoryStore and daemon.

F01  the store write succeeds but the reply is lost: the action is `unknown` until `reconcile` reads the store.
F02  two withdrawals cover the same text: restoring one puts nothing back while the other is still active.

Every step reads the store itself.
"""

import os
from pathlib import Path

from langgraph.store.memory import InMemoryStore

from withsay import WithsayError
from withsay.langgraph_store import LangGraphStoreConnector, WithsayStruck
from withsay.testing import Daemon
from withsay.unlearn import Subject, apply, plan, reconcile, restore, show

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


def guarded_write(connector, key, names=None):
    try:
        connector.put(NS, key, {"text": CLAUSE})
    except WithsayStruck as e:
        print(f"   guarded write of the same text: refused by {(names or {}).get(e.withheld_id, e.withheld_id)}")
        return False
    print("   guarded write of the same text: accepted")
    return True


def lost_reply(client):
    print("== F01: the write lands, the reply is lost")
    store, connector = fresh(client, LostReply)
    p, applied = withdraw(client, "lost-reply", connector, operation_id="op-lost-reply")
    print(f"   apply: {applied.status}")
    action = show(client, applied.id).actions[0]
    print(f"   recorded action: {action['state']} ({action['why']})")
    assert action["state"] == "unknown"
    assert read(store, "k1") == f"[withheld {applied.id} #0]"
    again = apply(client, p, [connector], operation_id="op-lost-reply")
    print(f"   retry, same operation id: {again.status}; connector calls so far: {connector.calls}")
    assert connector.calls == 1
    assert try_restore(client, applied.id, connector) is None  # reconcile comes first
    assert not guarded_write(connector, "k9")

    settled = reconcile(client, applied.id, [connector])
    print(f"   reconcile: {settled.status}; connector calls so far: {connector.calls}")
    assert settled.status == "applied" and connector.calls == 1
    assert try_restore(client, applied.id, connector).status == "restored"
    assert read(store, "k1") == CLAUSE
    assert guarded_write(connector, "k10")


def overlap(client):
    first, second = ("B", "A") if reverse else ("A", "B")
    print(f"== F02: two withdrawals of the same text, restore {first} first")
    store, connector = fresh(client)
    holds = {}
    _, holds["A"] = withdraw(client, "price-a", connector)
    store.put(NS, "k2", {"text": CLAUSE})  # another writer adds a copy under the connector
    _, holds["B"] = withdraw(client, "price-b", connector)
    keys = {"A": "k1", "B": "k2"}
    names = {hold.id: name for name, hold in holds.items()}
    assert read(store, "k1") != CLAUSE and read(store, "k2") != CLAUSE

    print(f"   restoring {first} while {second} is active")
    done = try_restore(client, holds[first].id, connector)
    for a in done.still_withheld:
        print(f"   action {a['n']}: {a['state']}, by {', '.join(names[w] for w in a['by'])}")
    assert done.status == "released" and len(done.still_withheld) == 1
    assert read(store, "k1") != CLAUSE and read(store, "k2") != CLAUSE
    print(f"   withdrawal {first}: {show(client, holds[first].id).state}; "
          f"withdrawal {second}: {show(client, holds[second].id).state}")
    assert not guarded_write(connector, "k3", names)

    print(f"== F02 once every copy may come back: restore {second}, then {first} again")
    try_restore(client, holds[second].id, connector)
    assert read(store, keys[second]) == CLAUSE and read(store, keys[first]) != CLAUSE
    try_restore(client, holds[first].id, connector)
    assert read(store, "k1") == CLAUSE and read(store, "k2") == CLAUSE
    assert guarded_write(connector, "k4")


def main():
    binary = Path(os.environ["WITHSAY_BIN"])
    with Daemon(binary) as daemon, daemon.client() as client:
        control(client)
        lost_reply(client)
    # A second daemon, so that F02 starts from an empty ledger.
    with Daemon(binary) as daemon, daemon.client() as client:
        overlap(client)


if __name__ == "__main__":
    main()
