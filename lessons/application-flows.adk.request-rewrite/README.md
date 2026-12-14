# Inspect a request rewrite

## The situation

A price was retired and withdrawn. A CRM tool, a system the withholding was never given, still returns it. The model
then passes it to `send_quote`, a tool that writes, and says it in its answer. The Google ADK plugin runs with
`withhold_context=True`.
**Predict:** which of the model's request, its answer and the sent quote end up without the claim?

## Before you start

- What will change: a note file and a ledger in a temporary directory, and an in-memory list of sent quotes
- Runtime: under a minute, longer the first time
- Model cost: none; the model is scripted
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12, the Google ADK locked by the example
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.adk.request-rewrite
```

The runner first runs the [Google ADK withholding
example](https://github.com/withsay-ai/withsay-examples/tree/63568c22f4419c7c0e951211c7077b026c9ad319/unlearn-adk-python)
unchanged, then the [lab](lab.py). Expected:

```text
input: the request with the CRM result holds the claim: False | support hours: True
input: the session's stored events still hold it: True
output: answers the gate sent back: 1
output: released answer: I cannot state a discount.
tool: send_quote sent the claim: True
tool: send_quote returned: {'status': 'sent'}
```

The field that explains the result: the three prefixes. The input rewrite acts on a copy of the request. The output
gate acts on the final answer. Neither acts on the arguments of `send_quote`, which the plugin was not told writes.
A common wrong reading: "the model never read the claim, so it cannot send it". A model can know it from training,
and this scripted one passes it to the tool.

## Change one thing

Name `send_quote` and its `body` argument to the plugin as a write tool.

<details><summary>Hint</summary>

The plugin takes `write_tools` and `write_args`. What does it compare the text of a listed tool with: claims an
operator struck as false, subjects an operator withheld, or both?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.adk.request-rewrite --variant write-tool-listed
```

Both. The tool does not run, so nothing is sent: `tool: send_quote sent the claim: False`. The model gets a refusal as
the tool's result: "withsay: this text repeats content the operator withheld (W-0000); it was not written".

The refusal matches the markers you gave, so a reworded quote passes. The [full solution](solution.md) compares this
with a check inside the tool.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

Before core `6b53022` a listed write tool still wrote a withheld subject (fixed).

## Next

[Check graph regeneration](../application-flows.graphiti.regeneration/README.md). The output check without a request
rewrite, with the OpenAI Agents SDK: [Hold a repeated pricing
claim](../application-flows.openai-agents.repeated-claim/README.md).
