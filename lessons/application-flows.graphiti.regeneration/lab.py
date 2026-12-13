"""A11: an edge fact is withheld; the episode that states it survives and a job rebuilds the graph from it.

The graph is the in-file fake of the pinned example (a fixture, not Graphiti or a database). It never extracts facts:
`rebuild` below is a script standing in for the extraction a real pipeline runs.
Run with: python3 scripts/run_lesson.py application-flows.graphiti.regeneration
"""
import asyncio
import os
import sys

from withsay import AsyncClient
from withsay import unlearn as U
from withsay.graphiti import GraphitiConnector, WithsayStruck
from withsay.revocation import Control, Source, retrieval_route
from withsay.testing import Daemon

sys.path.insert(0, os.path.join(os.environ["WITHSAY_CORE"], "examples/unlearn-graphiti-python"))
from main import T0, Edge, FakeGraphiti  # noqa: E402  the example's fixture classes; the example itself is not run

VARIANT = os.environ.get("LAB_VARIANT")  # guarded-writer or reworded-episode

MARKER = "15% loyalty discount for Globex"
FACT = f"The {MARKER} applies to every renewal."
SHIPPING = "Orders ship within 5 business days."
REWORDED = "Globex renewals get fifteen percent off."


async def main(client):
    graphiti = FakeGraphiti()
    for uuid, fact in (("e1", FACT), ("e2", SHIPPING)):
        await graphiti.add_triplet(None, Edge(uuid, "support", fact), None)
    email = REWORDED if VARIANT == "reworded-episode" else FACT  # an episode the withholding does not rewrite
    await graphiti.add_episode("sales-email", email, "email", T0, group_id="support")
    graph = GraphitiConnector(graphiti, group_ids=["support"], session=None, client=client, name="graphiti:support")

    async def retrieved():
        edges = await graphiti.search("Globex discount orders", group_ids=["support"], num_results=5)
        return " ".join(e.fact for e in edges)

    embeds = graphiti.embedder.calls
    planned = await U.aplan(client, U.Subject("globex-discount", text=FACT, markers=[MARKER]), [graph], recovery=True)
    applied = await U.aapply(client, planned, [graph])
    print("edge facts re-embedded by the withholding:", graphiti.embedder.calls - embeds)
    print("retrieval states the fact after the withholding:", MARKER in await retrieved())

    async def rebuild():  # the scripted extraction: one edge from the surviving episode
        edge = Edge("e3", "support", graphiti.episodes[0])
        if VARIANT is None:
            await graphiti.add_triplet(None, edge, None)  # straight into the graph
        else:
            await graph.add_triplet(None, edge, None)  # through the connector, which checks the text first

    try:
        await rebuild()
        print("rebuild from the surviving episode: written")
    except WithsayStruck:
        print("rebuild from the surviving episode: refused")

    context = await retrieved()
    print("retrieval states the discount in the original words:", MARKER in context)
    print("retrieval states the discount in other words:", REWORDED in context, "| shipping terms:", SHIPPING in context)

    scan = await graph.locate()
    route = retrieval_route(graph.channel, lambda _q: scan.items, ["Globex discount"], id=lambda i: i.id,
                            text=lambda i: i.text, complete=scan.complete)
    control = Control(Source("shipping-terms", text=SHIPPING), ["ship within 5 business days"])
    result = await U.averify(client, applied.id, [graph], routes=[route], control=control)
    print(f"verify every edge: {result.routes[0]['rule']}, status {result.status}")
    print("plan listed as not reached:", ", ".join(sorted({n["channel"] for n in planned.not_reached})))

    assert SHIPPING in context
    assert (MARKER in context) == (VARIANT is None), "only the unguarded writer brings the original words back"
    assert (REWORDED in context) == (VARIANT == "reworded-episode")


async def run(endpoint):
    async with AsyncClient(endpoint) as client:
        await main(client)


with Daemon() as daemon:
    asyncio.run(run(daemon.endpoint))
