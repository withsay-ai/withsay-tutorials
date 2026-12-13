# Compare reports at the MCP proxy

## The situation

An MCP client refunds an order through `withsay mcp`. The refund fails. In one session the agent only
answers; in another it first calls `report_completion`.

```text
client -> withsay mcp -> orders server
          tool calls: kept in a session history
          report_completion: claims checked, receipts written to the ledger
client -> user: the final text never passes the proxy
```

**Predict:** A refund fails behind the MCP proxy and the agent never calls report_completion. What does the ledger say?

## Before you start

- What will change: a project directory with its ledger, in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; the client is scripted and the lab starts no model
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py orchestration.mcp.report-gap
```

The runner first runs the [mcp example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/mcp) unchanged, then the [lab](lab.py). Expected from
the lab:

```text
silent session: tool error: True | the final text never reaches the proxy
  ledger entries: 0 | withsay verify exit: 0
reported session: CONTRADICTED all_failed, sent back: True
  ledger entries: 2 | withsay verify exit: 0
session histories: reported.jsonl, silent.jsonl
```

The field that explains the result: the number of ledger entries. The silent session has none, although its
tool call failed. Silence is a route nobody checked, not a pass.

A common wrong reading: `withsay verify` exit 0 says that the ledger is intact. It does not say that any
answer was checked. The proxy cannot stop a call before it runs, and it cannot make an agent report. When
you can, use a framework adapter, which sees every tool call and the final answer.

## Change one thing

In the reported session, claim the refund without calling `refund_order`. Is the claim called false?

<details><summary>Hint</summary>

Can the proxy know that no other path made the refund?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py orchestration.mcp.report-gap --variant call-not-made
```

The verdict is `UNVERIFIABLE incomplete` and the report is not sent back. The proxy sees only the tools
behind it. The [full solution](solution.md) shows the output of every change.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Inspect exported tool spans](../orchestration.otel.missing-span/README.md). A version of this exercise in another
framework is not linked.
