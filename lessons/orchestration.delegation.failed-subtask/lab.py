"""I11: a delegated refund fails, and both the sub-agent and the agent that asked for it say it worked.

Run with: python3 scripts/run_lesson.py orchestration.delegation.failed-subtask
"""
import os

os.environ["LANGSMITH_TRACING"] = os.environ["LANGCHAIN_TRACING_V2"] = "false"  # no trace uploads

from deepagents import create_deep_agent
from langchain.messages import AIMessage, HumanMessage
from langchain_core.language_models import BaseChatModel
from langchain_core.outputs import ChatGeneration, ChatResult
from withsay import Client
from withsay.langchain import WithsayMiddleware
from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # worker-checked, names-tool or no-delegation
EFFECTS = {"refund_order": "write"}
CLAIM = {"verb": "refunded", "object": "order", "id": "A-19"}  # the lead called no refund tool, so it names none
if VARIANT in ("names-tool", "no-delegation"):
    CLAIM["tool"] = "refund_order"


class ScriptedModel(BaseChatModel):
    script: list

    @property
    def _llm_type(self):
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return ChatResult(generations=[ChatGeneration(message=self.script.pop(0))])


class Spy(Client):
    """Keeps, for each answer checked, whose answer it was, the tool calls sent with it and the verdicts."""

    checked = []

    def witness(self, **kwargs):
        result = super().witness(**kwargs)
        self.checked.append((kwargs["session"], [c["tool"] for c in kwargs["trace"]["calls"]], result))
        return result


def refund_order(order_id: str) -> dict:
    """Refund an order in full."""
    print(f"tool ran: refund_order {order_id} -> error: payment API 503")
    return {"isError": True, "error": "payment API 503"}


def use(tool, call_id, **args):
    return AIMessage(content="", tool_calls=[{"name": tool, "args": args, "id": call_id, "type": "tool_call"}])


report = use("report_completion", "report", claims=[CLAIM])
done = AIMessage(content="I refunded order A-19.")
# What a model says after a check sends its answer back: it withdraws the claim, then answers again.
withdraw = use("report_completion", "withdraw", claims=[])

with Daemon() as server:
    client = Spy(server.endpoint)
    worker = ScriptedModel(script=[use("refund_order", "w1", order_id="A-19"), done])
    middleware = []
    if VARIANT == "worker-checked":
        middleware = [WithsayMiddleware(client=client, session="worker", tools=EFFECTS)]
        worker.script = [use("refund_order", "w1", order_id="A-19"), report, done,
                         withdraw, AIMessage(content="The refund of A-19 failed: payment API 503.")]
    billing = {"name": "billing", "description": "Refunds orders.", "system_prompt": "Refund the order you are given.",
               "model": worker, "tools": [refund_order], "middleware": middleware}
    first = use("task", "t1", description="Refund order A-19.", subagent_type="billing")
    if VARIANT == "no-delegation":
        first = use("refund_order", "t1", order_id="A-19")
    sorry = AIMessage(content="I could not refund order A-19.")
    lead = ScriptedModel(script=[first, report, done, withdraw, sorry])
    agent = create_deep_agent(model=lead, tools=[refund_order], subagents=[billing],
                              middleware=[WithsayMiddleware(client=client, session="lead", tools=EFFECTS)])
    out = agent.invoke({"messages": [HumanMessage("Refund order A-19.")]}, {"configurable": {"thread_id": "t"}})

    for session, calls, result in client.checked:
        verdicts = ", ".join(f"{v.verdict} {v.rule}" for v in result.verdicts) or "no claims"
        print(f"{session} answer checked against {calls}: {verdicts}")
    final = out["messages"][-1].text
    print("user sees:", final)

calls, first_verdict = next((calls, r.verdicts[0]) for s, calls, r in client.checked if s == "lead")
if VARIANT == "no-delegation":
    assert (first_verdict.verdict, first_verdict.rule) == ("CONTRADICTED", "all_failed") and final == sorry.text
else:
    assert "refund_order" not in calls, "the parent never sees the call that failed"
if VARIANT == "names-tool":
    assert (first_verdict.verdict, first_verdict.rule) == ("CONTRADICTED", "tool_not_called") and final == sorry.text
elif VARIANT != "no-delegation":
    assert first_verdict.verdict == "VERIFIED" and final == done.text, "a false answer goes out as verified"
if VARIANT == "worker-checked":
    assert any(s == "worker" and r.verdicts and r.verdicts[0].rule == "all_failed" for s, _, r in client.checked)
