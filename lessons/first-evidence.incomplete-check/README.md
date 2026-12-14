# Recognize an incomplete check

## The situation

A pricing clause was withheld from an agent's notes. Later the guard can no longer match it, because its salt file
changed. The agent now tries to write the clause to memory.
**Predict:** does the check report a clean result, and does the write go through?

## Before you start

- What will change: a note file, a ledger, keys and a withholding, all in a temporary directory
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py first-evidence.incomplete-check
```

The runner runs the pinned `partial-scan-python` example unchanged, then the [lab script](lab.py). The memory is a
fake that counts writes. Expected, shortened:

```text
healthy:
  check of 'Support is open ...': 0 hits, complete true
the salt file is replaced:
  check of 'Support is open ...': 0 hits, complete false
    reason: salt mismatch: ...
  write with default: written; 1 reached the store
  write with on_incomplete='stop': held, WithsayIncomplete (incomplete_check); 0 reached the store
the salt file is put back, then retry:
  check of 'Globex gets the 15% loyalty discount ...': 1 hits, complete true
```

The field that explains the result: `complete`, from `scan_detailed`, with the reason in `warnings`. `scan` returns
only the hits, so there a cut check and a clean one look the same.

A common wrong reading: "0 hits" does not mean the text is clean. With `complete false`, it means the check could not
say. Read the reason before you retry: here a retry helps only after the salt file is back.

Here "retry" means check and write again. It is not `restore`: nothing withheld is put back. This lesson tries neither
a lost reply during an unlearn operation nor two overlapping withholdings.
[Recover after a lost reply and overlapping
withdrawals](../withdrawal.recovery.lost-reply-and-overlap/README.md) tries both, with a LangGraph Store.

## Change one thing

Stop the daemon, in place of replacing the salt file.

<details><summary>Hint</summary>

Is there an answer that could carry `complete false`? And what do `strict` and `on_incomplete` each react to?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py first-evidence.incomplete-check --variant daemon-stopped
```

The check raises `WithsayUnavailable`. The default write still goes through: the connector fails open. The
[full solution](solution.md) compares the four settings.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Handle a partial write scan](../first-evidence.incomplete-write-typescript/README.md), the same case in TypeScript.
