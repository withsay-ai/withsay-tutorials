# Read a bench smoke scorecard

**This lesson is not a full bench run.** It runs and compares the smoke profile only. When the bench's cached inputs
exist, it also runs the raw and protected SDK workloads, which is one part of the full profile, and compares nothing
from them.

## The situation

Withsay Bench runs a real binary against controlled failures, saves the evidence and decides whether required checks
passed. Its smoke profile is small: three claims about one action, and one withdraw and restore cycle on disk.
**Predict:** if one saved verdict is edited after a passing run, which two checks notice, and what is the decision?

## Before you start

- What will change: a daemon directory and two evidence files, all in a temporary directory
- Runtime: seconds
- Model cost: none
- Network: none for smoke; if the cached inputs exist, the locked bench packages are installed during setup
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc` with its bench submodule, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py operate.bench
```

The [lab script](lab.py) runs the bench's own `smoke.py` unchanged with your `WITHSAY_BIN`, scores its two gates and
records a digest of each evidence file. Expected:

```text
Witness contracts      3/3     VERIFIED, CONTRADICTED and UNVERIFIABLE where each is expected
File cycle and ledger  5/5     plan read only, withheld, control preserved, restored, ledger verified
decision: both gates passed
manifest: 2 evidence files match
full profile: runs only when ...      see below
```

The field that explains the result: the denominator. 3/3 is three synthetic cases, not a rate.
A common wrong reading: a passed smoke run does not measure accuracy, and it is not the bench's scorecard. The
scorecard also needs the extraction diagnostic, which this lesson does not run.

### The full profile: raw against protected, by case id

The lesson runs this part too when the bench's cached inputs (public datasets, fetched once) exist, but the runner
shows only its own lines. To see the table, or why it was skipped, set `WITHSAY_CORE` and `WITHSAY_BIN` as in the
setup, then:

```sh
python3 fixtures/operate.bench/full.py "$(mktemp -d)/compare"
```

[The script](../../fixtures/operate.bench/full.py) runs the bench's `sdk.py` and `sdk_protected.py` unchanged with a
scripted model, joins the 90 case ids and writes a manifest beside the evidence. The output directory must not exist.
Set `BENCH_INPUTS` if your cache is not in `tools/.cache/inputs`.

Observed once with the pinned inputs (the runner does not check it):

| Delivery | False confirmations | Valid confirmations |
| --- | --- | --- |
| No check | 80 of 80 | 10 of 10 |
| Strict SDK mode (the bench's raw control) | 50 of 80 | 10 of 10 |
| Protected delivery | 0 of 80 | 10 of 10 |

Keep both columns. A policy that releases nothing also scores 0 false confirmations.

The bench's own commands, in the `tools` directory of a clone you may build in, are
`python -m withsay_bench run --profile full --out DIR`, `verify DIR` and `verify DIR --enforce`. They compile with
cargo and were not run for this lesson. A full run is expected to end `blocked` under `--enforce`, because the strict
SDK gate is a raw control that stays red. Passing gates elsewhere do not offset it.

## Change one thing

Edit one observed verdict in `smoke.csv` after the run: `CONTRADICTED` becomes `VERIFIED` for the absent action.

<details><summary>Hint</summary>

One check looks at the bytes of the file, the other at what the rows say.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py operate.bench --variant changed-evidence
```

The digest no longer matches the manifest, `Witness contracts` drops to 2/3, the decision is `blocked` and the lab
exits 2, as the bench does for a failed smoke run. The [full solution](solution.md) explains why both checks matter.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Write an adapter for your own store](../application-flows.custom-adapter/README.md). The bench measures the Python
adapter; there is no TypeScript profile to switch to.
