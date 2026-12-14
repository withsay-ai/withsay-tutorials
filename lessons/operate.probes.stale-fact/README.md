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
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py operate.probes.stale-fact
```

The [lab script](run.sh) checks both claims, changes the remote and runs `withsay check` with no text, which probes
the recorded claims again. Expected:

```text
r_0000 main: VERIFIED                  the earlier receipt is still in the ledger
r_0001 release: CONTRADICTED           false from the start; erratum E-0001
r_0003 main: STALE                     the observation changed
r_0004 main: CONTRADICTED              the new verdict
```

The field that explains the result: the STALE receipt. It separates "was true, then changed" from "was never true".
A common wrong reading: the final CONTRADICTED for `main` does not mean the first answer was false. Also note that it
gets no erratum, so a later session is not warned about it. Only the `release` claim is listed by `withsay errata`.

## Change one thing

Let the remote move ahead instead: a colleague pushes a commit on top of yours.

<details><summary>Hint</summary>

Your commit is still there. Can a probe that never fetches know that?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py operate.probes.stale-fact --variant remote-moves-ahead
```

The claim becomes STALE and stays STALE, also after `git fetch`: `check` with no text does not probe a STALE claim
again. Checking the sentence itself gives a new VERIFIED receipt. The [full solution](solution.md) has the details.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Recover after a lost reply and overlapping withdrawals](../withdrawal.recovery.lost-reply-and-overlap/README.md).
This lesson uses the command line only, so there is no other framework to switch to.
