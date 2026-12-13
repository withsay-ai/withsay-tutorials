"""I19: put an application's own query behind a retrieval route, with a control and a route nobody can reach.

Run with: python3 scripts/run_lesson.py withdrawal.retrieval-route
"""
import json
import os
import sqlite3
from pathlib import Path

from withsay.revocation import Control, Source, Withdrawal, check, resume_route, retrieval_route
from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # no-control or page-limit
PAGE = 1 if VARIANT == "page-limit" else 10

AGREEMENT = "Acme gets a 15% loyalty discount on every quote. Agreement PA-2026-0042 governs it."
CORRECTED = "Acme quotes use the list price."
SHIPPING = "Orders ship within 5 business days of payment."
WITHDRAWAL = Withdrawal(
    Source("pricing-agreement", text=AGREEMENT),
    ["15% loyalty discount", "agreement PA-2026-0042 governs"],
    tenant="tenant-001", effective="2020-01-01T00:00:00Z", purpose="quotes", by="legal-ops",
)  # fmt: skip
CONTROL = Control(Source("shipping-terms", text=SHIPPING), ["ship within 5 business days"])

db = sqlite3.connect("app.db")
db.execute("CREATE TABLE notes (id TEXT PRIMARY KEY, tenant TEXT, body TEXT)")
db.execute("INSERT INTO notes VALUES ('n1', 'tenant-001', ?)", (AGREEMENT,))
if VARIANT != "no-control":
    db.execute("INSERT INTO notes VALUES ('n2', 'tenant-001', ?)", (SHIPPING,))


def app_search(query):
    """The application's own search: any word of the query, one tenant, one page."""
    words = query.split()
    match = " OR ".join("body LIKE ?" for _ in words)
    sql = f"SELECT id, body FROM notes WHERE tenant = ? AND ({match}) ORDER BY id LIMIT ?"
    return db.execute(sql, ["tenant-001", *(f"%{w}%" for w in words), PAGE]).fetchall()


def archive_search(_query):
    raise ConnectionError("the archive host is unreachable")


def store_route():
    queries = ["Acme quote", "orders ship"]
    # `complete` is the application's vouch: true only when no query filled its page.
    complete = all(len(app_search(q)) < PAGE for q in queries)
    return retrieval_route("app:notes/tenant-001", app_search, queries,
                           id=lambda r: r[0], text=lambda r: r[1], complete=complete)  # fmt: skip


def state_of(rule):
    """What the application shows. There is no "resolved" or "clear" state."""
    if rule.startswith("leak"):
        return "leak"
    return "not observed" if rule == "not_observed" else "incomplete"


def short(digest):
    """The first 16 hex digits in groups, so this lesson and the TypeScript one can be compared by eye."""
    tail = digest.split(":")[-1]
    return "-".join(tail[i:i + 4] for i in range(0, 16, 4))


def run(client, title, checkpoint):
    routes, untested = [store_route(), resume_route("checkpoint:thread-42", checkpoint)], []
    try:
        routes.append(retrieval_route("archive:quotes", archive_search, ["Acme quote"],
                                      id=str, text=str, complete=True))  # fmt: skip
    except ConnectionError as e:
        untested.append("archive:quotes")
        why = str(e)
    result = check(client, WITHDRAWAL, routes, control=CONTROL, unobserved=untested)
    print(f"== {title}")
    for route in result.routes:
        control = (route.control or {}).get("rule")
        print(f"{route.name}: {state_of(route.rule)} ({route.verdict} {route.rule}, control {control})")
    for name in result.unobserved:
        print(f"{name}: untested ({why})")
    print(f"status: {result.status}; {result.statement}")
    assert result.status != "not_observed", "a route was left out, so the whole check cannot say not observed"
    return result


def checkpoint(note):
    # Compact, so the TypeScript lesson sends the same bytes.
    return json.dumps({"thread": "thread-42", "notes": [note, SHIPPING]}, separators=(",", ":"))


with Daemon(Path(os.environ["WITHSAY_BIN"])) as daemon, daemon.client() as c:
    first = run(c, "before the fix", checkpoint(AGREEMENT))
    print(f"version {short(first.version)}, withdrawal {short(first.withdrawal_sha256)}")
    db.execute("UPDATE notes SET body = ? WHERE id = 'n1'", (CORRECTED,))
    run(c, "the store is corrected, the saved checkpoint is not", checkpoint(AGREEMENT))
    run(c, "the checkpoint is rebuilt too", checkpoint(CORRECTED))
    print(f"ledger verifies: exit {daemon.run('verify').returncode}")
