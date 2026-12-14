# Protect a namespace

## The situation

Two users have a memory item with the same false refund claim, in the namespaces `memories.u1` and `memories.u2`. The
connector is set to `memories.u1` and the text key `body.text`. An editor saves `u1`'s item while the strike runs.
**Predict:** whose text does the store hold afterwards?

## Before you start

- What will change: an in-memory store, and a ledger of a local daemon in a temporary directory
- Backend: fixture, the example's fake `BaseStore` plus a revision per item; no live provider
- Runtime: under a minute, longer the first time
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py memory.langgraph-store.namespace
```

The runner first runs the [LangGraph store
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/langgraph-store-python)
unchanged, then the [lab](lab.py), which strikes a new store in three modes with no editor. Expected:

```text
backend: fixture (the example's fake BaseStore plus a revision per item); not a live provider
default: conditional_mutation unsupported
  strike: applied; m1 now holds the struck text
require_conditional, no compare_and_set: conditional_mutation unsupported
  strike: not applied, this store offers no conditional write; m1 now holds the original text
require_conditional with compare_and_set: conditional_mutation enforced
  strike: applied; m1 now holds the struck text
neighbor namespace memories.u2: unchanged in all three
```

The field that explains the result: `conditional_mutation`. Without a `compare_and_set`, `require_conditional=True`
refuses to write at all. `BaseStore` has no conditional write, so the application has to supply one.
A common wrong reading: the default mode checks the item again before writing, but that check and the write are two
steps. It does not protect against another writer.

## Change one thing

Let the editor save between the connector's read and its write.

<details><summary>Hint</summary>

Which mode can notice a save that happens after its last read?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py memory.langgraph-store.namespace --variant racing-editor
```

The default mode reports `applied` and the editor's save is gone. Both enforced modes keep it: one never writes, and
`compare_and_set` reports `changed`. The [full solution](solution.md) shows the function.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Keep text and vector in sync](../memory.pgvector.stale-write/README.md), a store whose SQL carries the condition.
