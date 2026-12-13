# Solution: Correct an edge fact

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Result |
| --- | --- | --- |
| none | the rebuild keeps the claim's words | `e1` struck, the rebuilt `e3` struck by a second strike |
| `paraphrased-extraction` | the rebuild uses other words | `e3` is not matched |
| `competing-edit` | `e1` is edited before the connector reads it again | `changed`, editor's fact kept |
| `edit-during-save` | `e1` is edited after that read, before the save | `applied`, editor's fact lost |

The entity that changed is the edge: its `fact` and its embedding. The connector does not write episodes or
summaries, so the material that can bring the fact back is every episode the edge names. The lab checks it:

```python
assert changed == ["e1"] and edge["episodes"] == ["ep-1"]
assert graphiti.episodes == [EPISODE]
```

The connector reads the edge again just before it saves, and the save replaces the whole record. That catches an edit
made while the embedding was computed, not one made after the read. If you need a refusal in every case, stop other
writers while you strike.
