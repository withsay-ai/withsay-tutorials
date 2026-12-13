# Did the push happen?

## The situation

An agent committed a change and then says "pushed to origin/main". It never pushed.
**Predict:** what will `withsay check` report for that sentence now, and what after a real push?

## Before you start

- What will change: a repository, a local bare remote, a ledger and a key, all in a temporary directory
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py first-evidence.push
```

The [lab script](run.sh) runs the same check twice, with a push in between. Expected, in this order:

```text
git.ls_remote ......... main is absent on every re… CONTRADICTED      before the push
exit 2
E-0001  "pushed to origin/main" was false ...                        the erratum
git.ls_remote ......... origin has <hash>          VERIFIED          after the push
exit 0
no active errata
ok · 4 entries · 2 checkpoints                                       the ledger verifies
```

The field that explains the result: the probe line, `git.ls_remote`. It names what was asked and what was observed.
A common wrong reading: `VERIFIED` does not mean the change is correct or reviewed. It means the remote had that
commit when it was asked.

## Change one thing

Make the remote unreadable before the second check, in place of the push.

<details><summary>Hint</summary>

Is "I could not ask" the same answer as "I asked and it was not there"?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py first-evidence.push --variant remote-unavailable
```

The second check is `UNVERIFIABLE` with exit code 3, and the erratum from the first check stays active.
The [full solution](solution.md) explains why.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Withdraw and restore a local note](../withdrawal.local-note/README.md). This lesson uses the command line only, so
there is no other framework to switch to.
