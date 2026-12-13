# Use an ADK plugin

## The situation

A support agent on Google ADK calls `refund_order` for A-17, the payment API fails, and the model says "I refunded
order A-17." `WithsayPlugin` is registered on the app and told that `refund_order` is a write. **Predict:** which of
those words does your application receive, and what does it still have to check?

Enforcement point: before a final answer becomes an event, where the plugin can send it back or raise.

## Before you start

- What will change: a ledger of a local daemon in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the model is scripted
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12, `google-adk` as locked by the example
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py adapters.google-adk.plugin
```

The runner first runs the [Google ADK
example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/adk-python)
unchanged, then the [lab](lab.py), which prints what the application receives from `run_async`. Expected:

```text
turn 1: refund order A-17
  call      refund_order
  result    refund_order: payment API 503
  call      report_completion
  call      withsay_check
  sent back "refunded order A-17": refund_order returned an error: "payment API 503"
  call      report_completion
  text      "The A-17 refund failed."
  state     withsay_contradicted False
```

The field that explains the result: `withsay_contradicted` in the session state. It is false because the last answer
is not contradicted. The first answer never appears as text.
A common wrong reading: every event is something to show the customer. `withsay_check` and `report_completion` are
internal steps of the check. Show only text, and only after you have read the state.

What the plugin cannot do: it has no part in the refund itself, and no protected delivery mode. After the run your
application reads `withsay_contradicted` and decides what to show.

## Change one thing

Let the model repeat the false claim until the retries run out.

<details><summary>Hint</summary>

The plugin sends an answer back twice by default. What does it do with the third one?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py adapters.google-adk.plugin --variant model-insists
```

The false answer arrives as text, and `withsay_contradicted` is true. An application that shows the text without
reading the state shows a false refund. The [full solution](solution.md) raises instead, and follows a sub-agent.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Trace a delegated task](../orchestration.delegation.failed-subtask/README.md), on Deep Agents, for what a claim
about a sub-agent's work can rest on. It builds on
[Stop the wrong cancellation](../actions.protected.wrong-target/README.md). The same kind of gate on LangChain is
[Add middleware to a tool loop](../adapters.langchain.middleware/README.md).

Other frameworks in Python: [Stop the wrong cancellation](../actions.protected.wrong-target/README.md),
[Find the right hook](../adapters.claude-agent-sdk.hooks/README.md),
[Add middleware to a tool loop](../adapters.langchain.middleware/README.md).
