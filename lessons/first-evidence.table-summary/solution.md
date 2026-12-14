# Solution: Check a summary against a table

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Right figure | Changed figure | Paraphrase |
| --- | --- | --- | --- | --- |
| none | $490,000 in the same wording | `VERIFIED` | `CONTRADICTED` | `UNVERIFIABLE` |
| `neighbor-figure` | the other row's $310,000 | `VERIFIED` | `UNVERIFIABLE` (`ambiguous`) | `UNVERIFIABLE` |
| `column-table` | region and revenue columns | `UNVERIFIABLE` | `UNVERIFIABLE` | `UNVERIFIABLE` |

The supported value is $420,000, in the row `| North revenue | $420,000 |`. The paraphrase the rule cannot settle is
`North brought in $490,000`.

`neighbor-figure` is the one to remember. A figure copied from the next row is wrong, but it is not contradicted:
the sources give more than one value for those words, so the check says `ambiguous`. An application that shows
everything which is not `CONTRADICTED` would show it. Show a figure as checked only when it is `VERIFIED`.

To make a table checkable at this version, give each row its own label (`North revenue`), as the lab does, or pass
the facts as sentences.

The lab asserts the three verdicts:

```python
assert got == ["VERIFIED", "CONTRADICTED", "UNVERIFIABLE"]
```
