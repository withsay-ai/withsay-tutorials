# Find a copy in a tool output

## The situation

A retired offer is in a note and in an account record that a tool returns. An agent has said it once, so a
telemetry export quotes it. You now withhold the offer.

```text
system of record -> withsay mcp --withhold -> agent
notes/globex.md     (file)
otel.jsonl          (export written before the withholding)
```

**Predict:** An offer is withheld after a telemetry export quoted it. Which copies change?

## Before you start

- What will change: a note gets a placeholder; a temporary ledger and export are written
- Runtime: under a minute, longer the first time
- Model cost: none; the client is scripted and the lab starts no model
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

> **Known defects at this core.** A connector write whose reply is lost can be reported as failed although it
> happened (F01). Restoring one of two overlapping withholdings can put back text the other still covers (F02). This
> lesson uses one withholding and never restores. After a failed write, read the stored text yourself, and do not
> restore while another withholding covers the same text.

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.tool-output.export-copy
```

The runner first runs the [unlearn-mcp-otel-python example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/unlearn-mcp-otel-python) unchanged, then the [lab](lab.py). Expected from
the lab:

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
tool result now: Globex account: the [withheld <withholding>] applies at renewal.
note still holds the offer: False
export unchanged: True | still quotes it: True
system of record still holds it: True
```

The field that explains the result: the two lists from `plan`. The note is under `changed`. The export is
under `found, not changed`, with the reason. Who follows up is your decision, because Withsay names no owner:

| Copy | State after apply | Who should follow up (suggested) |
| --- | --- | --- |
| The note | placeholder | nobody |
| The export `otel.jsonl` | still quotes the offer | whoever runs the telemetry pipeline |
| The proxy session history | listed as not edited | whoever keeps the project directory |
| An excerpt in the ledger | kept | the ledger operator, with `export --redact` for copies sent out |
| The system of record | still holds it; not in either list | the owner of the data |

A common wrong reading: a placeholder in the tool result does not mean the offer is gone. It is replaced on
the way to the agent, on this route, while the proxy runs with `--withhold`.

## Change one thing

Start the daemon without `--otel-file`, so it is not told about the export. Is the export still listed?

<details><summary>Hint</summary>

How would `plan`, given only `notes/**`, know that `otel.jsonl` exists?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.tool-output.export-copy --variant export-unlisted
```

The export is not listed at all, although it still quotes the offer. A list of what was not reached is not
a list of every copy. Keep your own inventory of exports. The [full solution](solution.md) shows the output of every
change.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Withdraw between iterations](../withdrawal.loop.between-iterations/README.md). A version of this exercise in another
framework is not linked.

For copies that a plan cannot find by itself, take
[Trace a memo to its chunks](../application-flows.rag.memo-derivatives/README.md).
