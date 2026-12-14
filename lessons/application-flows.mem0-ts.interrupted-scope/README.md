# Coordinate multiple scopes

> Warning: a store write whose reply is lost is `unknown`. `restore` leaves it alone and answers `partly_restored`
> until you `reconcile`. Before core 6b53022 it was recorded `failed`, and restore answered `restored` with the
> placeholder still in the store (fixed).

## The situation

One price is stated in a local note and in two Mem0 scopes, `support` and `sales`. You withdraw it from all three.
The write to `sales` succeeds, but the connection drops before the reply arrives.
**Predict:** you restore at once. What does restore answer, and does `sales` hold the price again?

## Before you start

- What will change: a note file, an in-memory fake of Mem0 and a ledger, all temporary
- Runtime: minutes; the runner builds the TypeScript client in a copy of the checkout
- Model cost: none; no model is called
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Node 22.18 or newer
- Backend: fixture. No live Mem0 store is used.
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.mem0-ts.interrupted-scope
```

The runner first runs the [Mem0 withholding
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/unlearn-mem0-typescript)
unchanged, then the [lab](lab.ts). Among its output lines, in this order:

```text
after apply: partly_applied
  store:mem0:sales: unknown
stores hold the placeholder: support true, sales true
same operation again: replayed true, writes to sales 0
restore answered: partly_restored
price back: support true, sales false
sales holds the placeholder: true
reconcile: partly_restored, writes to sales 0
restore answered: restored
price back: support true, sales true
sales holds the placeholder: false
```

The field that explains the result: the `sales` row of the record. It says `unknown`, so the first restore does not
touch it and says `partly_restored`. `reconcile` reads the item, finds the placeholder and records `applied`; the
second restore puts the price back.
A common wrong reading: "the call raised, so nothing changed". Here the store did change. A replay with the same
operation id does not call the store again, so it cannot find out.

Reconcile before you restore when you can. One restore is then enough, as the next lesson shows.

## Change one thing

Drop the connection before the write lands, not after.

<details><summary>Hint</summary>

The record shows the same word for both. What would you have to look at to tell them apart?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.mem0-ts.interrupted-scope --variant lost-before-write
```

`sales` is `unknown` again, but this time the store kept the price and `verify` finds it. `reconcile` reads that and
sends the write that never landed, even though you had already restored the rest. So `sales` now holds the
placeholder, and the second restore puts the price back. The [full solution](solution.md) also runs without any
interruption.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Recover after a lost reply and overlapping withdrawals](../withdrawal.recovery.lost-reply-and-overlap/README.md), in
Python: reconcile first, and what restore does while a second
withdrawal covers the same text. To repeat the recovery steps on one file first, take
[Withdraw and restore a local note](../withdrawal.local-note/README.md).
