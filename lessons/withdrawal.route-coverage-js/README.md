# Compare route coverage in JS

## The situation

Your support service is in TypeScript and your batch jobs are in Python. Both must report the same withdrawal the
same way. This lesson sends the withdrawal, control and checkpoint of the Python route lesson from TypeScript and
maps each result to what the application shows.
**Predict:** with the store corrected, the checkpoint rebuilt and the archive down, which words can your
application show for each of the three routes?

## Before you start

- What will change: a ledger in a temporary directory; the client and example are copied there and installed
- Runtime: under a minute
- Model cost: none
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Node 22.18 or later
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.route-coverage-js
```

The [lab script](lab.ts) checks three times. Expected, first and last:

```text
version 362f-91b9-281b-73a8, withdrawal 15a1-c201-d4b6-4864: same as in Python
...
app:notes/tenant-001: not observed (UNVERIFIABLE not_observed, control control_found)
checkpoint:thread-42: not observed (UNVERIFIABLE not_observed, control control_found)
archive:quotes: untested (the archive host is unreachable)
status: incomplete; at least one route was not tested or could not be checked
```

The field that explains the result: `rule`. The application shows `leak` for a leak rule, `not observed` for
`not_observed`, `incomplete` for every other rule, and `untested` for a name in `unobserved`.
A common wrong reading: there is no fourth word such as resolved. `status` is `leak`, `not_observed` or
`incomplete`, and none of them is a pass. Equal digests show that both languages declared the same withdrawal.

To name what you checked: tenant `tenant-001`, the two routes, the time of each receipt, and the archive as not
checked.

## Change one thing

Stop vouching that the store search is complete.

<details><summary>Hint</summary>

`retrievalRoute` takes `complete`. Which way does it default, and what can an absence mean without it?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.route-coverage-js --variant unvouched-search
```

The store route changes from `not observed` to `incomplete`, rule `truncated`. The
[full solution](solution.md) has the details.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Bind an approval to a plan](../withdrawal.approved-plan/README.md). The same check in Python:
[add a retrieval route](../withdrawal.retrieval-route/README.md).
