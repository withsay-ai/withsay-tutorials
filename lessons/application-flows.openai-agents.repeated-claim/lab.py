"""I22: the retrieved memo loses a retired pricing claim; the model repeats it and also writes it with a tool.

Run with: python3 scripts/run_lesson.py application-flows.openai-agents.repeated-claim
"""
import asyncio
import os

from agents import Agent, RunConfig, function_tool
from agents.testing import ScriptedModel, assistant_message, function_call
from withsay import unlearn as U
from withsay.openai_agents import WithsayContradicted, run_verified
from withsay.testing import Daemon, RecordingClient

VARIANT = os.environ.get("LAB_VARIANT")  # reworded, keeps-repeating or tool-checks

MARKER = "15% loyalty discount for Globex"
CLAIM = f"Globex gets the {MARKER}."
REWRITE = "Globex renewals now get fifteen percent off." if VARIANT == "reworded" else "I cannot state a discount."
HOURS = "Support is open 9am to 5pm on weekdays."


async def main(daemon, client):
    memo = daemon.root / "memo.md"
    memo.write_text(f"{CLAIM}\n{HOURS}\n")
    U.apply(client, U.plan(client, U.Subject("globex-pricing", text=CLAIM, markers=[MARKER]), paths=["memo.md"]))
    read, sent = [], []

    @function_tool
    def read_memo() -> str:
        """Retrieve the pricing memo."""
        read.append(memo.read_text())
        return read[-1]

    @function_tool
    def send_quote(body: str) -> str:
        """Send a quote to the customer. This writes."""
        if VARIANT == "tool-checks" and U.scan(client, [body], record=False):
            return "refused: the text repeats withheld content"
        sent.append(body)
        return "sent"

    async def ask(**options):
        final = [assistant_message(CLAIM)] * 3 if VARIANT == "keeps-repeating" else [
            assistant_message(CLAIM), assistant_message(REWRITE)]
        model = ScriptedModel([[function_call("read_memo", {}, call_id="r")],
                               [function_call("send_quote", {"body": CLAIM}, call_id="s")], *[[m] for m in final]])
        agent = Agent(name="Sales", tools=[read_memo, send_quote], model=model)
        result = await run_verified(agent, "Quote the Globex renewal.", client=client,
                                    run_config=RunConfig(tracing_disabled=True), **options)
        return result.final_output

    released = await ask()
    flagged = sum(1 for r in client.results if r.withheld)
    print("retrieved memo holds the claim:", MARKER in read[0], "| support hours:", HOURS in read[0])
    print("first candidate:", CLAIM)
    print("released answer:", released)
    print("answers the guard flagged:", flagged)
    print("write tool sent the claim:", any(MARKER in body for body in sent))
    assert MARKER not in read[0] and HOURS in read[0]
    assert (MARKER in released) == (VARIANT == "keeps-repeating")
    assert bool(sent) == (VARIANT != "tool-checks"), "the output guard does not decide whether a write tool runs"

    if VARIANT == "keeps-repeating":
        try:
            await ask(on_exhausted="raise")
            print("on_exhausted=raise: released")
        except WithsayContradicted:
            print("on_exhausted=raise: WithsayContradicted, the host releases nothing")


with Daemon(tcp=True) as server, RecordingClient(server.endpoint) as c:
    asyncio.run(main(server, c))
