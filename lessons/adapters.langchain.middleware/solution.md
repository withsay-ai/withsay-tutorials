# Solution: Add middleware to a tool loop

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | First verdict | Checks | Customer reads |
| --- | --- | --- | --- | --- |
| none | | `CONTRADICTED no_calls` | 2 | the answer after the refund |
| `partial-history` | an earlier, unseen turn | `UNVERIFIABLE incomplete` | 1 | the false answer |
| `no-retries` | `max_retries=0` | `CONTRADICTED no_calls` | 1 | the false answer |
| `raise` | `max_retries=0`, `on_exhausted="raise"` | `CONTRADICTED no_calls` | 1 | your own message |
| `tool-throws` | `refund_order` raises | `CONTRADICTED no_calls` | 1 | nothing: `invoke` raises |

Where to block delivery: the retry limit alone does not. With the default `on_exhausted="allow"` a contradicted answer
is released when the retries run out. Set `on_exhausted="raise"` and catch it:

```python
try:
    delivered = agent.invoke({"messages": history}, config)["messages"][-1].text
except WithsayContradicted:
    delivered = None  # show your own message
```

`tool-throws` is the failed call. The middleware records the error and re-raises it, as LangChain does without the
middleware, so the run ends before any answer about the failure is checked. Catch it and show your own message, or
return a result with `isError` from the tool so that the model sees the failure.

`raise` does not help with `partial-history`, because nothing there is contradicted. When you must not deliver an
unchecked claim, also read `middleware.last_result(thread_id)` and hold the answer unless every verdict is `VERIFIED`.
A reply with no claim has no verdicts at all, so decide separately what an empty result means for your application.
