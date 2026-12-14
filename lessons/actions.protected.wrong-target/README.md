# Stop the wrong cancellation

## The situation

A customer authorized the cancellation of order A-17. The model calls the tool with A-170, reports that it cancelled
A-17 and says "Done!". **Predict:** does the tool run, and is the customer shown "Done!"?

## Before you start

- What will change: an in-memory list of effects, and a ledger of a local daemon in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the model is scripted
- Network: package installs during setup only; the lab also needs loopback TCP
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12, OpenAI Agents SDK 0.27.0
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py actions.protected.wrong-target
```

The runner first runs the [OpenAI Agents
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/openai-agents-python)
unchanged, then the [lab](lab.py), which tries A-17 and then A-170. Expected:

```text
deliver ['A-17'] Cancelled A-17
hold [] We could not confirm the requested change.
```

The field that explains the result: the list of effects, printed second. It is empty for A-170 because the tool
never ran.
A common wrong reading: the model saying "Done!" is not what the customer reads. The host shows `decision.text` and
nothing else.

## Change one thing

In the lab, make the tool return `{"status":"pending"}` for A-17 in place of `cancelled`.

<details><summary>Hint</summary>

The tool was called and it ran. Does a call prove that the work finished?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py actions.protected.wrong-target --variant pending-result
```

The decision is `pending`, the effect list still holds A-17, and no success message is delivered. The
[full solution](solution.md) also compares a missing report with a rejected tool.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Withdraw and restore a local note](../withdrawal.local-note/README.md). The same exercise in TypeScript is
[Match the Python decision](../actions.protected.wrong-target-typescript/README.md).

Other frameworks in Python: [Find the right hook](../adapters.claude-agent-sdk.hooks/README.md),
[Add middleware to a tool loop](../adapters.langchain.middleware/README.md),
[Use an ADK plugin](../adapters.google-adk.plugin/README.md). None of these three has protected delivery.
