# Solution: Coordinate multiple scopes

Each variant changes one thing in [lab.ts](lab.ts). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | `sales` after apply | Store after apply | `verify` on `sales` | Store after restore |
| --- | --- | --- | --- | --- |
| none | `failed` | placeholder | `not_observed` | placeholder, the price is gone |
| `lost-before-write` | `failed` | the price | `leak_marker` | the price |
| `no-interruption` | `applied` | placeholder | `not_observed` | the price |

The first two rows share a state and differ in the store. So after a partial apply:

1. Keep the withholding id and the operation id.
2. Read each failed scope's item yourself.
3. If it holds the old value, the write did not happen: that scope is still to be withdrawn.
4. If it holds a placeholder, the write happened. Keep your own copy of the value and put it back when you restore.

The lab asserts the defect, so it will fail once the pinned core is fixed:

```javascript
assert.equal(held('sales'), VARIANT === undefined, 'F01: only a lost reply leaves the placeholder behind');
```
