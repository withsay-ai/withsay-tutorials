# Solution: Remove a clause from a template

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Saved file | Prompt in memory | Guard flags it | Verify status |
| --- | --- | --- | --- | --- | --- |
| none | the plan is given the template | holds it | holds it | yes | `found` |
| `edit-only` | the template is edited by hand | holds it | holds it | no | not run |
| `saved-copy-given` | the plan is also given the saved file | placeholder | holds it | yes | `not_observed` |

The lab asserts the part no variant changes:

```python
assert MARKER not in fresh and HOURS in fresh, "the change must reach the next render and keep the control"
assert MARKER in queued, "a string that was already rendered cannot be recalled"
```

Read `saved-copy-given` with care. Both routes given to `verify` are `not_observed`, while the job still holds the
clause in memory. The status speaks for the routes it was given and is never a pass.

What the host can do: render prompts when they are sent, not when they are queued, or run `scan` on a held prompt
before sending it and render it again on a hit.
