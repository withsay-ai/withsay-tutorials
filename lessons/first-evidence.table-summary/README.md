# Check a summary against a table

## The situation

A quarterly table gives North revenue as $420,000. A summary uses the right wording and the wrong figure, and a
second sentence says the same thing in other words.
**Predict:** which of the three sentences can the check decide, and which can it not settle?

## Before you start

- What will change: a ledger and a key, in a temporary directory
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py first-evidence.table-summary
```

The runner runs the pinned `summarizer-python` example unchanged, then the [lab script](lab.py). That example checks
prose; the lab brings its own two-row table. Expected:

```text
"North revenue was $420,000"
  VERIFIED (found): found in the supplied source q3.md
  row in the receipt: | North revenue | $420,000 |
"North revenue was $490,000"
  CONTRADICTED (conflict): the supplied source q3.md gives USD 420000, not USD 490000
  row in the receipt: | North revenue | $420,000 |
"North brought in $490,000"
  UNVERIFIABLE (absent): no sentence in the supplied sources states this
```

The field that explains the result: the receipt's `observed.evidence`, a list of source and sentence numbers. It
leads from the verdict to the row.

A common wrong reading: `UNVERIFIABLE` for the paraphrase does not mean the figure is right. The rule found no row
with the sentence's words, so it settled nothing. `VERIFIED` means found in the supplied table, not true.

## Change one thing

Lay the same data out with a region column and a revenue column.

<details><summary>Hint</summary>

Which words does a cell hold by itself, without its headers?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py first-evidence.table-summary --variant column-table
```

All three sentences are `UNVERIFIABLE`, the correct one included. At this version a figure is not looked up by its
row and column headers. Only a row that itself names what the sentence names is matched.
The [full solution](solution.md) has a second variant.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Port a source check](../first-evidence.source-check-typescript/README.md), the same lesson in TypeScript.
