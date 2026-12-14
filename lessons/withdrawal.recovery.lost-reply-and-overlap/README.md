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

> **Known defect at this core.** Restore can leave a placeholder behind after a lost reply, and can make withdrawn
> text readable while another withdrawal of it is still open. This lesson passes by reproducing both; do not rely on
> `status` alone.
>
> **Safe alternative.** Keep your own copy of each original before apply, or know the system of record that holds it.
> After `partly_applied`, read the item. If it holds this withdrawal's placeholder and nothing newer, write your copy
> back with the store itself, then call `restore(..., release_only=True)`; until then the guard still refuses the text.
> Before a restore, look for other applied withdrawals over the same store (`withsay.unlearn.show`). The manifest holds
> no text, so keep your own record of what each covers. Restore only when the text may return everywhere.

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.recovery.lost-reply-and-overlap
```

The [lab](lab.py) reads the stored value after every step. Expected, in this order:

```text
restore: restored                     control: the ordinary case works
apply: partly_applied                 F01: the write did happen
restore: refused: ... nothing to restore
store k1: [withheld W-0004 #0]        the placeholder is left behind
refused by W-0004                     your copy is back, but the guard still refuses the text
restore, release only: released       then the guard accepts it again
restore: restored                     F02: restore A while B is open
guarded write of the same text: refused by B, though store k1 can be read
```

The field that explains the result: the recorded action is `failed`, although the store holds the placeholder. Restore
only looks at actions recorded as applied.
A common wrong reading: retrying with the same operation id does not repair it. The retry returns the first result and
calls no connector.

## Change one thing

Restore the second withdrawal first.

<details><summary>Hint</summary>

Neither restore looks at the other hold. Does the order matter?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.recovery.lost-reply-and-overlap --variant reverse-order
```

The same defect, mirrored: `k2` is readable while withdrawal A still refuses the text. The
[full solution](solution.md) has the details.

</details>

Reset: nothing to do. Every run starts from new temporary directories and removes them.

## Next

[Stop the wrong cancellation](../actions.protected.wrong-target/README.md). Only the LangGraph Store connector is tried
here, so there is no other framework to switch to.
