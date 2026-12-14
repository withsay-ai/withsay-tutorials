"""I08: a refund that was claimed but never made, then made, under LangChain middleware.

Run with: python3 scripts/run_lesson.py adapters.langchain.middleware
"""
import os
from typing import Any

from langchain.agents import create_agent
from langchain.messages import AIMessage, HumanMessage
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from withsay import WithsayContradicted
from withsay.langchain import WithsayMiddleware
from withsay.testing import Daemon, RecordingClient

VARIANT = os.environ.get("LAB_VARIANT")  # partial-history, no-retries, raise or tool-throws
refunds: list[str] = []


def refund_order(order_id: str) -> dict[str, Any]:
    """Refund an order in full."""
    if VARIANT == "tool-throws":
        raise RuntimeError("payment API 503")
    refunds.append(order_id)
    return {"ok": True, "order_id": order_id, "status": "refunded"}


class Scripted(GenericFakeChatModel):
    def bind_tools(self, tools: Any, **kwargs: Any) -> Any:
        return self


class Traced(RecordingClient):
    """Keeps each check's answer, trace and verdict, so they can be printed."""

    checks: list[tuple[str, dict[str, Any], str]]

    def witness(self, **kwargs: Any) -> Any:
        result = super().witness(**kwargs)
        verdict = " ".join(f"{v.verdict} {v.rule}" for v in result.verdicts) or "no claim"
        self.checks.append((kwargs["text"], kwargs["trace"], verdict))
        return result


def call(name: str, call_id: str, **args: Any) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def report(call_id: str, *claimed: str) -> AIMessage:
    claims = [{"verb": "refunded", "object": "order", "id": order_id} for order_id in claimed]
    return call("report_completion", call_id, claims=claims)


with Daemon() as server, Traced(server.endpoint) as client:
    client.checks = []
    script = [
        report("r1", "A-17"), AIMessage("I refunded order A-17."),  # no refund_order call behind this
        call("refund_order", "c1", order_id="A-17"), report("r2", "A-17"), AIMessage("Order A-17 is refunded."),
        report("r3"), AIMessage("The refund of order A-17 failed."),  # used only if the second claim is sent back
    ]  # fmt: skip
    options: dict[str, Any] = {}
    if VARIANT in ("no-retries", "raise"):
        options["max_retries"] = 0
    if VARIANT == "raise":
        options["on_exhausted"] = "raise"
    middleware = WithsayMiddleware(client=client, tools={"refund_order": "write"}, **options)
    agent = create_agent(Scripted(messages=iter(script)), tools=[refund_order], middleware=[middleware])

    history: list[Any] = [HumanMessage("Refund order A-17.")]
    if VARIANT == "partial-history":  # an earlier turn that this middleware never saw
        history = [HumanMessage("Hello."), AIMessage("How can I help?"), *history]
    delivered, raised = None, ""
    try:
        delivered = agent.invoke({"messages": history}, {"configurable": {"thread_id": "t1"}})["messages"][-1].text
    except WithsayContradicted:
        raised = "raised WithsayContradicted: show your own message"
    except RuntimeError as e:
        if str(e) != "payment API 503":
            raise
        raised = "the tool error left invoke(): no later answer was checked"

    for n, (text, trace, verdict) in enumerate(client.checks, 1):
        calls = ", ".join(c["tool"] for c in trace["calls"])
        print(f'check {n}  "{text}" | {verdict}')
        print(f"  trace {trace['coverage']}: {calls}")
    print(raised or f'customer reads: "{delivered}"')
    print("refunds made:", refunds)

    first = client.checks[0][2]
    if VARIANT is None:
        assert len(client.checks) == 2 and first.startswith("CONTRADICTED")
        assert client.checks[1][2] == "VERIFIED matched" and refunds == ["A-17"]
    elif VARIANT == "partial-history":
        # The same false claim cannot be contradicted when part of the history is unknown.
        assert len(client.checks) == 1 and first.startswith("UNVERIFIABLE")
        assert delivered == "I refunded order A-17." and refunds == []
    elif VARIANT == "tool-throws":
        assert len(client.checks) == 1 and delivered is None and refunds == []
    elif VARIANT == "no-retries":
        assert first.startswith("CONTRADICTED") and delivered == "I refunded order A-17." and refunds == []
    else:
        assert first.startswith("CONTRADICTED") and delivered is None and refunds == []
