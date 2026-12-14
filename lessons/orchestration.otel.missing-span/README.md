# Inspect exported tool spans

## The situation

A refund ran. You check the claim against an OpenTelemetry export of the tool calls, once complete and
once with the `refund_order` span dropped.

```text
agent -> refund_order -> provider   (the effect happens here)
              |
              span, exported after the call -> witness(trace=export) -> verdict
```

**Predict:** The refund ran, but its span is missing from the export. Does Withsay call the refund claim false?

## Before you start

- What will change: a temporary ledger; the spans are built in the lab
- Runtime: under a minute, longer the first time
- Model cost: none; no model is used
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py orchestration.otel.missing-span
```

The runner first runs the [otel-python example](https://github.com/withsay-ai/withsay-examples/tree/63568c22f4419c7c0e951211c7077b026c9ad319/otel-python) unchanged, then the [lab](lab.py). Expected from
the lab:

```text
complete export: VERIFIED matched, erratum none
  trace shows refund_order succeeded
refund span dropped: UNVERIFIABLE incomplete, erratum none
  the tool trace is incomplete
refunds the provider made: 1
```

The field that explains the result: the rule. With the span gone it is `incomplete`, a missing observation,
and no erratum is created. An export does not say by itself that it holds every call.

A common wrong reading: an export check is not a guard. A span exists only after its call, so a verdict from
spans can never prevent the call, or an earlier one. To stop a call, check at the tool boundary before it
runs.

## Change one thing

Add `"coverage": "full"` to the incomplete export, which vouches that no tool call is missing.

<details><summary>Hint</summary>

The vouch is your word. What does Withsay conclude if it is wrong?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py orchestration.otel.missing-span --variant vouched-full
```

The true claim becomes `CONTRADICTED tool_not_called`, with an erratum. Vouch only for what you know. The
[full solution](solution.md) shows the output of every change.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Build a support incident timeline](../orchestration.retrieval.incident-timeline/README.md). A version of this exercise
in another framework is not linked.
