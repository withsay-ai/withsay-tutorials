# Solution: Track provider identity in JavaScript

Each variant changes one thing in [lab.ts](lab.ts). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Struck memory | Held memory | Application query at the end |
| --- | --- | --- | --- | --- |
| none | | `m1`, same id | deleted, restored as `m4` | `m1, m2, m4` |
| `user-only-filters` | the connector filters by `user_id` only | `m1`, same id | restored as `m4` | `m1, m2` |
| `competing-edit` | the clause is edited after the plan | `m1`, same id | `m3` skipped | `m1, m2, m3` |

Give the connector the same identity filters the application retrieves with, then check retrieval after a restore:

```javascript
const visible = (await found()).split(', ').includes(added);
assert.equal(visible, VARIANT === undefined);
```

In `competing-edit` the apply is `partly_applied`: the item is `skipped` because it changed since the plan, and the
editor's text stays. Plan again to include the new text. An edit that lands later, between the connector's own read
and its delete, has no such protection.
