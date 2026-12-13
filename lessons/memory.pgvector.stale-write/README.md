# Keep text and vector in sync

## The situation

A table row repeats a false refund claim. The connector reads it, and before it writes, another writer changes the row.
The row also has an embedding of the old text. **Predict:** if the other writer changes only the metadata, is that
change overwritten?

## Before you start

- What will change: a table in memory, or in a scratch PostgreSQL cluster in a temporary directory, and a ledger of a
  local daemon
- Backend: fixture, the example's sqlite3 stand-in; the `real-postgres` variant starts a local server
- Runtime: under a minute, longer the first time
- Model cost: none
- Network: package installs during setup only; PostgreSQL listens on a unix socket only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12; the server case was run with PostgreSQL 16
- Setup: [set up once](../../labs/_runner/README.md). For the variant, put `initdb` on `PATH`

## Run it

```sh
python3 scripts/run_lesson.py memory.pgvector.stale-write
```

The runner first runs the [pgvector
example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/pgvector-python)
unchanged, then the [lab](lab.py). Expected:

```text
backend: fixture (the example's sqlite3 stand-in for a psycopg connection); no PostgreSQL
no other writer: strike applied
  stored vector unchanged, so it still encodes the old text: yes
text edited after the scan: not applied, changed; the edit: kept
metadata edited after the scan: applied; the edit: lost
row with NULL metadata: strike applied
```

The field that explains the result: the backend line. The metadata condition is `CAST(metadata AS jsonb)`, and sqlite
turns that into a number, so every value compares equal.
A common wrong reading: that the fixture shows the connector overwrites metadata. It shows only that the fixture
cannot test this condition. The other wrong reading: a struck row is not re-embedded, so a similarity search can still
return it, with the marker in its text.

## Change one thing

Keep the same edits and replace the database with a real PostgreSQL server.

<details><summary>Hint</summary>

PostgreSQL compares two `jsonb` values by content.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py memory.pgvector.stale-write --variant real-postgres
```

Both edits are kept and the row is reported `changed`. Without `initdb` the lab prints
`PostgreSQL part skipped: initdb is not on PATH`, and the runner reports that variant as failed because nothing was
checked. The [full solution](solution.md) lists what this still does not show.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Correct an edge fact](../memory.graphiti.edge-fact/README.md), a graph store.
