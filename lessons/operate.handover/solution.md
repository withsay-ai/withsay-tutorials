# Solution: Hand a ledger to a new operator

The variant changes one argument in [run.sh](run.sh): `--op W-0010` in place of `--op W-0001`.

| Command | Right id | Mistyped id |
| --- | --- | --- |
| `managed operator --op ... --name sam` | exit 0 | exit 0 |
| `managed incomplete --scope acme` | `operator sam`, exit 0 | `operator NONE`, exit 3 |

At the pinned core the name is a label written to `operators.json`; the id is not checked against the ledger. The
command that reads the list is the one that tells the truth.

For the handover itself the next operator needs:

1. the scope root, to run `managed list` and `managed incomplete` for every scope;
2. each scope's `keys/origin.pub`, which `withsay verify --key` follows through later rotations;
3. the vault, without which a withholding cannot be restored;
4. to know that `partly_applied` work is still open after it has an owner.

To confirm it in code, the lab runs `incomplete` after naming the operator and requires exit 3 for the wrong id.
