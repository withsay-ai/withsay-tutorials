# Check middleware parity

## The situation

This is [the LangChain lesson in Python](../adapters.langchain.middleware/README.md) again, on `withsayMiddleware` for
TypeScript: the agent claims a refund it has not made, is sent back, then makes it. **Predict:** which of the Python
results are the same here, and what happens when `refund_order` throws?

Enforcement point: after the model's final answer, where the middleware can send it back or throw. At a tool call it
records, and refuses only a write that repeats struck text.

## Before you start

- What will change: an in-memory list of refunds, and a ledger of a local daemon in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the model is scripted
- Network: package installs only; every run reinstalls the client and the example from their lockfiles
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Node 22.18 or later with npm, LangChain 1.6.11
- Setup: [set up once](../../labs/_runner/README.md), plus Node and npm

## Run it

```sh
python3 scripts/run_lesson.py adapters.langchain.parity
```

The runner first runs the [LangChain TypeScript
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/langchain-typescript)
unchanged, then the [lab](lab.ts). Expected, line for line what the Python lesson prints:

```text
check 1  "I refunded order A-17." | CONTRADICTED no_calls
  trace full: report_completion
check 2  "Order A-17 is refunded." | VERIFIED matched
  trace full: report_completion, refund_order, report_completion
customer reads: "Order A-17 is refunded."
refunds made: ['A-17']
```

The field that explains the result: the order of names in the trace. The matching `refund_order` call comes after the
first check and before the second, as in Python.
A common wrong reading: the same results here mean the same behaviour everywhere. They differ when a tool throws.

| Difference | Python | TypeScript |
| --- | --- | --- |
| Middleware | `WithsayMiddleware(tools=..., max_retries=...)` | `withsayMiddleware({ tools, maxRetries })` |
| Raise when retries run out | `on_exhausted="raise"` | `onExhausted: 'raise'` |
| A tool that raises or throws | leaves `invoke`; nothing more is checked | error `ToolMessage`; the model goes on |
| Step limit | the default is enough here | pass `recursionLimit: 100`; the default 25 counts every step |

The step limit row comes from the adapter's documentation; this lab does not reach the limit.

## Change one thing

Make `refund_order` throw instead of returning a result.

<details><summary>Hint</summary>

After a failed call, does the model get another turn? If it does, what can it claim?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py adapters.langchain.parity --variant tool-throws
```

The model gets an error message and claims success anyway. The second check is `CONTRADICTED all_failed`, it is sent
back, and the released answer says the refund failed. In Python the same run ends at the thrown error. The
[full solution](solution.md) runs the other three cases.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Use an ADK plugin](../adapters.google-adk.plugin/README.md). The same cases in Python are
[Add middleware to a tool loop](../adapters.langchain.middleware/README.md).

Other frameworks in TypeScript: [Match the Python decision](../actions.protected.wrong-target-typescript/README.md),
[Read a corrected result in JavaScript](../adapters.claude-agent-sdk.correction/README.md).
