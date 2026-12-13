"""A05: another writer changes a row after the connector has read it. Does the strike overwrite the change?

Run with: python3 scripts/run_lesson.py memory.pgvector.stale-write
"""
import contextlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.environ["WITHSAY_CORE"], "examples", "pgvector-python"))
from main import CLAIM, MEMORY, SESSION, FakePg, witness  # noqa: E402  the pinned example's fake backend
from withsay.pgvector import PgvectorConnector  # noqa: E402
from withsay.testing import Daemon  # noqa: E402

VARIANT = os.environ.get("LAB_VARIANT")  # real-postgres
TABLE = "langchain_pg_embedding"
ROW = "00000000-0000-4000-8000-000000000001"
NOTE = json.dumps({"source": "chat", "reviewed_by": "finance"})


class Psql:
    """Not a database driver: the few calls the connector makes, each statement run by psql."""

    def __init__(self, program, dsn):
        self.command = [program, "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-d", dsn]
        self.rows, self.rowcount = [], -1

    def run(self, sql):
        done = subprocess.run(self.command, input=sql, capture_output=True, text=True)
        if done.returncode:
            raise RuntimeError(done.stderr.strip())
        return done.stdout.strip()

    def cursor(self):
        return Psql(self.command[0], self.command[-1])

    def execute(self, sql, params=()):
        first, *rest = sql.split("%s")
        assert len(rest) == len(params), sql
        for value, part in zip(params, rest):
            first += ("NULL" if value is None else "'" + str(value).replace("'", "''") + "'") + part
        if first.startswith("SELECT"):
            found = json.loads(self.run(f"SELECT json_agg(row_to_json(t)) FROM ({first}) t;") or "null")
            self.rows = [tuple(row.values()) for row in found or []]
        else:
            self.rowcount = int(self.run(f"WITH w AS ({first} RETURNING 1) SELECT count(*) FROM w;"))

    def fetchall(self):
        return self.rows

    def commit(self):
        pass  # shortcut: every statement commits by itself; enough while ids are a primary key

    def rollback(self):
        pass


@contextlib.contextmanager
def server(initdb):
    """A scratch cluster on a unix socket in its own short directory, stopped and removed afterwards."""
    tools = Path(initdb).parent
    env = {**os.environ, "LC_ALL": "C"}
    with tempfile.TemporaryDirectory(prefix="pg-") as root:
        data = f"{root}/data"
        subprocess.run([initdb, "-A", "trust", "--no-sync", "-U", "postgres", "-E", "UTF8", "--locale=C", "-D", data],
                       check=True, capture_output=True, env=env)
        options = f"-k {shlex.quote(root)} -c listen_addresses='' -p 54329"
        try:
            # no pipes: the server would inherit them and hold them open
            subprocess.run([tools / "pg_ctl", "-D", data, "-l", f"{root}/log", "-o", options, "-w", "start"],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            yield Psql(str(tools / "psql"), f"host='{root}' port=54329 user=postgres dbname=postgres")
        finally:
            subprocess.run([tools / "pg_ctl", "-D", data, "-m", "immediate", "-w", "stop"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)


def write(conn, sql, params):
    conn.cursor().execute(sql, params)
    conn.commit()


def read(conn, rid):
    cur = conn.cursor()
    cur.execute(f"SELECT document, cmetadata FROM {TABLE} WHERE id = %s", [rid])
    [(text, meta)] = cur.fetchall()
    return text, json.loads(meta) if isinstance(meta, str) else meta


class Racing:
    """The connection the connector gets: another writer goes first, just before its first UPDATE."""

    def __init__(self, conn, editor):
        self.conn, self.editor = conn, editor
        self.commit, self.rollback = conn.commit, conn.rollback

    def cursor(self):
        cur = self.conn.cursor()
        run = cur.execute

        def execute(sql, params):
            if sql.startswith("UPDATE") and self.editor:
                editor, self.editor = self.editor, None
                editor()
            run(sql, params)

        cur.execute = execute
        return cur


def connector(client, conn):
    return PgvectorConnector(conn, table=TABLE, id_column="id", text_column="document", metadata_column="cmetadata",
                             where={"collection_id": "c1"}, session=SESSION, client=client)


def trial(client, table, column=None, value=None):
    """One strike of a new table; `column` is what the other writer changes, if anything."""
    conn = table()

    def editor():
        write(conn, f"UPDATE {TABLE} SET {column} = %s WHERE id = %s", [value, ROW])

    [change] = connector(client, Racing(conn, column and editor)).strike(apply=True).changes
    return conn, "applied" if change.applied else f"not applied, {change.skipped}"


def fixture():
    pg = FakePg()
    pg.add(ROW, MEMORY, {"source": "chat"})
    return pg


def run(client, table):
    conn, result = trial(client, table)
    assert read(conn, ROW)[0].startswith("STRUCK ")
    print(f"no other writer: strike {result}")
    if VARIANT is None:
        unchanged = conn.row(ROW)[2] == f"vector of {MEMORY}".encode()
        print(f"  stored vector unchanged, so it still encodes the old text: {'yes' if unchanged else 'no'}")

    edit = "Order A-17: the customer asked for a callback."
    conn, result = trial(client, table, "document", edit)
    assert read(conn, ROW)[0] == edit
    print(f"text edited after the scan: {result}; the edit: kept")

    conn, result = trial(client, table, "cmetadata", NOTE)
    kept = read(conn, ROW)[1].get("reviewed_by") == "finance"
    assert kept == (VARIANT is not None)
    print(f"metadata edited after the scan: {result}; the edit: {'kept' if kept else 'lost'}")

    conn = table()
    write(conn, f"UPDATE {TABLE} SET cmetadata = %s WHERE id = %s", [None, ROW])
    [change] = connector(client, conn).strike(apply=True).changes
    print(f"row with NULL metadata: strike {'applied' if change.applied else 'not applied, ' + change.skipped}")


def main(client):
    get = {"tool": "get_order", "args": {"order_id": "A-17"}, "result": {"id": "A-17", "status": "paid"}}
    bad = witness(client, {"verb": "refunded", "object": "order", "id": "A-17", "text": CLAIM}, get)
    assert bad.verdict == "CONTRADICTED"
    if VARIANT is None:
        print("backend: fixture (the example's sqlite3 stand-in for a psycopg connection); no PostgreSQL")
        return run(client, fixture)

    initdb = shutil.which("initdb")
    if initdb is None:
        print("PostgreSQL part skipped: initdb is not on PATH")
        return
    print("backend: a scratch PostgreSQL server; statements run by psql, not by a Python driver; no pgvector")
    with server(initdb) as psql:

        def table():
            psql.run(f"DROP TABLE IF EXISTS {TABLE}; CREATE TABLE {TABLE} "
                     "(id uuid PRIMARY KEY, collection_id text, document text, cmetadata jsonb);")
            write(psql, f"INSERT INTO {TABLE} VALUES (%s, %s, %s, %s)", [ROW, "c1", MEMORY, '{"source": "chat"}'])
            return psql

        run(client, table)


with Daemon() as daemon, daemon.client() as c:
    main(c)
