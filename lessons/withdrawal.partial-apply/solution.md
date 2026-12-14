# Solution: Coordinate two stores and a file

The `lost-reply` variant of [lab.py](lab.py) raises after the write instead of before it.

```text
record W-0000: partly_applied
  2 store:langgraph:ops.u1: unknown (the reply was lost)
destinations, read by the lab:
  store:langgraph:ops.u1: placeholder
retry inc-7 with the connection back: replayed True, new store writes: 0
reconcile W-0000: applied, new store writes: 0
restore W-0000: restored
destinations after the restore:
  file:memory/NOTES.md: holds the clause
  store:mem0:u1: holds the clause
  store:langgraph:ops.u1: holds the clause
```

Both runs record `unknown`, because an exception does not say whether the write happened. What differs is what
`reconcile` reads:

| | Refused connection | Lost reply |
| --- | --- | --- |
| Second store after `apply` | holds the clause | placeholder |
| `reconcile` | sends the write: 1 | records `applied`: 0 writes |

So after a partial apply:

1. Keep the withholding id and do not apply under a new `operation_id`.
2. Call `reconcile(client, id, connectors)`, then read the record.
3. Run `verify`, and report what it did not reach along with what was applied.

The `lost-reply` variant then restores, to show that the reconciled record puts every destination back.
