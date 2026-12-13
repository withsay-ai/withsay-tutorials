# Solution: Recognize an incomplete check

What [lab.py](lab.py) shows for a write of the withheld clause:

| Settings | Salt file replaced | Daemon stopped |
| --- | --- | --- |
| default | written | written |
| `on_incomplete="stop"` | held, `WithsayIncomplete` | held, `WithsayIncomplete` |
| `strict=True` | written (shown in the pinned example) | held, `WithsayUnavailable` |
| both | not run here | held, `WithsayIncomplete` |

`strict` re-raises daemon errors. With a replaced salt the daemon answered, with a warning, so `strict` alone does
not hold the write. On a path where an unchecked write is not acceptable, set `on_incomplete="stop"`.

The daemon column is the second case: add `--variant daemon-stopped` to the [lesson command](README.md). There is no
`complete false` then, because there is no answer: the check raises.

The lab asserts the two Python outcomes:

```python
assert [write(c, **s) for s in SETTINGS] == ["written", "held, WithsayIncomplete (incomplete_check)"]
```
