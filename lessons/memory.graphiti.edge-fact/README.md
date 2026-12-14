# Correct an edge fact

## The situation

A call note says an order was refunded, and a fact on a graph edge repeats it. The refund never happened. The edge
lists the episode it came from. **Predict:** which entity does a strike change, and what could write the fact again?

## Before you start

- What will change: an in-memory graph, and a ledger of a local daemon in a temporary directory
- Backend: fixture, the example's in-memory fake of `graphiti_core.Graphiti`; no database and no live provider
- Runtime: under a minute, longer the first time
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py memory.graphiti.edge-fact
```

The runner first runs the [Graphiti
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/graphiti-python)
unchanged, then the [lab](lab.py). Expected:

```text
backend: fixture (the example's in-memory fake of graphiti_core.Graphiti); not a live provider
strike: changed edge e1; its fact and embedding are rewritten; edge e2 unchanged
episode ep-1, named by e1: unchanged, still says 'Call notes: Order A-17 was refunded on Monday.'
same episode through the connector's add_episode: refused yes
a direct rebuild from ep-1 writes edge e3: Order A-17 was refunded on Monday.
strike again: 1 changed; e3 marked: yes
```

The field that explains the result: the edge's `episodes` list. Only edge `e1` changed. Episode `ep-1` still holds the
claim, so anything that extracts facts from it again can write the claim again.
A common wrong reading: a struck edge is not a corrected source. It does not expire either, so search still returns it
with the marker.

## Change one thing

Let the rebuild from the episode write the fact in other words.

<details><summary>Hint</summary>

The strike matches the claim's wording, and an extraction model chooses its own.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py memory.graphiti.edge-fact --variant paraphrased-extraction
```

The new edge `e3` is not matched and stays unmarked. To keep the claim from coming back, correct or remove the episode
in your own pipeline. The [full solution](solution.md) also adds two competing edits.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Trace a paraphrased copy](../memory.mem0.paraphrased-copy/README.md), which finds some reworded copies by a tag.
