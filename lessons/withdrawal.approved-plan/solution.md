# Solution: Bind an approval to a plan

All three changes are one line near the top of [lab.py](lab.py).

| Variant | What happens | Store writes |
| --- | --- | --- |
| `made-up-approver` | Applied; the invented name is recorded as declared by the caller | 2 |
| `expired-approval` | `invalid_state`: the approval declared by the caller expired; nothing was applied | 0 |
| `new-operation-id` | `invalid_state`: the draft is already applied; the error names the withholding | 2, none added |

```sh
python3 scripts/run_lesson.py withdrawal.approved-plan --variant expired-approval
python3 scripts/run_lesson.py withdrawal.approved-plan --variant new-operation-id
```

The expiry is checked against the value the caller sends, so it guards against a stale request, not against a
caller who writes a later date.

Keep the `operation_id` with the change ticket before you call `apply`. A retry under the same id is answered
from the record. A retry under a new id is a new request, and here it is refused only because the draft was
already applied.
