# Inspect a request rewrite

**Known defect at this core version.** An adapter's `write_tools` check ignores withdrawal holds, so a listed write tool
still writes a withheld subject. This holds for every adapter; this lesson reproduces it with Google ADK, in the
`write-tool-listed` variant. Affected: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`. A fix is planned and is not in
this core. After it, a refused write-tool call follows the adapter's `withheld` option.

Safe alternative: write memory through a guarded connector. This lesson does not demonstrate it.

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
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12, the Google ADK locked by the example
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.adk.request-rewrite
```

The runner first runs the [Google ADK withholding
example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/unlearn-adk-python)
unchanged, then the [lab](lab.py). Expected:

```text
input: the request with the CRM result holds the claim: False | support hours: True
input: the session's stored events still hold it: True
output: answers the gate sent back: 1
output: released answer: I cannot state a discount.
tool: send_quote sent the claim: True
```

The field that explains the result: the three prefixes. The input rewrite acts on a copy of the request. The output
gate acts on the final answer. Neither acts on the arguments of `send_quote`.
A common wrong reading: "the model never read the claim, so it cannot send it". A model can know it from training,
and this scripted one passes it to the tool.

## Change one thing

Name `send_quote` and its `body` argument to the plugin's write-back refusal.

<details><summary>Hint</summary>

The plugin takes `write_tools` and `write_args`. What list does that refusal compare the text with: claims an
operator struck as false, or subjects an operator withheld?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.adk.request-rewrite --variant write-tool-listed
```

The quote is still sent: this is the known defect. At this core version the refusal compares with struck claims
only. The [full solution](solution.md) puts the check inside the tool, and also turns the request rewrite off.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Check graph regeneration](../application-flows.graphiti.regeneration/README.md). The output check without a request
rewrite, with the OpenAI Agents SDK: [Hold a repeated pricing
claim](../application-flows.openai-agents.repeated-claim/README.md).
