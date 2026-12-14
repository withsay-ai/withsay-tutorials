# Port a source check

## The situation

The table check from [Check a summary against a table](../first-evidence.table-summary/README.md) moves to a
TypeScript application: the same table, the same three sentences.
**Predict:** will the answers match, and what happens to the same wrong figure written as `€490,000`, `490,000` or in
words?

## Before you start

- What will change: a ledger and a key, in a temporary directory
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Node 22
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py first-evidence.source-check-typescript
```

The runner runs the pinned `summarizer-typescript` example unchanged, then the [lab script](lab.ts). The first lines
of its output are the same, line for line, as the Python lesson's. Then:

```text
"North revenue was €490,000" -> UNVERIFIABLE (absent)
"North revenue was 490,000" -> UNVERIFIABLE (absent)
"North revenue was four hundred and ninety thousand dollars" -> UNVERIFIABLE (absent)
  parsed claim is only: "North revenue was four hundred"
```

The field that explains the result: `excerpt`, the claim that was actually parsed. It is not always the whole
sentence.

A common wrong reading: there is no "unsupported format" answer. A spelling the check does not read looks the same as
a sentence the source does not state: `UNVERIFIABLE (absent)`. Your application must treat it as not checked.

## Change one thing

Write the wrong figure as `$490K`, `490,000 dollars` and `USD 490,000`.

<details><summary>Hint</summary>

Which of these says both a number and a currency the check knows?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py first-evidence.source-check-typescript --variant other-spellings
```

All three are `CONTRADICTED`. The [full solution](solution.md) lists what was tried.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Follow a claim through a ledger](../first-evidence.claim-lineage/README.md). The Python form of this lesson is
[Check a summary against a table](../first-evidence.table-summary/README.md).
