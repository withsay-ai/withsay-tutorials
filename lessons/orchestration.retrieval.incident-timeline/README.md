# Build a support incident timeline

## The situation

A support answer quotes the refund policy and says "I refunded order A-17". The refund call failed. A
ticket note already holds both sentences.

```text
policy text ----> answer check <---- tool calls (refund_order: error)
                       |
                       v
ticket note MEMORY.md: strike the lines found false -> the next session is told
```

**Predict:** One answer quotes the policy correctly and claims a refund that failed. Which lines of the note change?

## Before you start

- What will change: `MEMORY.md` and a ledger, both in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the answer is fixed text
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py orchestration.retrieval.incident-timeline
```

The runner first runs the [support-rag-python example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/support-rag-python) unchanged, then the [lab](lab.py). Expected from
the lab:

```text
1. answer checked
   CONTRADICTED all_failed: 'I refunded order A-17'
   VERIFIED found: 'Refunds are available within 30 days of delivery.'
2. note before the strike: refund claim present
3. note after:
   # Ticket A-17
   Refunds are available within 30 days of delivery.
   ~~I refunded order A-17.~~ [ERRATUM E-0001: refund_order returned an error: "payment API 503";
      receipt sha256:<hash>…]
4. a new session is told about the refund claim: True
   and about the policy sentence: False
ledger verify exit: 0
```

The field that explains the result: two verdicts from two kinds of evidence. The quote is checked against the
supplied document (`found`), the action against the tool calls (`all_failed`). Only the action line is
struck, and the policy sentence stays as it was.

A common wrong reading: `VERIFIED found` says the quote is in the document you supplied. It does not say the
document is current, and it says nothing about the refund. A strike edits the note; it does not undo or
retry a payment.

## Change one thing

Let the refund call succeed. Which line of the note changes?

<details><summary>Hint</summary>

The quote and the refund claim are checked against different inputs.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py orchestration.retrieval.incident-timeline --variant refund-succeeds
```

Both claims are `VERIFIED` and nothing is struck. The [full solution](solution.md) shows the output of every change.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Find a copy in a tool output](../withdrawal.tool-output.export-copy/README.md). A version of this exercise in another
framework is not linked.
