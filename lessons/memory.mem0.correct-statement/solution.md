# Solution: Correct a stored statement

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | First strike | After the change | Control |
| --- | --- | --- | --- | --- |
| none | the store rewrites `m1` and keeps the claim's words | `m1` changed | struck again | unchanged |
| `paraphrase-rewrite` | the rewrite uses other words | `m1` changed | 0 changed, no marker | unchanged |
| `competing-edit` | an editor saves `m1` between the scan and the write | `m1` changed | editor's text gone | unchanged |

In `competing-edit` the strike overwrites the editor's text and reports the change as applied. The text survives only
in the history rows of `m1`. The connector has no conditional write for Mem0, so there is no enforced mode and no
refusal. The lab asserts the loss:

```python
history = [row["new_memory"] for row in mem.history(hit)]
assert EDIT not in now and EDIT in history
```

If you need a refusal, stop other writers while you strike, or keep the text in a store with a conditional write, as
in [the LangGraph store lesson](../memory.langgraph-store.namespace/README.md).
