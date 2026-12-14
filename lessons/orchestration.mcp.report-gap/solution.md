# Solution: Compare reports at the MCP proxy

Each change is one `--variant` of [lab.py](lab.py). Add it to the [lesson command](README.md).

## `call-not-made`

The agent reports the refund without ever calling the tool.

```text
silent session: tool error: True | the final text never reaches the proxy
  ledger entries: 0 | withsay verify exit: 0
reported session: UNVERIFIABLE incomplete, sent back: False
  ledger entries: 1 | withsay verify exit: 0
session histories: reported.jsonl, silent.jsonl
```

A missing call is a gap in observation at this boundary, not proof that the claim is false.

## The check in code

The lab fails unless these hold:

```python
assert silent[0]["isError"] and after_silent == 0, "a session that reports nothing has no verdict"
if VARIANT == "call-not-made":
    assert verdict["verdict"] == "UNVERIFIABLE" and not reported[-1]["isError"]
else:
    assert (verdict["verdict"], verdict["rule"]) == ("CONTRADICTED", "all_failed") and reported[-1]["isError"]
```
