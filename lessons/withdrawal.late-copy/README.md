# Find a stale source across agents

## The situation

Finance withdraws a discount schedule. The assistants that quote it are on a list, and an approved plan withholds
the text from their two memory stores. Later somebody remembers a desk assistant with its own store.
**Predict:** you send the old approval again, now with the desk store's connector. What is written to the desk?

## Before you start

- What will change: rows in in-memory fakes of three stores, and a ledger in a temporary directory
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.late-copy
```

The runner first runs the pinned four-agent example unchanged and checks its exit code. The
[lab script](lab.py) then runs a smaller two-round case of its own, with no model. The four-agent run and its
timeline of checks are described in the
[pinned source withdrawal example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/source-withdrawal-python). Expected, in this order:

```text
checked langgraph:desk: leak_marker, control control_found
old approval sent with the desk connector: replayed True, writes to the desk: 0
applied W-0015, follows W-0000: applied, mode bound, 1 destination
langgraph:desk: not_observed, last checked <time>
crm-export: never checked
scope larkspur: not resolved
```

The field that explains the result: `replayed`. Sending `withdraw-18` again is a retry, answered from the record,
and the plan behind it lists two destinations. The desk needed its own preview, digest and `operation_id`.
A common wrong reading: three routes `not_observed` after round two does not close the scope. It is what those
routes returned at that time. `crm-export` was never checked.

Keep the printed lines as the timeline: what was found, when it was checked, and which withholding followed which.
`follows W-0000` is a line the lab writes; `apply` takes no such link. To declare a route resolved you need the scope
(`larkspur`), the route, the time of its last check, a control found on it, a complete search and no newer write
you know of. This lesson restores neither withholding, and each covers only the destinations its plan lists. For two
withholdings over the same item, the [recovery lesson](../withdrawal.recovery.lost-reply-and-overlap/README.md) shows
that restoring one puts nothing back while the other is active.

## Change one thing

Let the desk assistant word the discount differently.

<details><summary>Hint</summary>

What does a route check compare, and what would it do with the same fact in other words?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.late-copy --variant paraphrased-copy
```

The desk route reads `not_observed`, the plan finds nothing to act on, and the note still states the discount. The
[full solution](solution.md) also covers skipping round two.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Stop the wrong cancellation](../actions.protected.wrong-target/README.md) moves on to protected actions. This
lesson has no TypeScript lab.
