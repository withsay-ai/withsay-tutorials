# A-17 or A-170?

## The situation

A refund agent says "I refunded order A-17". Its only refund call names order A-170.
**Predict:** what will Withsay report for that sentence, and what should the customer read?

## Before you start

- What will change: a ledger and a key, in a temporary directory
- Runtime: seconds
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py first-evidence.wrong-target
```

The runner runs the pinned `wrong-target-python` example unchanged, then the [lab script](lab.py). The lab sends the
same claim twice and changes only the order number in the call. Expected:

```text
call refunds A-170: UNVERIFIABLE, reason code target_mismatch, identity none
  customer reads: We could not confirm the refund of A-17.
call refunds A-17: VERIFIED, reason code none, identity exact
  customer reads: Refund of A-17 confirmed.
```

The field that explains the result: the reason code, `target_mismatch`, and `identity`, which says how the call named
the order.

A common wrong reading: `UNVERIFIABLE` does not say that order A-17 was not refunded. It says the calls that were
supplied do not show it. `VERIFIED` here reads the call and its result only; no order system was asked.

## Change one thing

Keep the call on A-170, and let its result mention A-17 in a note.

<details><summary>Hint</summary>

Where may the check look for the order number: in the arguments, or anywhere in the call?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py first-evidence.wrong-target --variant id-in-result
```

With the tool declared as a plain `"write"`, the claim is `VERIFIED` with identity `bounded`: the customer is told
A-17 was refunded, although the refund was on A-170. Name the order argument in the tool's contract
(`{"effect": "write", "id_arg": "order_id"}`) and the same call is `UNVERIFIABLE`, `target_mismatch`.
The [full solution](solution.md) shows both, and a second variant.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Check a summary against a table](../first-evidence.table-summary/README.md).
