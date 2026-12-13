"""I02: a cut check is not a clean result. Proceed or stop, read the reason, then retry.

Run with: python3 scripts/run_lesson.py first-evidence.incomplete-check
"""
import os
from pathlib import Path

from withsay import Client, WithsayError
from withsay.mem0 import Mem0Connector
from withsay.testing import Daemon
from withsay.unlearn import Subject, apply, plan

VARIANT = os.environ.get("LAB_VARIANT")  # daemon-stopped

MARKER = "15% loyalty discount for Globex"
CLAUSE = f"For Globex renewals apply the {MARKER} until the Q3 price book is published."
REPEAT = f"Globex gets the {MARKER} on renewal."
OTHER = "Support is open 9am to 5pm on weekdays."
SETTINGS = [{}, {"on_incomplete": "stop"}]


class FakeMemory:
    """Stands for mem0.Memory: it only counts what reaches the store."""

    def __init__(self):
        self.added = []

    def add(self, messages, **_):
        self.added.append(messages)
        return {"results": []}


def check(client, text):
    r = client.scan_detailed([text], record=False)
    print(f"  check of {text!r}: {len(r.hits)} hits, complete {str(r.complete).lower()}")
    for warning in r.warnings:
        print(f"    reason: {warning}")
    return r


def write(client, **settings):
    memory = FakeMemory()
    store = Mem0Connector(memory, filters={"user_id": "u1"}, session="lesson", client=client, **settings)
    shown = ", ".join(f"{k}={v!r}" for k, v in settings.items()) or "default"
    try:
        store.add([{"role": "user", "content": REPEAT}], user_id="u1")
        outcome = "written"
    except WithsayError as e:
        outcome = f"held, {type(e).__name__} ({e.code})"
    print(f"  write with {shown}: {outcome}; {len(memory.added)} reached the store")
    return outcome


with Daemon(Path(os.environ["WITHSAY_BIN"])) as daemon, daemon.client() as c:
    (daemon.root / "notes.md").write_text(f"- {CLAUSE}\n- {OTHER}\n")
    apply(c, plan(c, Subject("globex-pricing", text=CLAUSE, markers=[MARKER]), paths=["notes.md"]))
    if VARIANT == "daemon-stopped":
        daemon.stop()
        print("the daemon is stopped")
        dead = Client(endpoint=daemon.endpoint)
        try:
            check(dead, OTHER)
            raise AssertionError("a stopped daemon answered a check")
        except WithsayError as e:
            print(f"  check of {OTHER!r}: no answer, {type(e).__name__} ({e.code})")
        got = [write(dead, **s) for s in [*SETTINGS, {"strict": True}, {"strict": True, "on_incomplete": "stop"}]]
        assert got == ["written", "held, WithsayIncomplete (incomplete_check)",
                       "held, WithsayUnavailable (unavailable)", "held, WithsayIncomplete (incomplete_check)"]  # fmt: skip
    else:
        print("healthy:")
        assert check(c, OTHER).complete
        # The key folder is temporary. Another salt means the guard can no longer match the withheld clause.
        salt = Path(daemon.env["WITHSAY_KEY_DIR"]) / "withheld.salt"
        kept = salt.read_bytes()
        salt.write_bytes(bytes(range(32)))
        print("the salt file is replaced:")
        for text in (OTHER, REPEAT):
            r = check(c, text)
            assert not r.complete and not r.hits and r.warnings
        assert [write(c, **s) for s in SETTINGS] == ["written", "held, WithsayIncomplete (incomplete_check)"]
        salt.write_bytes(kept)
        print("the salt file is put back, then retry:")
        assert check(c, REPEAT).complete
        assert [write(c, **s) for s in SETTINGS] == ["held, WithsayStruck (struck)"] * 2
