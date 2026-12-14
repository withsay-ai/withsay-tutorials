# Solution: Check graph regeneration

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Rebuild | Retrieval states the discount | Verify status |
| --- | --- | --- | --- | --- |
| none | the job writes into the graph | written | yes, in the original words | `found` |
| `guarded-writer` | the job writes through the connector | refused | no | `needs_attention` |
| `reworded-episode` | the same, and the episode is reworded | written | yes, in other words | `needs_attention` |

`reworded-episode` is the limit of the guard: the connector matches the marker, and a reworded fact does not hold it.
The route over every edge is `not_observed` while retrieval states the discount.

The lab asserts it:

```python
assert (MARKER in context) == (VARIANT is None), "only the unguarded writer brings the original words back"
assert (REWORDED in context) == (VARIANT == "reworded-episode")
```

What to report about deletion: the edge text was replaced and can be put back. The episode, the graph history, any
backup and any reworded copy were not changed.
