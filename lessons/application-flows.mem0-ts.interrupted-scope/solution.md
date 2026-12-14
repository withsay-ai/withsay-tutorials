# Solution: Coordinate multiple scopes

Each variant changes one thing in [lab.ts](lab.ts). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | `sales` after apply | `verify` on `sales` | After the first restore | Writes by `reconcile` |
| --- | --- | --- | --- | --- |
| none | `unknown` | `not_observed` | placeholder | 0 |
| `lost-before-write` | `unknown` | `leak_marker` | the price | 1 |
| `no-interruption` | `applied` | `not_observed` | the price | not run |

In every run the price is back at the end. The first two rows share a state and differ in the store, and `reconcile`
is the step that reads the store. So after a partial apply:

1. Keep the withholding id and the operation id.
2. Call `reconcile(client, id, connectors)` before you restore (the
   [recovery lesson](../withdrawal.recovery.lost-reply-and-overlap/README.md) runs that order).
3. Then restore. If you restored first, restore again after `reconcile`: it finishes the apply, so it can write the
   placeholder into a scope that still held the price.

The lab asserts that `reconcile` writes only what never landed, and that the price is back at the end:

```javascript
assert.equal(writes - sent, VARIANT === 'lost-before-write' ? 1 : 0, 'only a write that never landed is sent again');
assert.equal(rows.get('sales-price')!.memory, FACT, 'the price is back in sales');
```
