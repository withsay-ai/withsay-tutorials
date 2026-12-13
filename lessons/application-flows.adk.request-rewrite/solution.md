# Solution: Inspect a request rewrite

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Model request holds it | Quote sent with it |
| --- | --- | --- | --- |
| none | | no | yes |
| `no-rewrite` | `withhold_context=False` | yes | yes |
| `write-tool-listed` | `write_tools=("send_quote",)` | no | yes |
| `tool-checks` | the tool scans its text first | no | no |

In every variant the released answer does not hold the claim, and the session's stored events still do.

The check that stops the write is the tool's own:

```python
if VARIANT == "tool-checks" and U.scan(client, [body], record=False):
    return {"error": "the text repeats withheld content"}
```

It matches the markers you gave and nothing else. A reworded quote passes it, and it does not say who may send a
quote. For that, keep authorization in the system that sends.
