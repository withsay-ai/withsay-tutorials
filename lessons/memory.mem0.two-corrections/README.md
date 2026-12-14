# Undo one correction at a time

## The situation

One memory states that an order was refunded and a ticket was closed. Neither happened, so it is marked for two
corrections. Then the agent really does one of the two. **Predict:** what is still restricted in the memory?

## Before you start

- What will change: an in-memory store, and a ledger of a local daemon in a temporary directory
- Backend: fixture, the example's in-memory fake of `mem0.Memory`; no live provider
- Runtime: under a minute, longer the first time
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)
- Known defect at this version: unlearn holds are a different mechanism. Restoring one of two holds on the same text
  can leave a placeholder behind or make the text readable while the other hold is active, so keep one active hold per
  item. This lesson uses corrections only.

## Run it

```sh
python3 scripts/run_lesson.py memory.mem0.two-corrections
```

The runner first runs the [two-corrections
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/multi-correction-python)
unchanged, then the [lab](lab.py), which takes the two corrections back in both orders. Expected:

```text
backend: fixture (the example's in-memory fake of mem0.Memory); not a live provider
order refund then ticket: marked for refund, ticket
  refund taken back: marked for ticket; write refused: refund no, ticket yes
  ticket taken back: marked for none; write refused: refund no, ticket no
  original text restored: yes
order ticket then refund: marked for refund, ticket
  ticket taken back: marked for refund; write refused: refund yes, ticket no
  refund taken back: marked for none; write refused: refund no, ticket no
  original text restored: yes
```

The field that explains the result: the correction lines left in the memory. Each one is its own restriction, and the
connector's `add` refuses exactly the claims that are still corrected.
A common wrong reading: one confirmed action does not clear the memory. The other claim stays marked and refused.

## Change one thing

Call `undo` with an erratum id, without doing the refund or closing the ticket.

<details><summary>Hint</summary>

The store is not the ledger. What does the ledger still say about each claim?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py memory.mem0.two-corrections --variant undo-by-id
```

Writes stay refused, and the second `undo` renders the first mark again, because that erratum is still active. The
original text does not come back. The [full solution](solution.md) also adds a competing edit.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Protect a namespace](../memory.langgraph-store.namespace/README.md), a store where a competing edit can be refused.
