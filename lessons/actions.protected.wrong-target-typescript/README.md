# Match the Python decision

## The situation

A customer authorized the cancellation of order A-17. The model calls the tool with A-170, reports that it cancelled
A-17 and says "Done!". This is [the same case in Python](../actions.protected.wrong-target/README.md), now on the
OpenAI Agents SDK for TypeScript. **Predict:** which decision and which reasons does `runProtected` give, and are they
the ones Python gives?

Enforcement point: before the tool runs, where the target is checked, and before the answer is delivered.

## Before you start

- What will change: an in-memory list of effects, and a ledger of a local daemon in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the model is scripted
- Network: package installs only; every run reinstalls the client and the example from their lockfiles
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Node 22.18 or later with npm, OpenAI Agents SDK 0.23.2
- Setup: [set up once](../../labs/_runner/README.md), plus Node and npm

## Run it

```sh
python3 scripts/run_lesson.py actions.protected.wrong-target-typescript
```

The runner first runs the [OpenAI Agents TypeScript
example](https://github.com/withsay-ai/withsay-examples/tree/63568c22f4419c7c0e951211c7077b026c9ad319/openai-agents-typescript)
unchanged, then the [lab](lab.ts), which tries A-17 and then A-170. A-17 is the control that must be accepted.
Expected:

```text
deliver ['A-17'] Cancelled A-17
hold [] We could not confirm the requested change.
```

The field that explains the result: the list of effects, printed second. It is empty for A-170 because the tool
never ran.
A common wrong reading: TypeScript spelling means TypeScript contract keys. The call is `runProtected` and an `Intent`
takes `operationId`, but a contract keeps the wire keys `id_arg` and `done`.

The model's own "Done!" is kept in `decision.candidate` for diagnosis. The host shows `decision.text` and nothing else.

## Change one thing

In the lab, make the tool return `{"status":"pending"}` for A-17 in place of `cancelled`.

<details><summary>Hint</summary>

Write down the reasons you expect before you run it, then compare them with the Python lesson.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py actions.protected.wrong-target-typescript --variant pending-result
```

The decision is `pending` with the reasons `call_pending`, `claim_not_verified`, `evidence_below_minimum` and
`identity_not_exact`, the same set as in Python. The [full solution](solution.md) compares the other variants.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Find the right hook](../adapters.claude-agent-sdk.hooks/README.md), on the Claude Agent SDK, where no protected mode
exists. The same lesson in Python is [Stop the wrong cancellation](../actions.protected.wrong-target/README.md).

Other frameworks in TypeScript:
[Read a corrected result in JavaScript](../adapters.claude-agent-sdk.correction/README.md),
[Check middleware parity](../adapters.langchain.parity/README.md).
