# Write an adapter for your own store

## The situation

You keep text in a store that withsay has no connector for. Its API answers a write with "completed", "accepted",
"rejected" or, sometimes, nothing at all, and its search index updates late. You write the connector.
**Predict:** if the provider answers `202 Accepted` and your adapter reports the removal as done, will the hold say
`applied`?

> Warning: at the pinned core, a reply lost after the provider committed leaves the hold `partly_applied` for good.
> Retrying with the same `operation_id` does not settle it, and there is no `reconcile` or `unknown` state. Read the
> store itself before you believe either answer.

## Before you start

- What will change: a made-up store in memory, short-lived daemons and a copy of the TypeScript client, all temporary
- Runtime: under a minute
- Model cost: none
- Network: package installs for the TypeScript client during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12, Node 22.18 or newer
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
| `accepted` | read back is still the old text: `failed` | `partly_applied`, `kept=2/2`; stays so after the provider finishes |
| `rejected` | `failed` | `partly_applied`, `kept=2/2` |
| `partial` | one item each way | `partly_applied`, `kept=1/2` |
| `lost-reply` | the call raises: `failed` | `partly_applied` although `kept=0/2` |
| `duplicate-retry` | same `operation_id` again | no new provider write; the replay answers `partly_applied`, `show` says `applied` |
| `delayed-index` | search returns old text until reindexed | `found`, then `incomplete` |
| `daemon-up`, `daemon-down` | a structured claim and its trace | `deliver`, then `hold` with the fallback message |

The field that explains the result: the outcome `state` your `remove` returns. The daemon records it as the caller's
report (`basis: caller_reported`); it does not ask your provider.
A common wrong reading: `verify=incomplete` is not a failure and not a clean bill. Your adapter cannot prove that a
search returned everything, so it never marks the route complete, and the best answer is "not shown empty".

Name what your adapter cannot do. This one replaces text only: no delete, no vector column, no complete search, and no
reconcile after a lost reply. Where you need those, keep the hold open and check the store by other means.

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

[Compare a retry with protected delivery](../actions.protected.wrong-target/README.md). This lesson already runs in both
Python and TypeScript.
