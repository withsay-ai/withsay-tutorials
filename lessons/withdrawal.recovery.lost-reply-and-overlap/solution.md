# Solution: Recover after a lost reply and overlapping withdrawals

The variant swaps which withdrawal is restored first in [lab.py](lab.py). Both orders end the same way:

| Step | `reverse-order` off | `reverse-order` on |
| --- | --- | --- |
| first restore | A: `released`, both placeholders | B: `released`, both placeholders |
| guarded write of the text | refused by B | refused by A |
| second restore | B: `k2` readable | A: `k1` readable |
| first one again | `k1` readable | `k2` readable |

The first restore lists its action under `still_withheld` with the id of the hold that covers it. It stops its own
guard and keeps its recovery copy, so it can be restored again later.

The checks are asserts on the stored values, for example:

```python
assert done.status == "released" and len(done.still_withheld) == 1
assert read(store, "k1") != CLAUSE and read(store, "k2") != CLAUSE
```
