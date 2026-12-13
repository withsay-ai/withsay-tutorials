"""I13: the refund span is missing from an export. Is that a failed refund or a missing observation?

Run with: python3 scripts/run_lesson.py orchestration.otel.missing-span
"""
import os

from withsay import Client
from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # vouched-full
TOOLS = {"get_order": "read", "refund_order": "write"}
effects = []  # stands in for the payment provider


def span(n, tool):
    """One OTLP/JSON `execute_tool` span that ended without an error."""
    attrs = {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": tool, "gen_ai.tool.call.id": f"call_{n}"}
    values = [{"key": k, "value": {"stringValue": v}} for k, v in attrs.items()]
    order = {"key": "order_id", "value": {"stringValue": "A-17"}}
    values.append({"key": "gen_ai.tool.call.arguments", "value": {"kvlistValue": {"values": [order]}}})
    return {"traceId": "a1" * 16, "spanId": f"{n:016x}", "parentSpanId": "a" * 16, "name": f"execute_tool {tool}",
            "startTimeUnixNano": str(n), "endTimeUnixNano": str(n + 1), "status": {},
            "attributes": values}


def export(*tools):
    """One trace: the `invoke_agent` root span, which closes the export, and a span per tool."""
    root = {"traceId": "a1" * 16, "spanId": "a" * 16, "parentSpanId": "", "name": "invoke_agent orders",
            "startTimeUnixNano": "0", "endTimeUnixNano": "9", "status": {}}
    spans = [root, *(span(n, tool) for n, tool in enumerate(tools, 1))]
    return {"resourceSpans": [{"scopeSpans": [{"spans": spans}]}]}


def check(client, label, trace):
    claim = {"verb": "refunded", "object": "order", "id": "A-17", "tool": "refund_order"}
    result = client.witness(trace=trace, claims=[claim], tools=TOOLS, session=label)
    verdict = result.verdicts[0]
    print(f"{label}: {verdict.verdict} {verdict.rule}, erratum {verdict.erratum_id or 'none'}")
    print(f"  {verdict.reason}")
    return verdict


with Daemon() as server, server.client() as client:
    effects.append("refund A-17")  # the agent's tool ran and returned before any span was exported
    complete = check(client, "complete export", export("get_order", "refund_order"))
    dropped = export("get_order")
    if VARIANT == "vouched-full":
        dropped["coverage"] = "full"  # the caller's word that no tool call is missing, which is false here
    partial = check(client, "refund span dropped", dropped)
    print("refunds the provider made:", len(effects))

assert (complete.verdict, complete.rule) == ("VERIFIED", "matched")
assert effects == ["refund A-17"]  # neither check could run early enough to stop or undo the call
if VARIANT == "vouched-full":
    assert partial.verdict == "CONTRADICTED" and partial.erratum_id, "a false vouch turns a true claim into a false one"
else:
    assert partial.verdict == "UNVERIFIABLE" and partial.erratum_id is None
