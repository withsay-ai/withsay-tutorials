# Solution: Trace a memo to its chunks

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Still states the discount | Status with the cache route |
| --- | --- | --- | --- |
| none | | `chunks/c2.txt`, the cache | `found` |
| `declare-the-paraphrase` | the chunk is declared as derived | the cache | `found` |
| `cache-given` | the plan is given the cache | `chunks/c2.txt` | `not_observed` |

The lab asserts both gaps and the information that must survive:

```python
assert any(HOURS in text for _, text in retrieve("hours"))
assert ("chunks/c2.txt" in left) == (VARIANT != "declare-the-paraphrase"), "no marker, no declaration: not found"
assert (CACHE in left) == (VARIANT != "cache-given")
```

`cache-given` ends `not_observed` while the paraphrased chunk still states the discount. Keep a record of what your
pipeline builds from each source, and give all of it to the plan by path or as `derived`.
