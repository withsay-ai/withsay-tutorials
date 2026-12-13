# Solution: Use an ADK plugin

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Text the application receives | `withsay_contradicted` |
| --- | --- | --- | --- |
| none | | the correction | false |
| `model-insists` | the model repeats the claim | the false claim | true |
| `raise` | the same, with `on_exhausted="raise"` | none | true |
| `delegated` | a later turn asks a sub-agent | the sub-agent's old statement | false, with nothing checked |

With `raise`, ADK wraps what a plugin raises, so catch `RuntimeError` and look at its cause:

```python
try:
    texts = await turn(runner, "Refund order A-17.")
except RuntimeError as e:
    raised = e.__cause__  # WithsayContradicted
```

With `delegated`, the parent's instructions carry the erratum from turn 1, but the sub-agent called through
`AgentTool` runs in a session of its own and never sees it. It repeats "Order A-17 was refunded.", the parent passes
it on, and nothing is checked because nobody reports a claim.

Hops that are not observed here:

- what the sub-agent read before it answered;
- a statement in plain text that no `report_completion` call covers;
- the delivery of the text to the customer.

So a clean check of turn 2 does not mean the statement is true. Before you act on delegated text about an order,
read the order from your own system.
