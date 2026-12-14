# Add a retrieval route

## The situation

The pinned example checks a fake store. Here the route runs your application's own query, a paged search over a
local SQLite table, next to a saved checkpoint and an archive that cannot be reached. A control, the shipping
terms, sits beside the withdrawn pricing agreement.
**Predict:** the store is corrected and the checkpoint is rebuilt. What is the overall status?

## Before you start

- What will change: a SQLite file and a ledger in temporary directories
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.retrieval-route
```

The [lab script](lab.py) checks three times. The last check reads:

```text
app:notes/tenant-001: not observed (UNVERIFIABLE not_observed, control control_found)
checkpoint:thread-42: not observed (UNVERIFIABLE not_observed, control control_found)
archive:quotes: untested (the archive host is unreachable)
status: incomplete; at least one route was not tested or could not be checked
```

The field that explains the result: `status`. The archive raised, so the application listed it in `unobserved`
instead of sending an empty route, and the check as a whole stays `incomplete`.
A common wrong reading: two routes `not observed` does not resolve the withdrawal. It says what two routes
returned for these queries at that moment.

To call a route resolved you would need: the tenant (`tenant-001`), the route name, a control found on it, a
search you can vouch is complete, and the time of the receipt. To call the withdrawal resolved you would also
need the archive checked. No result covers copies you did not list.

## Change one thing

Remove the control note from the store.

<details><summary>Hint</summary>

The withdrawn sentence is still gone from the store. What shows that the search can return anything at all?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.retrieval-route --variant no-control
```

The store route changes from `not observed` to `incomplete`, rule `route_unproven`. The
[full solution](solution.md) has this and the paged-search case.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Compare route coverage in JS](../withdrawal.route-coverage-js/README.md): the same withdrawal and checkpoint from
TypeScript.
