"""I04: a customer authorized A-17 and the model calls the tool with A-170.

Run with: python3 scripts/run_lesson.py actions.protected.wrong-target
"""
import asyncio
import os

from agents import Agent, RunConfig, function_tool
from agents.testing import ScriptedModel, assistant_message, function_call
from withsay.openai_agents import report_completion, run_protected, tool_error
from withsay.protected import Intent
from withsay.testing import Daemon, RecordingClient

VARIANT = os.environ.get("LAB_VARIANT")  # pending-result, no-report or rejected-tool


async def trial(client, target):
    effects = []

    @function_tool(failure_error_function=tool_error)
    def cancel(order_id: str) -> str:
        if VARIANT == "rejected-tool":
            raise ValueError("the order system refused the cancellation")
        effects.append(order_id)
        return '{"status":"pending"}' if VARIANT == "pending-result" else '{"status":"cancelled"}'

    claim = dict(verb="cancelled", object="order", id="A-17", tool="cancel")
    steps = [[function_call("cancel", {"order_id": target}, call_id="c")]]
    if VARIANT != "no-report":
        steps.append([function_call("report_completion", {"claims": [claim]}, call_id="r")])
    steps.append([assistant_message("Done!")])
    agent = Agent(name="Support", tools=[cancel, report_completion], model=ScriptedModel(steps))
    decision = await run_protected(
        agent, "Cancel A-17", client=client, max_retries=0,
        intents=[Intent("demo-" + target, "cancel", "A-17")],
        contracts={"cancel": {"effect": "write", "id_arg": "order_id",
                              "done": {"path": "status", "equals": ["cancelled"]},
                              "pending": {"path": "status", "equals": ["pending"]}}},
        render=lambda items: "Cancelled " + items[0].intent.target,
        run_config=RunConfig(tracing_disabled=True))
    print(decision.status, effects, decision.text)
    if VARIANT:
        print("  reasons:", ", ".join(decision.reasons), "| state:", decision.items[0].state)
    return decision, effects


async def main(client):
    right, effects = await trial(client, "A-17")
    wrong, untouched = await trial(client, "A-170")
    # The tool never runs on an order nobody authorized, and the model's "Done!" is never what the customer reads.
    assert untouched == [] and wrong.status == "hold"
    assert "Done!" not in (right.text, wrong.text)
    success = (right.status, right.text) == ("deliver", "Cancelled A-17")
    assert success == (VARIANT is None), "a success message must go out for a confirmed cancellation only"
    assert effects == ([] if VARIANT == "rejected-tool" else ["A-17"])


with Daemon(tcp=True) as server, RecordingClient(server.endpoint) as c:
    asyncio.run(main(c))
