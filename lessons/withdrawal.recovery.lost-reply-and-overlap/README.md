# Recover after a lost reply and overlapping withdrawals

**Warning: known defect.** At core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, restore can leave a placeholder behind
after a lost reply, and can make withdrawn text readable while another withdrawal of it is still open. This lesson
passes by reproducing both. The safe alternative is below; do not rely on `status` alone.

## The situation

A pricing clause is withdrawn from a LangGraph Store. In the first run the write succeeds but its reply is lost. In the
second, the same text is under two withdrawals and one of them is restored.
**Predict:** what does restore do in the first case, and who can read the text in the second?

## Before you start

- What will change: an in-memory store, and temporary ledgers and recovery copies
- Runtime: seconds after setup
- Model cost: none
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12, `langgraph` from the example's lock
- Setup: [set up once](../../labs/_runner/README.md)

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
restore: restored                     F02: restore A while B is open
guarded write of the same text: refused by B, though store k1 can be read
```

The field that explains the result: the recorded action is `failed`, although the store holds the placeholder. Restore
only looks at actions recorded as applied.
A common wrong reading: retrying with the same operation id does not repair it. The retry returns the first result and
calls no connector.

## Safe alternative

- Before apply, keep your own copy of each original, or know the system of record that holds it.
- After `partly_applied`, read the item. If it holds this withdrawal's placeholder and nothing newer, write your copy
  back with the store itself. The withdrawal stays on record as `partly_applied`.
- Before a restore, look for other applied withdrawals over the same store (`withsay.unlearn.show`). The manifest
  holds no text, so keep your own record of what each covers. Restore only when the text may return everywhere.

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

[Tell a stale fact from a false one](../operate.probes.stale-fact/README.md): a recorded verdict can also lag behind
the world. The LangGraph Store connector is the only one tried here.
