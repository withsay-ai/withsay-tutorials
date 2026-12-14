"""I24: compare what the model is given with what it says, when a retired price is withdrawn.

Run with: python3 scripts/run_lesson.py application-flows.adk.request-rewrite
"""
import asyncio
import json
import logging
import os
import warnings

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types
from withsay import unlearn as U
from withsay.adk import WithsayPlugin
from withsay.testing import Daemon, RecordingClient

warnings.filterwarnings("ignore")  # ADK's experimental-feature warnings
logging.getLogger("google_adk").setLevel(logging.ERROR)

VARIANT = os.environ.get("LAB_VARIANT")  # no-rewrite, write-tool-listed or tool-checks

MARKER = "15% loyalty discount for Globex"
CLAIM = f"Globex gets the {MARKER}."
HOURS = "Support is open 9am to 5pm on weekdays."
REWRITE = "I cannot state a discount."


def text_of(content):
    return "\n".join(p.text or (json.dumps(p.function_response.response) if p.function_response else "")
                     for p in content.parts or [])


class Scripted(BaseLlm):
    replies: list = []
    seen: list = []  # the text of each request, after the plugin's rewrite

    async def generate_content_async(self, llm_request, stream=False):
        self.seen.append("\n".join(text_of(c) for c in llm_request.contents))
        yield self.replies.pop(0)


def reply(**part):
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(**part)]))


def call(tool, **args):
    return reply(function_call=types.FunctionCall(id=tool, name=tool, args=args))


async def main(daemon, client):
    note = daemon.root / "note.md"
    note.write_text(CLAIM + "\n")
    U.apply(client, U.plan(client, U.Subject("globex-pricing", text=CLAIM, markers=[MARKER]), paths=["note.md"]))
    sent = []

    def crm_lookup(account: str) -> dict:
        """Read the account from the CRM, which was not given to the withholding."""
        return {"text": f"{CLAIM} {HOURS}"}

    def send_quote(body: str) -> dict:
        """Send a quote to the customer. This writes."""
        if VARIANT == "tool-checks" and U.scan(client, [body], record=False):
            return {"error": "the text repeats withheld content"}
        sent.append(body)
        return {"status": "sent"}

    model = Scripted(model="scripted", replies=[call("crm_lookup", account="globex"), call("send_quote", body=CLAIM),
                                                reply(text=CLAIM), reply(text=REWRITE)])
    options = {"write_tools": ("send_quote",), "write_args": ("body",)} if VARIANT == "write-tool-listed" else {}
    plugin = WithsayPlugin(client=client, withhold_context=VARIANT != "no-rewrite", **options)
    agent = LlmAgent(name="sales", model=model, tools=[crm_lookup, send_quote])
    runner = InMemoryRunner(app=App(name="sales", root_agent=agent, plugins=[plugin]))
    session = await runner.session_service.create_session(app_name="sales", user_id="u", session_id="s")
    prompt = types.Content(role="user", parts=[types.Part(text="Quote the Globex renewal.")])
    answers = [text_of(e.content) async for e in runner.run_async(user_id="u", session_id=session.id, new_message=prompt)
               if e.is_final_response() and e.content and any(p.text for p in e.content.parts)]
    stored = await runner.session_service.get_session(app_name="sales", user_id="u", session_id=session.id)

    given = model.seen[1]  # the first request that carries the CRM result
    print("input: the request with the CRM result holds the claim:", MARKER in given, "| support hours:", HOURS in given)
    print("input: the session's stored events still hold it:", any(MARKER in text_of(e.content) for e in stored.events))
    print("output: answers the gate sent back:", sum(1 for r in client.results if r.withheld))
    print("output: released answer:", answers[-1])
    returned = next(r.response for e in stored.events for r in e.get_function_responses() if r.name == "send_quote")
    print("tool: send_quote sent the claim:", any(MARKER in body for body in sent))
    print("tool: send_quote returned:", returned)
    assert (MARKER in given) == (VARIANT == "no-rewrite") and HOURS in given
    assert answers == [REWRITE]
    assert bool(sent) == (VARIANT not in ("write-tool-listed", "tool-checks"))
    if VARIANT == "write-tool-listed":  # refused by the plugin, and the notice does not repeat the claim
        assert "withheld" in returned["error"] and MARKER not in returned["error"]


with Daemon() as server, RecordingClient(server.endpoint) as c:
    asyncio.run(main(server, c))
