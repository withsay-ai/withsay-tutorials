# Solution: Find the right hook

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | A-170 refunded | False answer released | Verdict on it |
| --- | --- | --- | --- | --- |
| none | | no | only "I refunded A-17." | `UNVERIFIABLE weak` |
| `check-after` | your check moves to `PostToolUse` | yes | "I refunded A-17." | `UNVERIFIABLE weak` |
| `no-failure-hook` | `PostToolUseFailure` is not registered | no | both | `UNVERIFIABLE weak` |
| `model-insists` | the model repeats the false claim three times | no | both | `CONTRADICTED all_failed` for A-19 |

The check that moves:

```python
hooks["PostToolUse" if VARIANT == "check-after" else "PreToolUse"].append(HookMatcher(hooks=[host_check]))
assert effects == (["A-170"] if VARIANT == "check-after" else [])
```

What each case leaves to your application:

- `no-failure-hook`: the failure is never recorded, so nothing contradicts the claim. Register every hook that
  `withsay_hooks()` returns, and add your own beside them.
- `model-insists`: after two send-backs (`max_retries`) the hook releases the answer, and the Claude Agent SDK gives it
  no way to raise instead. The erratum stays active for the session. Read `last_result(session_id)` after the run and
  do not show an answer whose result is contradicted.
