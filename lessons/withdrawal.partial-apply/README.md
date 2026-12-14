# Coordinate two stores and a file

## The situation

One approved plan withholds a pricing clause from a notes file, a Mem0 store and a LangGraph store. The file and
the first store change. Then the connection to the second store is refused.
**Predict:** the connection comes back and you retry with the same `operation_id`. What is sent, and may you close
the ticket?

> Warning: a retry with the same `operation_id` does not send an action whose outcome is unknown. A connector
> exception is recorded `unknown`, whether or not the write landed, until `reconcile` reads the destination.

## Before you start

- What will change: a notes file, rows in in-memory fakes of the two stores and a ledger, all temporary
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.partial-apply
```

The [lab script](lab.py) applies, retries, checks and then reconciles. Among its output lines, in this order:

```text
apply inc-7: partly_applied
  2 store:langgraph:ops.u1: unknown (store connection refused)
retry inc-7 with the connection back: replayed True, new store writes: 0
  store:langgraph:ops.u1: leak_marker, control control_found
not complete: W-0000 is partly_applied; open: store:langgraph:ops.u1; owner: memory on-call
reconcile W-0000: applied, new store writes: 1
check W-0000: status needs_attention; untested: crm-export
  store:langgraph:ops.u1: not_observed, control control_found
  found, not reached: history:langgraph:ops.u1:history, history:mem0:u1:history
```

The field that explains the result: the per-action `state` in the record, not the plan's overall status. It names
the destination that is still open. `reconcile` read that destination, found the clause and sent the write again.
A common wrong reading: `replayed True` does not mean the retry finished the work. It means the daemon had already
seen this `operation_id`.

May you report it done? Report the withholding as applied, not the text as gone. The last check still says
`needs_attention`: the history of both stores was found and not reached, and `crm-export` was never tested.

Recovery has an owner in your records, not in Withsay. Write down the open destination, who owns it and the
withholding id. The affected scope is `t-001` in three destinations.

Do not apply again under a new `operation_id` while an action is unknown
([core runbook](https://github.com/withsay-ai/withsay-docs/blob/d51c6684411e6b1264eead688dacb3e629a22e88/ops/RUNBOOK.md)). A second hold over the same text also keeps a restore of the first from putting
it back while the second is active, as the
[recovery lesson](../withdrawal.recovery.lost-reply-and-overlap/README.md) shows.

Before core 6b53022 a connector exception was recorded `failed` and this lesson needed a second plan (fixed).

## Change one thing

Let the second store write, and lose only its reply.

<details><summary>Hint</summary>

The connector raises in both cases. What can the caller know from an exception?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.partial-apply --variant lost-reply
```

The record says `unknown` and the store holds the placeholder. `reconcile` settles it without a write, and
`restore` puts the clause back in all three destinations. The [full solution](solution.md) walks through it.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Find a stale source across agents](../withdrawal.late-copy/README.md). This lesson has no TypeScript lab.
