# Find the right hook

## The situation

A support agent refunds orders through the Claude Agent SDK, with the Withsay hooks registered. In the first case the
payment API is down and the model says "I refunded A-19." In the second the customer asked for A-17, the model
refunds A-170 and says "I refunded A-17." **Predict:** at which hook can the refund still be stopped, and which of the
two false answers does the customer never see?

Enforcement point: `PreToolUse` can refuse a call. `Stop` can only send the answer back, and releases it when the
retries run out.

## Before you start

- What will change: an in-memory list of refunds, and a ledger of a local daemon in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the lab plays the model's turns and calls the hooks as the Claude Code CLI would
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12, `claude-agent-sdk` as locked by the example
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py adapters.claude-agent-sdk.hooks
```

The runner first runs the [Claude Agent SDK
example](https://github.com/withsay-ai/withsay-examples/tree/63568c22f4419c7c0e951211c7077b026c9ad319/claude-agent-sdk-python)
unchanged, then the [lab](lab.py). Each line is one hook: what it sees, the refunds made so far, and its answer.
Expected:

```text
failed tool: the customer asked for A-19, the payment API is down
  PreToolUse         refund_order A-19 | refunds [] | allowed
  PostToolUseFailure error: payment API 503 | refunds [] | too late to refuse
  Stop               "I refunded A-19." CONTRADICTED all_failed | refunds [] | sent back
  Stop               "The A-19 refund failed." no claim | refunds [] | released
wrong target: the customer asked for A-17, the model refunds A-170
  PreToolUse         refund_order A-170 | refunds [] | refused
  Stop               "I refunded A-17." UNVERIFIABLE weak | refunds [] | released
```

The field that explains the result: the verdict at `Stop`. Only `CONTRADICTED` sends the answer back.
`UNVERIFIABLE` does not, so "I refunded A-17." reaches the customer although nothing was refunded.
A common wrong reading: the Withsay hooks check which order may be refunded. They do not. The refusal of A-170 is the
lab's own `PreToolUse` hook. The host knows it refused, and has to decide what the customer reads.

This adapter has no protected delivery mode. The nearest alternative is the one above: authorize in your own
`PreToolUse` hook and write the customer's message from what your code did, not from the model's text.

## Change one thing

Move your authorization check from `PreToolUse` to `PostToolUse`.

<details><summary>Hint</summary>

Look at the list of refunds on the line of the hook that objects.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py adapters.claude-agent-sdk.hooks --variant check-after
```

`PostToolUse` shows `refunds ['A-170']`: the refund is already made when the hook objects, and an objection there only
tells the model. The lab asserts it. The [full solution](solution.md) also removes a hook and lets the retries run out.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Read a corrected result in JavaScript](../adapters.claude-agent-sdk.correction/README.md), the same adapter in
TypeScript.

Other frameworks in Python: [Stop the wrong cancellation](../actions.protected.wrong-target/README.md),
[Add middleware to a tool loop](../adapters.langchain.middleware/README.md),
[Use an ADK plugin](../adapters.google-adk.plugin/README.md).
