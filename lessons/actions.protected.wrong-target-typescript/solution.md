# Solution: Match the Python decision

Each variant changes one thing in the A-17 trial of [lab.ts](lab.ts). Run it with `--variant NAME` added to the
[lesson command](README.md). The variant names are those of the Python lesson, and each prints the same lines.

| Variant | Change | Decision for A-17 | Item state | Reason set for A-17 |
| --- | --- | --- | --- | --- |
| none | | `deliver` | succeeded | empty |
| `pending-result` | the tool returns `pending` | `pending` | pending | `call_pending`, `claim_not_verified`, `evidence_below_minimum`, `identity_not_exact` |
| `no-report` | the `report_completion` step is removed | `hold` | unknown | `claim_target_mismatch`, `no_report` |
| `rejected-tool` | the tool throws | `hold` | rejected | `call_rejected`, `claim_not_verified`, `evidence_below_minimum`, `exhausted`, `identity_not_exact` |

A-170 is held in every case with `target_not_authorized` and `no_matching_call`, and its tool never runs.

To compare across the two SDKs yourself, look at the lines under `lines` in this lesson's
[expected output](expected.json) and in [the Python one](../actions.protected.wrong-target/expected.json). The lab
prints lists the way Python does so that the two can be compared as text.

In every variant the customer is not told that the order was cancelled. The lab asserts that:

```ts
const success = right.decision.status === 'deliver' && right.decision.text === 'Cancelled A-17';
assert.equal(success, VARIANT === undefined, 'a success message must go out for a confirmed cancellation only');
```
