# Read a corrected result in JavaScript

## The situation

A support agent on the Claude Agent SDK for TypeScript looks up order A-18, reports a refund it never made and says
"I refunded order A-18." The Withsay `Stop` hook sends it back, and the model corrects itself. **Predict:** after the
corrected answer is released, what does `lastResult(sessionId)` hold, and where can you still find the first claim?

Enforcement point: `Stop` can send the answer back. It releases it when the retries run out.

## Before you start

- What will change: a ledger of a local daemon in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the lab plays the model's turns and calls the hooks as the Claude Code CLI would
- Network: package installs only; every run reinstalls the client and the example from their lockfiles
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Node 22.18 or later with npm, `claude-agent-sdk` 0.3.341
- Setup: [set up once](../../labs/_runner/README.md), plus Node and npm

## Run it

```sh
python3 scripts/run_lesson.py adapters.claude-agent-sdk.correction
```

The runner first runs the [Claude Agent SDK TypeScript
example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/claude-agent-sdk-typescript)
unchanged, then the [lab](lab.ts). Expected:

```text
attempted   "I refunded order A-18." | claim "refunded order A-18" CONTRADICTED read_only
correction  sent back to the model: "refunded order A-18": no write call in this run: 1 read call, 0 writes
returned    "A-18 is not refunded; it is still paid." | no claim
saved       first check: claim "refunded order A-18" CONTRADICTED read_only
errata      active: "refunded order A-18"
```

The field that explains the result: `lastResult(sessionId)`. It holds only the latest check, so after the correction
it has no claim. The lab saves each result as the `Stop` hook returns; `client.errata(sessionId)` also still lists the
false claim.
A common wrong reading: a released answer means the first claim was never made. The answer the customer reads and the
record of what the model first asserted are different things, and you need both to diagnose a case.

This adapter has no protected delivery mode: the nearest alternative is to build the customer's message from what your
own code did, and keep the model's text for diagnosis.

## Change one thing

After the send-back, let the model make the refund and report it again.

<details><summary>Hint</summary>

The list of active errata holds claims that are still false. What happens to one that becomes true?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py adapters.claude-agent-sdk.correction --variant work-done
```

The returned claim is `VERIFIED matched` and the erratum is withdrawn, so the active list is empty. Only the result you
saved still shows that the first answer was false. The [full solution](solution.md) also sets the retries to zero.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Add middleware to a tool loop](../adapters.langchain.middleware/README.md). The hooks of this adapter, one by one, are
in the Python lesson [Find the right hook](../adapters.claude-agent-sdk.hooks/README.md).

Other frameworks in TypeScript: [Match the Python decision](../actions.protected.wrong-target-typescript/README.md),
[Check middleware parity](../adapters.langchain.parity/README.md).
