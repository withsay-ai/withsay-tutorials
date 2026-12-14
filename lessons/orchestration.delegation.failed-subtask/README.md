# Trace a delegated task

## The situation

A lead agent hands a refund to a `billing` sub-agent. The payment API returns 503. The sub-agent says it
refunded the order, and the lead reports the refund and says so to the user.

```text
user -> lead agent -> task -> billing sub-agent -> refund_order -> payment API (503)
        answer checked        answer checked only if the sub-agent
        against: task         has its own middleware
```

**Predict:** A sub-agent's refund fails and both agents say it worked. Is the answer the user reads stopped?

## Before you start

- What will change: nothing outside a temporary ledger; the refund tool is a fake that always fails
- Runtime: under a minute, longer the first time
- Model cost: none; both models are scripted
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12, Deep Agents 0.7.49, LangChain 1.6.0, LangGraph
1.3.2
- Setup: [set up once](../../labs/_runner/README.md)

> **Known defect at this core.** In the LangChain and Deep Agents adapters, a `task` call is recorded as complete and
> the trace is sent as `full`, so a lead agent's claim about delegated work can be `VERIFIED` although that work
> failed. A fix is planned and is not in this core. With it, claims about delegated work become `UNVERIFIABLE`
> (`incomplete`). In the default mode the message is still released, so the fix does not by itself stop the answer.

## Run it

```sh
python3 scripts/run_lesson.py orchestration.delegation.failed-subtask
```

The runner first runs the [deepagents-python example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/deepagents-python) unchanged, then the [lab](lab.py). Expected from
the lab:

```text
tool ran: refund_order A-19 -> error: payment API 503
lead answer checked against ['task', 'report_completion']: VERIFIED matched
user sees: I refunded order A-19.
```

The field that explains the result: the list of tool calls each answer was checked against. The lead's list
holds `task`, not `refund_order`, so the lead never saw the call that failed. The error starts in the
sub-agent's `refund_order`.

A common wrong reading: `VERIFIED matched` does not say that the refund happened. It says that a successful
call in the lead's own trace matches the claim, and that call is `task`, which mentions A-19.
A claim about work a sub-agent did is not proof of that work.

**Safe alternative (recommended, not demonstrated here):** give the sub-agent its own `WithsayMiddleware`, and send a
success message only through protected delivery, decided on your own record of the refund call. The Deep Agents adapter
has no protected delivery call at this core. [Stop the wrong cancellation](../actions.protected.wrong-target/README.md)
shows protected delivery with the OpenAI Agents SDK. The middleware alone is not enough: the `worker-checked` change
below shows the false answer still going out. What this lab does show is that a refund the lead calls itself is stopped
(`no-delegation`).

## Change one thing

Give the `billing` sub-agent its own `WithsayMiddleware`. Is the user's answer stopped now?

<details><summary>Hint</summary>

Which agent's trace holds `refund_order`, and whose answer does the user read?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py orchestration.delegation.failed-subtask --variant worker-checked
```

The sub-agent's answer is `CONTRADICTED all_failed` and it corrects itself. The lead's claim is still
`VERIFIED matched`, because the scripted lead reports the refund anyway and its `task` call succeeded. The
[full solution](solution.md) shows the output of every change.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Compare reports at the MCP proxy](../orchestration.mcp.report-gap/README.md). A version of this exercise in another
framework is not linked.

To learn the middleware that the safe alternative gives the sub-agent, take
[Add middleware to a tool loop](../adapters.langchain.middleware/README.md).
