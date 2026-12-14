# Trace a paraphrased copy

## The situation

A pricing memo is withdrawn. A memory already restates it in other words and carries the memo's version id in
`source_version`. After the hold, another reworded copy is written. **Predict:** what still finds the copy?

## Before you start

- What will change: an in-memory store, and a ledger of a local daemon in a temporary directory
- Backend: fixture, the example's in-memory fake of `mem0.Memory`; no live provider
- Runtime: under a minute, longer the first time
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)
- Known defects at this version: if the reply to an apply or restore is lost, the action is recorded as failed although
  the store may have changed, so read the item before you act again. Restoring one of two holds on the same text can
  leave a placeholder behind or make the text readable while the other hold is active, so keep one active hold per item.

## Run it

```sh
python3 scripts/run_lesson.py memory.mem0.paraphrased-copy
```

The runner first runs the [version recheck
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/version-recheck-python)
unchanged, then the [lab](lab.py). Expected:

```text
backend: fixture (the example's in-memory fake of mem0.Memory); not a live provider
plan: found m1 by tag; its words do not contain the memo's marker
apply: applied; m1 holds the placeholder
reworded copy through the connector's add: refused yes
reworded copy m3 is in the store, with the version tag
recheck: CONTRADICTED leak_tagged; status found
  the tested route store:mem0:u1 returned 1 item tagged with the withdrawn version
```

The field that explains the result: `source_version`. The words changed, but the tag travelled, so the connector's
`add` refused the copy and the recheck found the one another writer stored.
A common wrong reading: this is not paraphrase detection. It detects a reference to a version.

## Change one thing

Write the same reworded copy without the version tag.

<details><summary>Hint</summary>

Neither the marker nor the memo's text is in the copy. What is left to match?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py memory.mem0.paraphrased-copy --variant untagged
```

The `add` accepts it and the recheck says `UNVERIFIABLE`: absence shows nothing. Carry `source_version` through every
pipeline step that rewrites text. The [full solution](solution.md) also adds a competing edit.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

This is the last memory lesson. To go back to the basics of a hold and its restore, take
[withdraw and restore a local note](../withdrawal.local-note/README.md).
