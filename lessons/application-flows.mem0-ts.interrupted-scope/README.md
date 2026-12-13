# Coordinate multiple scopes

**Known defect at this core version (F01, lost reply).** A store write that lands but loses its reply is reported
`failed`. Restore then answers `restored` and leaves the placeholder in the store. This lesson passes by reproducing
that. Affected: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`. Safe alternative: keep your own copy of each value
before apply, and after any failed store action read that item yourself. If it holds a placeholder, put your copy back
when you restore, not while the value is meant to stay withdrawn.

## The situation

One price is stated in a local note and in two Mem0 scopes, `support` and `sales`. You withdraw it from all three.
The write to `sales` succeeds, but the connection drops before the reply arrives.
**Predict:** after restore answers `restored`, does `sales` hold the price again?

## Before you start

- What will change: a note file, an in-memory fake of Mem0 and a ledger, all temporary
- Runtime: minutes; the runner builds the TypeScript client in a copy of the checkout
- Model cost: none; no model is called
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Node 22.18 or newer
- Backend: fixture. No live Mem0 store is used.
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.mem0-ts.interrupted-scope
```

The runner first runs the [Mem0 withholding
example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/unlearn-mem0-typescript)
unchanged, then the [lab](lab.ts). Expected:

```text
after apply: partly_applied
  file:notes/initech.md: applied
  store:mem0:support: applied
  store:mem0:sales: failed
stores hold the placeholder: support true, sales true
same operation again: replayed true, writes to sales 0
references to keep: withholding W-0000, operation lab-op-1
verify support: not_observed, control control_found
verify sales: not_observed, control control_found
restore answered: restored
after restore: restored
  file:notes/initech.md: restored
  store:mem0:support: restored
  store:mem0:sales: failed
note back: true
price back: support true, sales false
sales still holds the placeholder: true
```

The field that explains the result: the `sales` row of the record. It says `failed`, so restore never looks at it,
and the overall answer is `restored` all the same. The failed scope stays visible only if you read the rows.
A common wrong reading: "failed means nothing changed". Here the store did change. A replay with the same operation
id does not call the store again, so it cannot find out. Do not retry blindly and do not rely on `restored`.

No reconcile step exists at this core version, so this lesson does not retry the interrupted scope.

## Change one thing

Drop the connection before the write lands, not after.

<details><summary>Hint</summary>

The record shows the same word for both. What would you have to look at to tell them apart?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.mem0-ts.interrupted-scope --variant lost-before-write
```

`sales` is `failed` again, but this time the store kept the price and `verify` finds it. The record alone cannot tell
the two cases apart. The [full solution](solution.md) also runs without any interruption.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Recover after a lost reply and overlapping withdrawals](../withdrawal.recovery.lost-reply-and-overlap/README.md), in
Python, for the two recovery defects at this core. To repeat the recovery steps on one file first, take
[Withdraw and restore a local note](../withdrawal.local-note/README.md).
