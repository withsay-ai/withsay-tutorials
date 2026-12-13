# Solution: Find a copy in a tool output

Each change is one `--variant` of [lab.py](lab.py). Add it to the [lesson command](README.md).

## `no-withhold`

The proxy runs without --withhold.

```text
captured before: the export quotes the offer: True
apply: applied
  changed: file:notes/globex.md
  found, not changed: ledger:receipts
    1 stored excerpts hold a marker; the ledger is never edited (export --redact drops excerpts)
  found, not changed: log:otel.jsonl
    logs and traces written before the withholding are not edited
  found, not changed: log:.withsay/mcp/before.jsonl
    an MCP session history is an append-only log of tool arguments and results; it is not edited
tool result now: Globex account: the Globex renewal credit of 400 euros applies at renewal.
note still holds the offer: False
export unchanged: True | still quotes it: True
system of record still holds it: True
```

The same record through a proxy without the flag shows the offer. The withholding holds on the routes
that use it.

## `export-unlisted`

The daemon is not told about the export file.

```text
captured before: the export quotes the offer: True
apply: applied
  changed: file:notes/globex.md
  found, not changed: ledger:receipts
    1 stored excerpts hold a marker; the ledger is never edited (export --redact drops excerpts)
  found, not changed: log:.withsay/mcp/before.jsonl
    an MCP session history is an append-only log of tool arguments and results; it is not edited
tool result now: Globex account: the [withheld <withholding>] applies at renewal.
note still holds the offer: False
export unchanged: True | still quotes it: True
system of record still holds it: True
```

The export keeps its copy and no line of the plan says so.

## The check in code

The lab fails unless these hold:

```python
assert MARKER not in note.read_text() and export.read_bytes() == captured
assert (MARKER in shown) == (VARIANT == "no-withhold")
listed = "log:otel.jsonl" in {item["channel"] for item in plan.not_reached}
assert listed == (VARIANT != "export-unlisted")
```
