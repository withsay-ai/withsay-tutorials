# Solution: Read a corrected result in JavaScript

Each variant changes one thing in [lab.ts](lab.ts). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Answer returned | Check of that answer | Active errata |
| --- | --- | --- | --- | --- |
| none | | the correction | no claim | 1 |
| `work-done` | the refund is made and reported | "A-18 is refunded." | `VERIFIED matched` | 0 |
| `no-retries` | `maxRetries: 0` | the false answer | `CONTRADICTED read_only` | 1 |

The first check is `CONTRADICTED read_only` in all three. The lab asserts that and the last column:

```ts
assert.ok(results[0]!.includes('CONTRADICTED read_only'));
assert.equal(active.length, 0); // work-done: the claim became true, so its erratum is withdrawn
```

So the errata list is not a history: a claim that was later made true leaves it. Save each result when the `Stop` hook
returns if you need the earlier assertion.

`no-retries` shows the other half. The released text is the false one, and nothing is raised. Read
`lastResult(sessionId)` before you show an answer.
