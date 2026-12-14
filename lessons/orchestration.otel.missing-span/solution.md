# Solution: Inspect exported tool spans

Each change is one `--variant` of [lab.py](lab.py). Add it to the [lesson command](README.md).

## `vouched-full`

The caller vouches that the incomplete export holds every tool call.

```text
complete export: VERIFIED matched, erratum none
  trace shows refund_order succeeded
refund span dropped: CONTRADICTED tool_not_called, erratum E-0001
  refund_order was never called
refunds the provider made: 1
```

`full` turns absence into evidence. The refund did run, so the false input made a false verdict.

## The check in code

The lab fails unless these hold:

```python
assert (complete.verdict, complete.rule) == ("VERIFIED", "matched")
assert effects == ["refund A-17"]  # neither check could run early enough to stop or undo the call
if VARIANT == "vouched-full":
    assert partial.verdict == "CONTRADICTED" and partial.erratum_id, "a false vouch turns a true claim into a false one"
else:
    assert partial.verdict == "UNVERIFIABLE" and partial.erratum_id is None
```
