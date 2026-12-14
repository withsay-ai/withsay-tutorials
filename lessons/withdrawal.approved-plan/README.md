# Bind an approval to a plan

## The situation

A reviewer reads a plan that withholds a pricing clause from one memory store and approves it. Before it is
applied, someone adds a second store to the same draft. Later the applier loses track of whether the call
finished and sends it again.
**Predict:** how many store writes happen when the old approval is used on the changed draft, and how many after
the retry?

## Before you start

- What will change: rows in an in-memory fake of Mem0, and a ledger in a temporary directory
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.approved-plan
```

The [lab script](lab.py) prints, in this order:

```text
refused: invalid_state: the plan changed since it was approved: ...
store writes: 0
applied: applied, mode bound, store writes: 2
approval (declared by the caller; not authenticated): approver finance-lead, ...
retry as chg-412: replayed True, same withholding, store writes: 2
mem0:sales: not_observed, control control_found
mem0:support: not_observed, control control_found
untested: crm-export; status: needs_attention
```

The field that explains the result: `plan_sha256`, carried by the apply. The daemon compares it with the draft as
it is now. `operation_id` is what makes the retry safe: the same id returns `replayed` and writes nothing.
A common wrong reading: `approver finance-lead` is not evidence that anyone in finance approved. It is text the
caller sent. The daemon authenticates nobody, and the label on the recorded line says so.

To name what is resolved: two stores of scope `t-001`, checked at the time of the verify receipts, with the
support hours found on each route. `crm-export` was not tested.

## Change one thing

Name an approver who does not exist.

<details><summary>Hint</summary>

Where would the daemon look the name up?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.approved-plan --variant made-up-approver
```

The apply succeeds with the same two writes, and the made-up name is recorded. If your policy needs a real
approver, your own system has to check the identity before it calls `apply`. The
[full solution](solution.md) also covers an expired approval and a retry under a new id.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Coordinate two stores and a file](../withdrawal.partial-apply/README.md). The approval fields exist in the
TypeScript client too; this lesson has no TypeScript lab.
