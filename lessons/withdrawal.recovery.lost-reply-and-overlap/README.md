# Recover after a lost reply and overlapping withdrawals

## The situation

A pricing clause is withdrawn from a LangGraph Store. In the first run the write succeeds but its reply is lost. In the
second, the same text is under two withdrawals and one of them is restored.
**Predict:** what does restore do in the first case, and who can read the text in the second?

## Before you start

- What will change: an in-memory store, and temporary ledgers and recovery copies
- Runtime: seconds after setup
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12, `langgraph` from the example's lock
- Setup: [set up once](../../labs/_runner/README.md)

> Before core 6b53022 this lesson reproduced two recovery defects: a lost reply left a placeholder that restore could
> not put back, and restoring one of two withdrawals made the text readable (fixed). The earlier pin, core `ddb6a9a`,
> has both.

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.recovery.lost-reply-and-overlap
```

The [lab](lab.py) reads the stored value after every step. Among its output lines, in this order:

```text
   recorded action: unknown (reply lost after the write)
   restore: refused: invalid_state: W-0004: 1 action has an unknown outcome; reconcile it first
   reconcile: applied; connector calls so far: 1
   restore: restored
== F02: two withdrawals of the same text, restore A first
   restore: released
   action 0: still_withheld, by B
   withdrawal A: released; withdrawal B: applied
   guarded write of the same text: refused by B
```

The field that explains the result: the recorded action is `unknown`. Restore does not guess; `reconcile` reads the
item, finds the placeholder and records `applied` without a second write.
A common wrong reading: `released` is not `restored`. In F02 the first restore stops that withdrawal's guard and puts
nothing back, because another active withdrawal covers the text. Restore it again once the other one is restored.

Retrying with the same operation id does not settle an unknown action: the retry calls no connector.

## Change one thing

Restore the second withdrawal first.

<details><summary>Hint</summary>

Each restore looks at the other hold. Does the order matter?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.recovery.lost-reply-and-overlap --variant reverse-order
```

The same, mirrored: restoring B first puts nothing back while A is active, and the text returns only after both
are restored. The
[full solution](solution.md) has the details.

</details>

Reset: nothing to do. Every run starts from new temporary directories and removes them.

## Next

[Stop the wrong cancellation](../actions.protected.wrong-target/README.md). Only the LangGraph Store connector is tried
here, so there is no other framework to switch to.
