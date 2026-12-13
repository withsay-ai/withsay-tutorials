# Solution: Recover after a lost reply and overlapping withdrawals

The variant swaps which withdrawal is restored first in [lab.py](lab.py). Both orders end the same way:

| Step | `reverse-order` off | `reverse-order` on |
| --- | --- | --- |
| first restore | A: `k1` readable, `k2` placeholder | B: `k2` readable, `k1` placeholder |
| guarded write of the text | refused by B | refused by A |
| second restore | both readable | both readable |

The guard stops new writes of the text through the connector. It does not remove what a restore already put back.

The checks are asserts on the stored values, for example:

```python
assert read(store, keys[first]) == CLAUSE  # DEFECT: readable while the other withdrawal still applies
```

When the pinned core is moved to one that fixes these defects, the lab fails and this lesson has to be rewritten.
