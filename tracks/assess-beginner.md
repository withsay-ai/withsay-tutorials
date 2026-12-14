# Beginner completion test

For someone with no Withsay experience. Choose the recorded route on [the front page](../README.md), or
[install the CLI](../labs/_runner/README.md).

## The path

1. Predict the result, then run the Git exercise: [Did the push happen?](../lessons/first-evidence.push/README.md)
2. Read a receipt: which probe ran, what it observed, which verdict follows.
3. Correct a claim: [Withdraw and restore a local note](../lessons/withdrawal.local-note/README.md)
4. Identify the limits of the evidence: [A-17 or A-170?](../lessons/first-evidence.wrong-target/README.md) and
   [Follow a claim through a ledger](../lessons/first-evidence.claim-lineage/README.md)

## The test

Explain why an unpushed branch was contradicted, and why an unavailable remote means something different.

Run both cases, or read them in the [recorded run](../lessons/first-evidence.push/transcript.txt):

```sh
python3 scripts/run_lesson.py first-evidence.push
python3 scripts/run_lesson.py first-evidence.push --variant remote-unavailable
```

Write your two explanations before you open the next section.

<details><summary>A complete answer names</summary>

- **Contradicted:** the remote was asked, it answered, and the branch was not there. That is an observation against
  the claim. The check exits 2 and records an erratum.
- **Unverifiable:** the remote could not be read, so nothing was observed either way. The check exits 3. It does not
  say the push is missing, and it does not clear the earlier erratum.
- **The limit:** even a later `VERIFIED` says only that the remote had that commit when it was asked.

</details>
