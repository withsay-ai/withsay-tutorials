# Hand a ledger to a new operator

## The situation

One operator keeps a separate scope for each of two customers. In the first, a withholding is half applied, because a
reviewer edited one file after the plan was made. Then the operator rotates that scope's key and leaves.
**Predict:** which key must the next person pass to verify the whole ledger, the first one or the newest?

## Before you start

- What will change: two scopes with their ledgers, keys and vaults, all in a temporary directory
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py operate.handover
```

The [lab script](run.sh) plays both operators. Expected, in this order:

```text
status: partly_applied ... exit 3      one file was withheld, the edited one was left alone
rotated ed25519:... exit 0             the old key moves to keys/retired/
1 incomplete, 1 without an operator    exit 3: the next operator finds the unfinished work
0 incomplete, 0 without an operator    the other scope has none
W-0001: operator sam                   then exit 0: somebody is responsible for it
exit 0 with the first key              rotations are followed from it
exit 4 with only the newest key        earlier entries were signed by a key you did not give
```

The field that explains the result: the last column of `incomplete`, `operator`. `NONE` keeps the command at exit 3.
A common wrong reading: exit 0 after naming an operator does not mean the withholding is finished. It is still
`partly_applied`, and the second file still holds the subject.

Custody here is one key file per scope, readable by its owner only, plus `origin.pub`, the first public key. Keep a
copy of `origin.pub` away from the scope: it is what a later reader has to be given. `check-signer` shows that
signatures verify under the pinned public key. It shows nothing about how the key is held.

The two rehearsals run on synthetic receipts in throwaway scopes, so no production data is needed. Each prints what
it did not establish. The `truncated-tail` drill recovers from a copy it made before the fault; without a copy the
lost entry stays lost.

## Change one thing

Name the operator for an operation id that does not exist, as a typing error would.

<details><summary>Hint</summary>

Does the command that records the name check the id?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py operate.handover --variant wrong-operation-id
```

`managed operator` accepts `W-0010` and exits 0. `managed incomplete` still shows `NONE` and exits 3. Always read the
list again after naming someone. The [full solution](solution.md) has the table.

</details>

Limits: this core has no `restore-backup` drill and the lesson restores no backup and replays no hold. Back up the
scope directory with your own tools and do not count on it until you have restored it yourself.

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Read a bench smoke scorecard](../operate.bench/README.md). These are command line operations, so there is no other
framework to switch to.
