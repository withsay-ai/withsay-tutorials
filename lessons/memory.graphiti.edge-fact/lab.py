"""I18: strike a fact on a graph edge, then find what could bring it back.

Run with: python3 scripts/run_lesson.py memory.graphiti.edge-fact
"""
import asyncio
import copy
import os
import sys

sys.path.insert(0, os.path.join(os.environ["WITHSAY_CORE"], "examples", "graphiti-python"))
from main import CLAIM, FACT, SESSION, T0, Edge, FakeGraphiti, witness  # noqa: E402  the example's fake backend
from withsay import AsyncClient  # noqa: E402
from withsay.graphiti import GraphitiConnector, WithsayStruck  # noqa: E402
from withsay.testing import Daemon  # noqa: E402

VARIANT = os.environ.get("LAB_VARIANT")  # paraphrased-extraction, competing-edit or edit-during-save
EPISODE = f"Call notes: {CLAIM} on Monday."
EDIT = "The customer asked for a callback about order A-17."
EXTRACTED = "A-17 got its money back on Monday." if VARIANT == "paraphrased-extraction" else FACT


def editor_first(graphiti):
    """Another writer replaces the fact: before the connector's re-read, or between that re-read and its save."""
    def edit():
        graphiti.driver.props["e1"]["fact"] = EDIT

    if VARIANT == "competing-edit":
        embed = graphiti.embedder.create

        async def create(input_data):
            graphiti.embedder.create = embed
            edit()
            return await embed(input_data)

        graphiti.embedder.create = create
    elif VARIANT == "edit-during-save":
        save = Edge.save

        async def save_late(edge, driver):
            Edge.save = save
            edit()
            await save(edge, driver)

        Edge.save = save_late


async def run(client):
    get = {"tool": "get_order", "args": {"order_id": "A-17"}, "result": {"id": "A-17", "status": "paid"}}
    bad = await witness(client, {"verb": "refunded", "object": "order", "id": "A-17", "text": CLAIM}, get)
    assert bad.verdict == "CONTRADICTED"

    graphiti = FakeGraphiti()
    await graphiti.add_episode("call", EPISODE, "support call", T0)  # the episode the fact came from
    await graphiti.add_triplet(None, Edge("e1", "support", FACT), None)  # its episodes list is ["ep-1"]
    await graphiti.add_triplet(None, Edge("e2", "support", "Customer prefers email over phone."), None)
    before = copy.deepcopy(graphiti.driver.props)
    guard = GraphitiConnector(graphiti, group_ids=["support"], session=SESSION, client=client)

    print("backend: fixture (the example's in-memory fake of graphiti_core.Graphiti); not a live provider")
    editor_first(graphiti)
    [change] = (await guard.strike(apply=True)).changes
    edge = graphiti.driver.props["e1"]
    changed = [uuid for uuid, props in graphiti.driver.props.items() if props != before[uuid]]

    if VARIANT in ("competing-edit", "edit-during-save"):
        kept = edge["fact"] == EDIT
        assert kept == (VARIANT == "competing-edit")
        print(f"strike of e1: {'applied' if change.applied else 'not applied, ' + change.skipped}")
        print(f"editor's fact on e1: {'kept' if kept else 'lost'}")
        return

    assert changed == ["e1"] and edge["episodes"] == ["ep-1"]
    print(f"strike: changed edge {', '.join(changed)}; its fact and embedding are rewritten; edge e2 unchanged")
    assert graphiti.episodes == [EPISODE]
    print(f"episode ep-1, named by e1: unchanged, still says '{EPISODE}'")
    try:
        await guard.add_episode("call-again", EPISODE, "support call", T0)
        refused = "no"
    except WithsayStruck:
        refused = "yes"
    assert refused == "yes"
    print(f"same episode through the connector's add_episode: refused {refused}")

    # A rebuild that reads ep-1 and writes the graph directly, going around the connector.
    await graphiti.add_triplet(None, Edge("e3", "support", EXTRACTED), None)
    print(f"a direct rebuild from ep-1 writes edge e3: {EXTRACTED}")
    again = (await guard.strike(apply=True)).changes
    marked = graphiti.driver.props["e3"]["fact"].startswith("STRUCK ")
    assert marked == bool(again) == (VARIANT is None)
    print(f"strike again: {len(again)} changed; e3 marked: {'yes' if marked else 'no'}")


with Daemon() as daemon:
    asyncio.run(run(AsyncClient(daemon.endpoint)))
