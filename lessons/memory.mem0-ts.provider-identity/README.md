# Track provider identity in JavaScript

## The situation

Your application finds memories with the filters `user_id` and `agent_id`. One memory repeats a false refund claim and
is struck. A second memory, a pricing clause, is deleted by a hold and later restored.
**Predict:** which ids does the application's query return at the end?

## Before you start

- What will change: an in-memory store, and a ledger of a local daemon in a temporary directory
- Backend: fixture, an in-file fake of `Memory` from `mem0ai/oss`; no live provider
- Runtime: under a minute, longer the first time
- Model cost: none
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Node 22.18 or later; the transcript
  was recorded with Node 26
- Setup: [set up once](../../labs/_runner/README.md)
- Known defects at this version: if the reply to an apply or restore is lost, the action is recorded as failed although
  the store may have changed, so read the item before you act again. Restoring one of two holds on the same text can
  leave a placeholder behind or make the text readable while the other hold is active, so keep one active hold per item.

## Run it

```sh
python3 scripts/run_lesson.py memory.mem0-ts.provider-identity
```

The runner first runs the [Mem0 TypeScript
example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/mem0-typescript)
unchanged, then the [lab](lab.ts). Expected:

```text
backend: fixture (an in-file fake of Memory from mem0ai/oss); not a live provider
application query returns: m1, m2
after strike: m1, m2; m1 keeps its id and reads STRUCK: true
a pricing clause is stored as m3; application query returns: m1, m2, m3
apply with mode delete: applied; application query returns: m1, m2
restore: restored; the text is back under a new id, m4
application query returns: m1, m2, m4
original m3 in the store: no; its history rows: ADD, DELETE
replacement m4 returned by the application query: yes
```

The field that explains the result: the id. A strike rewrites `m1` in place. A delete and restore does not bring `m3`
back: the text returns as `m4`.
A common wrong reading: `restored` does not mean the same object. Anything that kept `m3` now points at nothing.

## Change one thing

Give the connector the filter `user_id` only. The application still asks with both filters.

<details><summary>Hint</summary>

A re-added memory gets its owner from the connector's filters.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py memory.mem0-ts.provider-identity --variant user-only-filters
```

The restore still reports `restored`, but the application's query no longer returns the text. `m4` was added without
`agent_id`. The [full solution](solution.md) also adds a competing edit.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Undo one correction at a time](../memory.mem0.two-corrections/README.md). The Python side of this store is in
[correct a stored statement](../memory.mem0.correct-statement/README.md).
