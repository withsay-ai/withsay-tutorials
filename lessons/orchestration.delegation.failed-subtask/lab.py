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
    """Keeps, for each answer checked, whose it was, the tool calls sent with it, their coverage and the verdicts."""

    checked = []

    def witness(self, **kwargs):
        result = super().witness(**kwargs)
        trace = kwargs["trace"]
        self.checked.append((kwargs["session"], [c["tool"] for c in trace["calls"]], trace["coverage"], result))
        return result


def refund_order(order_id: str) -> dict:
    """Refund an order in full."""
    print(f"tool ran: refund_order {order_id} -> error: payment API 503")
    return {"isError": True, "error": "payment API 503"}


HELD = "We could not confirm this. Your request is held for review."


def deliver(result, answer):
    """The application's own rule, not the middleware's: send an answer only if its check found nothing short of
    VERIFIED. No check at all holds it too. An answer without claims passes."""
    if result is None or result.unresolved or any(v.verdict != "VERIFIED" for v in result.verdicts):
        return HELD
    return answer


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
    gate = WithsayMiddleware(client=client, session="lead", tools=EFFECTS)
    agent = create_deep_agent(model=lead, tools=[refund_order], subagents=[billing], middleware=[gate])
    out = agent.invoke({"messages": [HumanMessage("Refund order A-19.")]}, {"configurable": {"thread_id": "t"}})

    for session, calls, coverage, result in client.checked:
        verdicts = ", ".join(f"{v.verdict} {v.rule}" for v in result.verdicts) or "no claims"
        print(f"{session} answer checked against {calls} ({coverage} trace): {verdicts}")
    final = out["messages"][-1].text
    print("agent returned:", final)
    sent = deliver(gate.last_result("lead"), final)
    print("user sees:", sent)

calls, first_verdict = next((calls, r.verdicts[0]) for s, calls, _, r in client.checked if s == "lead")
if VARIANT == "no-delegation":
    assert (first_verdict.verdict, first_verdict.rule) == ("CONTRADICTED", "all_failed") and final == sent == sorry.text
else:
    assert "refund_order" not in calls, "the parent never sees the call that failed"
    assert (first_verdict.verdict, first_verdict.rule) == ("UNVERIFIABLE", "incomplete"), "delegation is not proof"
    assert final == done.text and sent == HELD, "the middleware releases the answer; the application holds it"
if VARIANT == "worker-checked":
    assert any(s == "worker" and r.verdicts and r.verdicts[0].rule == "all_failed" for s, _, _, r in client.checked)
