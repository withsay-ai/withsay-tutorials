# Withdraw and restore a local note

## The situation

A note and a CSV export both state a discount that was never approved. You withdraw it from your notes.
**Predict:** which copies change, what can a check afterwards show, and can you get the original back?

## Before you start

- What will change: two files in a temporary `notes/` folder, a ledger and a recovery copy
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.local-note
```

The [lab script](run.sh) previews, applies, verifies with a control fact and restores. Expected, in this order:

```text
found, not reached: file:notes/export.csv: ...        the preview names the copy it will skip
preview changed nothing
The [withheld W-0000 #0] applies to every renewal     apply, exit 3 because one copy was not reached
not_observed ... UNVERIFIABLE                         the tested route no longer returns it
control_found ... VERIFIED                            and that route still finds other text
notes/pricing.md is byte-identical to the original    restore
```

The field that explains the result: `found, not reached`. It is why `apply` exits 3 and the status of the check is
`needs_attention`.
A common wrong reading: `not_observed` does not mean the discount is gone. It means one tested route did not return
it. The CSV export still states it, and so may anything that read the note earlier.

## Change one thing

Keep no recovery copy.

<details><summary>Hint</summary>

The preview is the last moment to choose. Where would the original come from afterwards?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.local-note --variant no-recovery
```

The note is withheld as before, and `restore` refuses with exit code 64. The [full solution](solution.md) has the
details. Try this only on data you can afford to lose.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Stop the wrong cancellation](../actions.protected.wrong-target/README.md). This lesson uses the command line only,
so there is no other framework to switch to.
