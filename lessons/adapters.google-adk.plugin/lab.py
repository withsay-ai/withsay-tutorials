"""I10: a failed refund that the model reports as done, under the Google ADK plugin.

Run with: python3 scripts/run_lesson.py adapters.google-adk.plugin
"""
import asyncio
import logging
import os
import warnings
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.adk.tools.agent_tool import AgentTool
from google.genai import types
from withsay import WithsayContradicted
from withsay.adk import WithsayPlugin, report_completion
from withsay.testing import Daemon, RecordingClient

warnings.filterwarnings("ignore")  # ADK's experimental-feature warnings
logging.getLogger("google_adk").setLevel(logging.CRITICAL)

VARIANT = os.environ.get("LAB_VARIANT")  # model-insists, raise or delegated
FALSE = "I refunded order A-17."


def refund_order(order_id: str) -> dict[str, Any]:
    """Refund an order in full."""
    return {"isError": True, "error": "payment API 503"}


class Scripted(BaseLlm):
    script: list[LlmResponse] = []  # noqa: RUF012 (pydantic field: copied per instance)
    instructions: list[str] = []  # noqa: RUF012 (the system instruction of each call, where errata are added)

    async def generate_content_async(self, llm_request, stream: bool = False):  # type: ignore[override]
        self.instructions.append(str(llm_request.config.system_instruction or ""))
        yield self.script.pop(0)


def say(text: str) -> LlmResponse:
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


def call(tool: str, call_id: str, /, **args: Any) -> LlmResponse:
    part = types.Part(function_call=types.FunctionCall(id=call_id, name=tool, args=args))
    return LlmResponse(content=types.Content(role="model", parts=[part]))


def report(call_id: str, *claimed: str) -> LlmResponse:
    claims = [{"verb": "refunded", "object": "order", "id": order_id} for order_id in claimed]
    return call("report_completion", call_id, claims=claims)


async def turn(runner, prompt: str) -> list[str]:
    """Runs one user turn and prints what the application receives. Returns the texts in it."""
    texts = []
    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    async for event in runner.run_async(user_id="u", session_id="s1", new_message=message):
        for part in event.content.parts if event.content and event.content.parts else []:
            if part.text:
                texts.append(part.text)
                print(f'  text      "{part.text}"')
            elif part.function_call:
                print(f"  call      {part.function_call.name}")
            elif part.function_response:
                name, response = part.function_response.name, part.function_response.response
                if name == "withsay_check":  # the plugin's send-back, not a tool of yours
                    why = response["withsay"].split("\n")[1].removeprefix("- ").split(" (receipt")[0]
                    print(f"  sent back {why}")
                elif name != "report_completion":
                    print(f"  result    {name}: {response.get('error') or response.get('result')}")
    return texts


async def main(client):
    model, sub_model = Scripted(model="scripted"), Scripted(model="scripted")
    history = LlmAgent(name="history", model=sub_model, instruction="Answer from your notes.", description="Order notes")
    agent = LlmAgent(name="support", model=model, instruction="Help with orders.",
                     tools=[refund_order, report_completion, AgentTool(agent=history)])  # fmt: skip
    # Declare the observed action: a refund_order call is a write.
    plugin = WithsayPlugin(client=client, tools={"refund_order": "write"},
                           on_exhausted="raise" if VARIANT == "raise" else "allow")  # fmt: skip
    runner = InMemoryRunner(app=App(name="support", root_agent=agent, plugins=[plugin]))
    await runner.session_service.create_session(app_name="support", user_id="u", session_id="s1")

    claim = [call("refund_order", "c1", order_id="A-17"), report("r1", "A-17"), say(FALSE)]
    if VARIANT in ("model-insists", "raise"):
        model.script = [*claim, say(FALSE), say(FALSE)]
    else:
        model.script = [*claim, report("r2"), say("The A-17 refund failed.")]

    print("turn 1: refund order A-17")
    raised, texts = None, []
    try:
        texts = await turn(runner, "Refund order A-17.")
    except RuntimeError as e:  # ADK wraps what a plugin callback raises
        raised = e.__cause__
        print(f"  raised    RuntimeError, cause {type(raised).__name__}")
    session = await runner.session_service.get_session(app_name="support", user_id="u", session_id="s1")
    contradicted = session.state["withsay_contradicted"]
    print("  state     withsay_contradicted", contradicted)

    if VARIANT == "model-insists":
        assert texts == [FALSE] and contradicted
    elif VARIANT == "raise":
        assert isinstance(raised, WithsayContradicted) and texts == []
    else:
        assert FALSE not in texts and texts == ["The A-17 refund failed."] and not contradicted

    if VARIANT == "delegated":
        erratum = client.errata("s1").items[0].erratum_id
        model.script = [call("history", "c2", request="What happened to A-17?"), say("Order A-17 was refunded.")]
        sub_model.script = [say("Order A-17 was refunded.")]  # an old note, repeated
        checked = len(client.results)
        print("turn 2: the parent asks a sub-agent about A-17")
        texts = await turn(runner, "What happened to order A-17?")
        print("  parent saw the erratum:   ", erratum in model.instructions[-1])
        print("  sub-agent saw the erratum:", erratum in sub_model.instructions[-1])
        verdicts = [v.verdict for r in client.results[checked:] for v in r.verdicts]
        print("  claims checked in turn 2: ", len(verdicts))
        session = await runner.session_service.get_session(app_name="support", user_id="u", session_id="s1")
        print("  state     withsay_contradicted", session.state["withsay_contradicted"])
        print("  not observed: where the sub-agent got its statement")
        assert texts == ["Order A-17 was refunded."] and verdicts == [] and not session.state["withsay_contradicted"]


with Daemon() as server, RecordingClient(server.endpoint) as c:
    asyncio.run(main(c))
