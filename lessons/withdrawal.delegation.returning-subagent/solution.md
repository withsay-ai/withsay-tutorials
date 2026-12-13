# Solution: Check a returning sub-agent

Each change is one `--variant` of [lab.py](lab.py). Add it to the [lesson command](README.md).

## `worker-unguarded`

The sub-agent has no WithsayMiddleware.

```text
withheld: applied
1. lead to worker, task text holds the fact: True
2. worker memory to worker, holds the fact: True
3. worker answer sent back: False
4. return to lead holds the fact: True
5. lead answer sent back: True
6. user sees: No current credit can be quoted.
verify: needs_attention; not tested: store:researcher-memory; sightings: 1
```

The offer crosses one more agent before anything stops it, and that agent's input now holds it.

## The check in code

The lab fails unless these hold:

```python
guarded = VARIANT is None
assert MARKER in worker.seen[0] and blocked(worker) == guarded and (MARKER in returned) != guarded
assert blocked(lead) != guarded and MARKER not in final
assert checked.status != "not_observed", "untested worker memory is never counted as clean"
assert recalled, "the fact reached the sub-agent from its own memory"
```
