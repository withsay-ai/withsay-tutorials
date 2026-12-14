# Handle a partial write scan

## The situation

The case of [Recognize an incomplete check](../first-evidence.incomplete-check/README.md), in TypeScript: the guard
cannot match a withheld pricing clause, and a memory write holds that clause.
**Predict:** which of default, `onIncomplete: 'stop'` and `strict: true` hold the write?

## Before you start

- What will change: a note file, a ledger, keys and a withholding, all in a temporary directory
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Node 22
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py first-evidence.incomplete-write-typescript
```

The runner runs the pinned `partial-scan-typescript` example unchanged, then the [lab script](lab.ts). The memory is
a fake that counts writes. Expected, shortened:

```text
the salt file is replaced:
  write with default: written; 1 reached the store
  write with onIncomplete="stop": held, WithsayIncomplete (incomplete_check); 0 reached the store
    why: scan warning: salt mismatch: ...
  write with strict=true: written; 1 reached the store
the salt file is put back, then retry:
  write with default: held, WithsayStruck (struck); 0 reached the store
```

The field that explains the result: the error's class and `code`. `incomplete_check` says the check could not finish;
`struck` says it finished and found withheld content.

A common wrong reading: `strict: true` does not mean "only checked writes". It re-raises daemon errors, and here the
daemon answered.

This lesson tries neither a lost reply during an unlearn operation nor two overlapping withholdings. [Recover after a
lost reply and overlapping withdrawals](../withdrawal.recovery.lost-reply-and-overlap/README.md) tries both, in Python
with a LangGraph Store.

## Change one thing

Stop the daemon, in place of replacing the salt file.

<details><summary>Hint</summary>

With no daemon there is a daemon error and also a check that did not run. Which error wins when both settings are on?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py first-evidence.incomplete-write-typescript --variant daemon-stopped
```

With both settings, TypeScript raises `WithsayUnavailable`; the Python connector raises `WithsayIncomplete`.
The [full solution](solution.md) compares them.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

Compare with the Python form, [Recognize an incomplete check](../first-evidence.incomplete-check/README.md).
