# Hold a repeated pricing claim

## The situation

A pricing claim was retired and withdrawn from the memo an agent retrieves. The model still says it, as a model
trained on it could. It also passes it to `send_quote`, a tool that writes to the customer. The output guardrail of
the OpenAI Agents adapter checks final answers.
**Predict:** which of the two does it stop, the answer or the quote?

## Before you start

- What will change: a memo file and a ledger in a temporary directory, and an in-memory list of sent quotes
- Runtime: under a minute, longer the first time
- Model cost: none; the model is scripted
- Network: package installs during setup only; the lab also needs loopback TCP
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12, the OpenAI Agents SDK locked by the example
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.openai-agents.repeated-claim
```

The runner first runs the [OpenAI Agents withholding
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/unlearn-openai-agents-python)
unchanged, then the [lab](lab.py). Expected:

```text
retrieved memo holds the claim: False | support hours: True
first candidate: Globex gets the 15% loyalty discount for Globex.
released answer: I cannot state a discount.
answers the guard flagged: 1
write tool sent the claim: True
```

The field that explains the result: the last line. The guardrail sent the first answer back and released the second.
The quote had already gone out, with the claim in it, because an output guardrail does not decide whether a tool
runs.
A common wrong reading: a held answer does not mean the claim did not leave the system.

## Change one thing

Keep the model's rewrite, but let it state the same discount in other words.

<details><summary>Hint</summary>

The withholding was given one marker. What does the guard compare the rewrite with?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.openai-agents.repeated-claim --variant reworded
```

The reworded answer is released: it does not hold the marker. The [full solution](solution.md) also covers a model
that never stops repeating the claim, and a write tool that checks its own text.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Review instructions and memory](../application-flows.claude.retained-context/README.md). The same input and output
checks with Google ADK: [Inspect a request rewrite](../application-flows.adk.request-rewrite/README.md).
