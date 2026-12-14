# Write an adapter for your own store

## The situation

You keep text in a store that withsay has no connector for. Its API answers a write with "completed", "accepted",
"rejected" or, sometimes, nothing at all, and its search index updates late. You write the connector.
**Predict:** if the provider answers `202 Accepted` and your adapter reports the removal as done, will the hold say
`applied`?

> Warning: a write whose outcome your adapter cannot know is `unknown`, not `failed`. The hold stays `partly_applied`
> until `reconcile` reads the store. Before core 6b53022 a lost reply was recorded `failed` (fixed).

## Before you start

- What will change: a made-up store in memory, short-lived daemons and a copy of the TypeScript client, all temporary
- Runtime: under a minute
- Model cost: none
- Network: package installs for the TypeScript client during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12, Node 22.18 or newer
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.custom-adapter
```

The [lab script](lab.py) runs the cases of [cases.json](../../fixtures/application-flows.custom-adapter/cases.json)
against a Python adapter, then against the [TypeScript one](../../fixtures/application-flows.custom-adapter/adapter.ts),
and requires the two sets of rows to be identical. `kept` counts the items where the provider still holds the subject.

| Case | What the adapter maps | Expected |
| --- | --- | --- |
| `completed` | read back equals the placeholder: `applied` | `applied`, `kept=0/2`, restorable |
| `accepted` | read back is still the old text: `unknown` | `partly_applied`, `kept=2/2`, until a later `reconcile` |
| `rejected` | `failed` | `partly_applied`, `kept=2/2` |
| `partial` | one item each way | `partly_applied`, `kept=1/2` |
| `lost-reply` | the call raises: `unknown` | `partly_applied` although `kept=0/2`; `restore` is refused at first |
| `duplicate-retry` | same `operation_id` again | no new provider write; the replay answers `applied` |
| `delayed-index` | search returns old text until reindexed | `found`, then `incomplete` |
| `daemon-up`, `daemon-down` | a structured claim and its trace | `deliver`, then `hold` with the fallback message |

The field that explains the result: the outcome `state` your `remove` returns. The daemon records it as the caller's
report (`basis: caller_reported`); it does not ask your provider.
A common wrong reading: `verify=incomplete` is not a failure and not a clean bill. Your adapter cannot prove that a
search returned everything, so it never marks the route complete, and the best answer is "not shown empty".

## What to do with an unknown action

1. Keep the hold. Do not release it, and do not apply again under a new `operation_id` (the
   [core runbook](https://github.com/withsay-ai/withsay-docs/blob/37f9ba81380376a4d85fc7a24018be66b53c9d23/ops/RUNBOOK.md) says the same).
2. Call `reconcile(client, id, connectors)`. It asks your adapter's `read` what the item holds. The placeholder
   settles the action as `applied` with no write. The original text means `remove` is called again.
3. So wait until the provider has finished what it queued. In the `accepted` case, `reconcile` at once sends both
   writes a second time (`new-writes=2`); after the provider finishes, it writes nothing and settles the hold.
4. A restore write with no reply is `unknown` too. In the `lost-reply` case `restore` answers `partly_restored` with
   both items back, and a second `reconcile` settles it as `restored`.

If `read` cannot tell, the action stays unknown. The runbook covers declaring an outcome by hand; this lesson does not
run that.

Name what your adapter cannot do. This one replaces text only: no delete, no vector column and no complete search.
Where you need those, keep the hold open and check the store by other means.

One porting difference: a hand-built trace in TypeScript needs `error: null` on each successful call. An absent
`error` is read as a failed call, so the decision is `hold` with `call_rejected`.

## Change one thing

Let the adapter report a `202 Accepted` as `applied` without reading the item back.

<details><summary>Hint</summary>

Who checks the store: the daemon, or your code?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.custom-adapter --variant no-readback
```

The `accepted` row becomes `apply=applied` while `kept=2/2`. Only `verify`, through your search route, still says
`found`. The [full solution](solution.md) has the rule to follow.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Stop the wrong cancellation](../actions.protected.wrong-target/README.md). This lesson already runs in both
Python and TypeScript.
