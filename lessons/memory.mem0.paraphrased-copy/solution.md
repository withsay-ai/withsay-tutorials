# Solution: Trace a paraphrased copy

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | `add` of the copy | Recheck or apply |
| --- | --- | --- | --- |
| none | the copy carries `source_version` | refused | `CONTRADICTED`, `leak_tagged` |
| `untagged` | the tag is dropped | accepted | `UNVERIFIABLE` |
| `competing-edit` | `m1` is edited after the plan | not reached | `partly_applied`, `m1` skipped |

The capability that finds a versioned reference is the tag match: the connector's `add` checks `source_version` of
what it is asked to write, and the recheck reads the same tag from what the store returns. The lab asserts both:

```python
assert (refused == "yes") == (result.status == "found") == (VARIANT is None)
```

Without the tag, a reworded copy that keeps none of the marker is not found. `UNVERIFIABLE` is not a clean result.

In `competing-edit` the item changed since the plan, so it is skipped and the editor's text is kept. Plan again. This
does not cover an edit that lands after the connector's read and before its write.
