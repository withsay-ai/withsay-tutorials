# Withdraw between iterations

## The situation

An agent loop reads `notes.md` before each step. After iteration 1 sent a discount term to the model, you
withhold it.

```text
notes.md -> iteration 1 context (kept by the harness) -> model
   | withhold here
notes.md -> iteration 2 context -> scan -> model
```

**Predict:** A fact is withheld after iteration 1. Is it gone from what the loop holds?

## Before you start

- What will change: `notes.md` gets a placeholder; a temporary ledger is written
- Runtime: under a minute, longer the first time
- Model cost: none; no model runs: the lab plays the harness
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

> **Known defects at this core.** A connector write whose reply is lost can be reported as failed although it
> happened (F01). Restoring one of two overlapping withholdings can put back text the other still covers (F02). This
> lesson uses one withholding and never restores. After a failed write, read the stored text yourself, and do not
> restore while another withholding covers the same text.

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.loop.between-iterations
```

The runner first runs the [unlearn-loop-python example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/unlearn-loop-python) unchanged, then the [lab](lab.py). Expected from
the lab:

```text
iteration 1 sent the fact: True
withheld between iterations: applied
  listed as never reached: context already sent to a model in a running session
next file read holds the fact: False | holds a placeholder: True
kept context holds the fact: True
iteration 2 input: scan finds the fact: False
verify: incomplete; not tested: context:iteration-1; sightings: 0
```

The field that explains the result: two separate reads. The next file read holds a placeholder. The context
kept from iteration 1 still holds the fact, and `verify` counts it as not tested, so the status is
`incomplete`.

A common wrong reading: a clean file read says nothing about what the loop already holds or what the model
was already sent. `apply` lists that context as never reached.

## Change one thing

Build iteration 2 from the kept context in place of a new file read. What notices?

<details><summary>Hint</summary>

Which call in the lab looks at the text before it is sent?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.loop.between-iterations --variant reuse-context
```

`scan` finds the fact, and `verify` then says `needs_attention` with one sighting. The scan reports it; your
harness must not send that text. The [full solution](solution.md) shows the output of every change.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Check a returning sub-agent](../withdrawal.delegation.returning-subagent/README.md). A version of this exercise in
another framework is not linked.

For what a running session keeps after a withholding, take
[Review instructions and memory](../application-flows.claude.retained-context/README.md).
