# Solution: Hold a repeated pricing claim

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Released answer | Flagged | Write tool sent the claim |
| --- | --- | --- | --- | --- |
| none | | says it cannot state a discount | 1 | yes |
| `reworded` | the rewrite uses other words | states the discount | 1 | yes |
| `keeps-repeating` | every answer repeats the claim | holds the claim | 3 | yes |
| `tool-checks` | the tool scans its text first | says it cannot state a discount | 1 | no |

`keeps-repeating` is the case to remember. `run_verified` sends an answer back at most `max_retries` times, two by
default, and then releases the last one (`on_exhausted="allow"`). With `on_exhausted="raise"` it raises
`WithsayContradicted` and the host releases nothing.

For the write, the guardrail is not the place. The lab puts the check inside the tool:

```python
if VARIANT == "tool-checks" and U.scan(client, [body], record=False):
    return "refused: the text repeats withheld content"
```

That check matches markers too, and it does not authorize anything. For an action that needs a named target and a
confirmed result, use protected delivery, as in the lesson on the wrong cancellation.
