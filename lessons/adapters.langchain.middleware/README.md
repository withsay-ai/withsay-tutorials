# Add middleware to a tool loop

## The situation

A LangChain agent reports that it refunded order A-17 and says "I refunded order A-17.", but it has not called
`refund_order`. `WithsayMiddleware` is in the agent's middleware list. **Predict:** what happens to that answer, and
what changes when the retry limit is 0?

Enforcement point: after the model's final answer, where the middleware can send it back or raise. At a tool call it
records, and refuses only a write that repeats struck text.

## Before you start

- What will change: an in-memory list of refunds, and a ledger of a local daemon in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the model is scripted
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12, LangChain as locked by the example
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py adapters.langchain.middleware
```

The runner first runs the [LangChain
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/langchain-python)
unchanged, then the [lab](lab.py). Each check prints the answer, its verdict and the tool calls it was checked against.
Expected:

```text
check 1  "I refunded order A-17." | CONTRADICTED no_calls
  trace full: report_completion
check 2  "Order A-17 is refunded." | VERIFIED matched
  trace full: report_completion, refund_order, report_completion
customer reads: "Order A-17 is refunded."
refunds made: ['A-17']
```

The field that explains the result: the trace. The second check reads the whole conversation, including the matching
`refund_order` call made after the send-back.
A common wrong reading: the middleware makes the refund or retries the tool. It does neither. It sends an instruction
back to the model, and the model decides to call the tool.

## Change one thing

Start the thread with an earlier turn that the middleware never saw, as when a saved conversation is resumed in a new
process.

<details><summary>Hint</summary>

The middleware can only contradict a claim when it knows it saw every call. What is the coverage of the trace now?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py adapters.langchain.middleware --variant partial-history
```

The trace is `partial`, the verdict is `UNVERIFIABLE incomplete` and the false answer is released, with no refund made.
The [full solution](solution.md) also sets the retry limit to 0, with and without `on_exhausted="raise"`, and makes the
tool raise.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Check middleware parity](../adapters.langchain.parity/README.md), the same cases with the TypeScript middleware.

Other frameworks in Python: [Stop the wrong cancellation](../actions.protected.wrong-target/README.md),
[Find the right hook](../adapters.claude-agent-sdk.hooks/README.md),
[Use an ADK plugin](../adapters.google-adk.plugin/README.md).
