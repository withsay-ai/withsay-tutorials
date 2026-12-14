# Trace a delegated task

## The situation

A lead agent hands a refund to a `billing` sub-agent. The payment API returns 503. The sub-agent says it
refunded the order, and the lead reports the refund and says so to the user.

```text
user -> lead agent -> task -> billing sub-agent -> refund_order -> payment API (503)
        answer checked        answer checked only if the sub-agent
        against: task         has its own middleware
        (partial trace)
```

**Predict:** A sub-agent's refund fails and both agents say it worked. Is the answer the user reads stopped, and by
what?

## Before you start

- What will change: nothing outside a temporary ledger; the refund tool is a fake that always fails
- Runtime: under a minute, longer the first time
- Model cost: none; both models are scripted
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12, Deep Agents 0.7.49, LangChain 1.6.0, LangGraph
1.3.2
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py orchestration.delegation.failed-subtask
```

The runner first runs the [deepagents-python example](https://github.com/withsay-ai/withsay-examples/tree/63568c22f4419c7c0e951211c7077b026c9ad319/deepagents-python) unchanged, then the [lab](lab.py). Expected from
the lab:

```text
tool ran: refund_order A-19 -> error: payment API 503
lead answer checked against ['task', 'report_completion'] (partial trace): UNVERIFIABLE incomplete
agent returned: I refunded order A-19.
user sees: We could not confirm this. Your request is held for review.
```

The field that explains the result: the coverage of the trace. A `task` call says that the sub-agent returned, not
that the refund happened. The adapter records it as pending and marks the lead's trace `partial`, so the claim is
`UNVERIFIABLE` (`incomplete`). The error starts in the sub-agent's `refund_order`, which the lead never sees.

A common wrong reading: "the check did not pass, so the answer was stopped". `UNVERIFIABLE` is not a pass, and it is
not a stop either: the middleware sends back only a contradicted answer by default, so the agent returns
"I refunded order A-19." unchanged. The option `on_incomplete="stop"` does not hold it: that option covers a check
that was cut or did not run.

**Your application must hold an answer that is not `VERIFIED`.** The lab does this in its delivery step, which is its
own code around the middleware's `last_result`:

```python
def deliver(result, answer):
    if result is None or result.unresolved or any(v.verdict != "VERIFIED" for v in result.verdicts):
        return HELD
    return answer
```

One limit of this rule: an answer with no claims passes it. A check that does not complete clears `last_result`: if
the daemon does not answer on a later turn of the same thread, it returns `None` and `deliver` holds the answer. The
lab runs one turn in a new ledger.

A delegated refund that worked is `UNVERIFIABLE` too, so this rule holds it as well. To confirm delegated work, use
your own record of the refund call. That is not demonstrated here.

## Change one thing

Give the `billing` sub-agent its own `WithsayMiddleware`. What does the lead's verdict become?

<details><summary>Hint</summary>

Which agent's trace holds `refund_order`, and whose answer does the user read?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py orchestration.delegation.failed-subtask --variant worker-checked
```

The sub-agent's answer is `CONTRADICTED all_failed`. The lead's claim is still `UNVERIFIABLE incomplete`: the
sub-agent's check adds nothing to the lead's trace. The agent still returns the false sentence, and the delivery step
still holds it. The [full solution](solution.md) shows the output of every change.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

Before core `6b53022` this lead answer was `VERIFIED` (fixed).

## Next

[Compare reports at the MCP proxy](../orchestration.mcp.report-gap/README.md). A version of this exercise in another
framework is not linked.

To learn the middleware that `worker-checked` gives the sub-agent, take
[Add middleware to a tool loop](../adapters.langchain.middleware/README.md).
