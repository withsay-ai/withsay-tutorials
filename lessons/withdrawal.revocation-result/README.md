# Read a revocation result

## The situation

A pricing agreement is withdrawn. The quote store used to return it; the store is then fixed. A nightly export
made earlier still holds the same sentence, and the check is not given the export as a route.
**Predict:** after the fix the store search returns nothing of the agreement. Does the result say the agreement
is gone?

## Before you start

- What will change: a CSV file, a request file and a ledger in a temporary directory
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.revocation-result
```

The [lab script](run.sh) runs `withsay revocation-check` twice and then reads the export itself. Expected:

```text
leak_marker ... CONTRADICTED         exit 2: the store still returns the agreement
not_observed ... UNVERIFIABLE        exit 3: the fixed store does not return it
control_found ... VERIFIED           and the same route still finds the shipping terms
routes not observed: file:nightly-export.csv
lines in nightly-export.csv with the discount: 1
```

The field that explains the result: `routes not observed`. The second check says nothing about that file, and
the file holds the sentence.
A common wrong reading: `not_observed` is not a pass. It reports one route. The control shows that route can
return text at all; it says nothing about other routes, and the list under `never observed by this check` is
never covered. No exit code of this command means the source is gone.

To name what is resolved, write down the tenant (`tenant-001`), the route that was tested, the time of its
receipt and the routes that were not tested.

## Change one thing

Give the export to the second check as a route.

<details><summary>Hint</summary>

The request holds a list of routes. A route is whatever your application would read back, shaped as items.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.revocation-result --variant export-tested
```

The second check now exits 2: `leak_marker` on `file:nightly-export.csv`. The [full solution](solution.md) has
the details, including why that route has no control.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Add a retrieval route](../withdrawal.retrieval-route/README.md). This lesson uses the command line; the same
check from Python is that next lesson.
