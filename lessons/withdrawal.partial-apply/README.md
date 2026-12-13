# Coordinate two stores and a file

## The situation

One approved plan withholds a pricing clause from a notes file, a Mem0 store and a LangGraph store. The file and
the first store change. Then the connection to the second store is refused.
**Predict:** the connection comes back and you retry with the same `operation_id`. What is sent, and may you close
the ticket?

> Warning: at the pinned core a retry does not send unfinished writes, and a connector exception is reported as
> `failed` even when the write may have landed. Read the destination yourself before you act on `failed`.

## Before you start

- What will change: a notes file, rows in in-memory fakes of the two stores and a ledger, all temporary
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.partial-apply
```

The [lab script](lab.py) applies, retries, checks and then covers the remaining copy. Expected, in this order:

```text
apply inc-7: partly_applied
  2 store:langgraph:ops.u1: failed (store connection refused)
retry inc-7 with the connection back: replayed True, new store writes: 0
  store:langgraph:ops.u1: leak_marker, control control_found
not complete: W-0000 is partly_applied; open: store:langgraph:ops.u1; owner: memory on-call
new plan, applied as inc-7-follow-up: applied
  store:langgraph:ops.u1: not_observed, control control_found
first record: partly_applied, unchanged; follow-up W-0012 belongs in the ticket
```

The field that explains the result: the per-action `state` in the record, not the plan's overall status. It names
the destination that is still open.
A common wrong reading: `replayed True` does not mean the retry finished the work. It means the daemon had already
seen this `operation_id` and did nothing again.

Recovery has an owner in your records, not in Withsay. Write down the open destination, who owns it, the first
withholding and the follow-up. The affected scope is `t-001` in three destinations; `crm-export` was never tested.

Do not restore `W-0000` while the follow-up is active. At the pinned core, restoring the first of two withholdings
of one text puts that text back in the destinations the first one changed.

## Change one thing

Let the second store write, and lose only its reply.

<details><summary>Hint</summary>

The connector raises in both cases. What can the caller know from an exception?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.partial-apply --variant lost-reply
```

The record says `failed`, the store holds the placeholder, and `restore` reports `restored` while that store keeps
the placeholder. The [full solution](solution.md) walks through it.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Find a stale source across agents](../withdrawal.late-copy/README.md). This lesson has no TypeScript lab.
