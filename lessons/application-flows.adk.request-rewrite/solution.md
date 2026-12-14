# Solution: Inspect a request rewrite

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Model request holds it | Quote sent with it |
| --- | --- | --- | --- |
| none | | no | yes |
| `no-rewrite` | `withhold_context=False` | yes | yes |
| `write-tool-listed` | `write_tools=("send_quote",)`, `write_args=("body",)` | no | no |
| `tool-checks` | the tool scans its text first | no | no |

In every variant the released answer does not hold the claim, and the session's stored events still do.

## Listed write tools are checked

In `write-tool-listed` the plugin scans the `body` argument before `send_quote` runs, and refuses a text that holds a
marker of an active withholding:

```python
assert bool(sent) == (VARIANT not in ("write-tool-listed", "tool-checks"))
if VARIANT == "write-tool-listed":  # refused by the plugin, and the notice does not repeat the claim
    assert "withheld" in returned["error"] and MARKER not in returned["error"]
```

Its limits:

- A tool that is not in `write_tools` is not checked: that is the lesson without a change.
- Only the first argument of `write_args` that the call holds is checked.
- `withheld="report"` records the hit and lets the write run; `"off"` sends no scan.

## A check inside the tool

`tool-checks` puts the scan in the tool's own code, so it holds whichever adapter calls the tool:

```python
if VARIANT == "tool-checks" and U.scan(client, [body], record=False):
    return {"error": "the text repeats withheld content"}
```

Both checks match the markers you gave and nothing else. A reworded quote passes, and neither says who may send a
quote. For that, keep authorization in the system that sends.
