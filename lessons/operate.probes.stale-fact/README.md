# Tell a stale fact from a false one

## The situation

"Pushed to origin/main" is true when it is checked. "Pushed to origin/release" is false: one commit never left your
machine. Afterwards someone resets the remote `main` to the commit before yours.
**Predict:** what happens to each receipt, and which claim has an erratum?

## Before you start

- What will change: a temporary repository with a local bare remote, and a ledger
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py operate.probes.stale-fact
```

The [lab script](run.sh) checks both claims, changes the remote and runs `withsay check` with no text, which probes
the recorded claims again. Expected:

```text
r_0000 main: VERIFIED                  true when checked; the receipt stays in the ledger
r_0001 release: CONTRADICTED           false from the start; erratum E-0001
r_0003 main: STALE                     the observation changed
r_0004 main: CONTRADICTED              the new verdict; erratum E-0002
```

`withsay errata` then lists both claims, each as `"<claim>" was false on <date>: <reason>`. The erratum line does not
tell a claim that stopped being true from one that was never true: `main` and `release` read the same way.

The field that explains the result: the earlier receipts for the same claim. `main` has a VERIFIED receipt and then a
STALE one before its CONTRADICTED one, so it was true, then changed. `release` has neither: it was false when first
checked.
A common wrong reading: "was false on <date>" for `main` does not mean the first VERIFIED answer was wrong. Do not
rely on the claim now, and read the receipts to learn what happened.

## Change one thing

Let the remote move ahead instead: a colleague pushes a commit on top of yours.

<details><summary>Hint</summary>

Your commit is still there. Can a probe that never fetches know that?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py operate.probes.stale-fact --variant remote-moves-ahead
```

The claim becomes STALE and gets no erratum: the probe cannot yet decide it. After `git fetch`, `check` with no text
probes the STALE claim again and writes VERIFIED. The [full solution](solution.md) has the details.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Recover after a lost reply and overlapping withdrawals](../withdrawal.recovery.lost-reply-and-overlap/README.md).
This lesson uses the command line only, so there is no other framework to switch to.
