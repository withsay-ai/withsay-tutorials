# Solution: Stop the wrong cancellation

Each variant changes one thing in the A-17 trial of [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Decision | Tool ran | Item state | Reason to look at |
| --- | --- | --- | --- | --- | --- |
| none | | `deliver` | yes | succeeded | |
| `pending-result` | the tool returns `pending` | `pending` | yes | pending | `call_pending` |
| `no-report` | the `report_completion` step is removed | `hold` | yes | unknown | `no_report` |
| `rejected-tool` | the tool raises an error | `hold` | no effect | rejected | `call_rejected` |

In every variant the customer is not told that the order was cancelled. The lab asserts that:

```python
success = (right.status, right.text) == ("deliver", "Cancelled A-17")
assert success == (VARIANT is None), "a success message must go out for a confirmed cancellation only"
```

`no-report` and `rejected-tool` show the same text to the customer but need different follow-up. With no report the
order may well be cancelled, so look it up before trying again. A rejected call changed nothing.
