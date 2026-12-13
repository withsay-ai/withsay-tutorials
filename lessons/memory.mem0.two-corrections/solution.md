# Solution: Undo one correction at a time

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | After the first step | After the second step |
| --- | --- | --- | --- |
| none | both claims are confirmed by a real action | one mark, one claim refused | original text, nothing refused |
| `undo-by-id` | `undo(id)` with no confirmation | one mark, both claims refused | one mark again, both refused |
| `competing-edit` | a note is appended between the steps | one mark | `undo` reports `changed` and writes nothing |

In `competing-edit` the ledger withdraws the second erratum, but the memory no longer matches what the strike wrote,
so `undo` leaves it alone. The mark and the note both stay. A person has to merge them. The lab reads the report:

```python
if [c.skipped for c in report.changes] == ["changed"]:
```

This check compares what `undo` read with what the strike wrote. It does not protect against an edit that lands
between that read and the write.
