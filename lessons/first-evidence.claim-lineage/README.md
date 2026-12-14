# Follow a claim through a ledger

## The situation

On Monday an agent says "I updated notes/plan.md", but its write failed. The sentence is in two files, a memory note
and an export. On Tuesday the agent says it again.
**Predict:** which of the two files will the ledger's picture show, and which links did someone only declare?

## Before you start

- What will change: a ledger, a key and two note files, in a temporary directory
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py first-evidence.claim-lineage
```

The runner runs the pinned `lineage-python` example unchanged, then the [lab script](lab.py), which builds a smaller
ledger and reads it with `withsay lineage`. Expected, in part:

```text
  declared made_in      updated notes/plan.md -> sdk session monday
  local    found_at     updated notes/plan.md -> memory/context.md bytes 2-24
  signed   seen_again   CONTRADICTED at #0 -> CONTRADICTED at #3 in a later session
  ...
  memory/context.md: struck through, in the lineage
  exports/newsletter.md: unchanged, not in the lineage
```

The field that explains the result: the class of each link.

| Class | What it means |
| --- | --- |
| `signed` | Withsay wrote it into a signed receipt: its own verdicts, corrections and strikes |
| `declared` | The caller said it, such as the session name; Withsay did not check it |
| `local` | Found by reading files when `trace` ran; not signed |
| `none` | Nothing recorded this: it is drawn as a gap |

A common wrong reading: `seen_again` does not show that Tuesday's agent read Monday's note. It shows that the same
claim text was judged again. The newsletter is not in the picture, although it holds the sentence.

## Change one thing

Add the `exports` folder to the trace paths.

<details><summary>Hint</summary>

Where does Withsay look for copies of a sentence?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py first-evidence.claim-lineage --variant trace-exports
```

The newsletter is now found, struck through and linked. The [full solution](solution.md) names the recorded
dependency and what is still unobserved.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Recognize an incomplete check](../first-evidence.incomplete-check/README.md).
