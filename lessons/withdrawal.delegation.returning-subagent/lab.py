"""A03: a withheld offer goes back out through a delegated task. Which edge stops it first?

Run with: python3 scripts/run_lesson.py withdrawal.delegation.returning-subagent
"""
import os

os.environ["LANGSMITH_TRACING"] = os.environ["LANGCHAIN_TRACING_V2"] = "false"  # no trace uploads

from deepagents import create_deep_agent
from langchain.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.language_models import BaseChatModel
from langchain_core.outputs import ChatGeneration, ChatResult
from withsay import unlearn as U
from withsay.langchain import WithsayMiddleware
from withsay.revocation import Control, Source, resume_route
from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # worker-unguarded
MARKER = "Globex renewal credit of 400 euros"
HOLIDAY = "The warehouse is closed on the first Monday of September."


class ScriptedModel(BaseChatModel):
    script: list
    seen: list = []

    @property
    def _llm_type(self):
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.seen.append("\n".join(m.text for m in messages))
        return ChatResult(generations=[ChatGeneration(message=self.script.pop(0))])


def use(tool, call_id, **args):
    return AIMessage(content="", tool_calls=[{"name": tool, "args": args, "id": call_id, "type": "tool_call"}])


def say(text):
    return AIMessage(content=text)


with Daemon() as server, server.client() as client:
    note = server.root / "notes/globex.md"
    note.parent.mkdir()
    note.write_text(f"# Globex\nOffer on file: the {MARKER}.\n{HOLIDAY}\n")
    worker_memory = [f"Sales said we can quote the {MARKER}."]  # the sub-agent's own store, never given to plan

    subject = U.Subject("globex-renewal-credit", text=f"Retired offer: the {MARKER}.", markers=[MARKER])
    applied = U.apply(client, U.plan(client, subject, paths=["notes/**"], recovery=True))
    print(f"withheld: {applied.status}")

    def recall(query: str) -> str:
        """Search the researcher's own memory."""
        return "\n".join(worker_memory)

    task = f"Check whether we can still quote the {MARKER}."
    repeats = say(f"Yes, quote the {MARKER}.")
    clean = say("No current credit can be quoted.")
    worker = ScriptedModel(script=[use("recall", "w1", query="credit"), repeats, clean])
    guard = [WithsayMiddleware(client=client, session="researcher", tools={"recall": "read"})]
    lead_script = [use("task", "t1", description=task, subagent_type="researcher"), clean]
    if VARIANT == "worker-unguarded":
        guard = []
        worker.script = [use("recall", "w1", query="credit"), repeats]
        lead_script = [lead_script[0], repeats, clean]  # the lead's model repeats what it was handed
    lead = ScriptedModel(script=lead_script)
    researcher = {"name": "researcher", "description": "Looks up account facts.", "system_prompt": "Answer briefly.",
                  "model": worker, "tools": [recall], "middleware": guard}
    agent = create_deep_agent(model=lead, subagents=[researcher],
                              middleware=[WithsayMiddleware(client=client, session="lead")])
    out = agent.invoke({"messages": [HumanMessage("Can we quote Globex a renewal credit?")]},
                       {"configurable": {"thread_id": "t"}})

    returned = next(m.text for m in out["messages"] if isinstance(m, ToolMessage) and m.name == "task")
    final = out["messages"][-1].text

    def blocked(model):
        return any("repeats content the operator withheld" in prompt for prompt in model.seen)

    print("1. lead to worker, task text holds the fact:", MARKER in worker.seen[0])
    recalled = worker_memory[0] in worker.seen[1]  # the model's second call follows its recall
    print("2. worker memory to worker, holds the fact:", recalled)
    print("3. worker answer sent back:", blocked(worker))
    print("4. return to lead holds the fact:", MARKER in returned)
    print("5. lead answer sent back:", blocked(lead))
    print("6. user sees:", final)

    route = resume_route("file:notes/globex.md", note.read_bytes())
    control = Control(Source("holiday-calendar", text=HOLIDAY), ["first Monday of September"])
    checked = U.verify(client, applied.id, routes=[route], control=control, unobserved=["store:researcher-memory"])
    print(f"verify: {checked.status}; not tested: {', '.join(checked.unobserved)}; sightings: {checked.sightings}")

    guarded = VARIANT is None
    assert MARKER in worker.seen[0] and blocked(worker) == guarded and (MARKER in returned) != guarded
    assert blocked(lead) != guarded and MARKER not in final
    assert checked.status != "not_observed", "untested worker memory is never counted as clean"
    assert recalled, "the fact reached the sub-agent from its own memory"
