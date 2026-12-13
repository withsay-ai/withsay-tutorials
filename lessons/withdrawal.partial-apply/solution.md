# Solution: Coordinate two stores and a file

The `lost-reply` variant of [lab.py](lab.py) raises after the write instead of before it.

```text
record W-0000: partly_applied
  2 store:langgraph:ops.u1: failed (the reply was lost)
destinations, read by the lab:
  store:langgraph:ops.u1: placeholder
retry inc-7 with the connection back: replayed True, new store writes: 0
new plan, applied as inc-7-follow-up: no_actions
restore W-0000: restored
destinations after the restore:
  file:memory/NOTES.md: holds the clause
  store:mem0:u1: holds the clause
  store:langgraph:ops.u1: placeholder
```

The report is wrong: the write landed. A new plan finds nothing left to act on, and the record stays
`partly_applied`. The restore then reports `restored` although the second store still holds the placeholder,
because the record says that write never happened. The original text of that item is not put back.

This is a known defect of the pinned core. Until a fixed version is pinned:

1. Treat `failed` after a connector exception as unknown.
2. Read each open destination and record what it holds.
3. Keep your own copy of anything a restore must bring back, and compare after every restore.
4. Do not report a withdrawal or a restore as done from the status word alone.

In the refused-connection case the record is accurate, and a new plan for the same subject covers the remaining
copy under a second withholding.
