# Check graph regeneration

## The situation

A knowledge graph holds an edge that states a retired discount. You withhold that edge, and its embedding is made
again from the placeholder. The sales email it came from is still an episode of the graph, and a job later rebuilds
edges from episodes. The job writes straight into the graph.
**Predict:** does retrieval state the discount again after the rebuild?

## Before you start

- What will change: an in-file fake graph and a ledger in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; no model is called and no fact is extracted by a model
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Backend: fixture. Nothing here is Graphiti, Neo4j or a real embedder.
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.graphiti.regeneration
```

The runner first runs the [Graphiti
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/unlearn-graphiti-python)
unchanged, then the [lab](lab.py), which reuses the example's fake graph classes. Expected:

```text
edge facts re-embedded by the withholding: 1
retrieval states the fact after the withholding: False
rebuild from the surviving episode: written
retrieval states the discount in the original words: True
retrieval states the discount in other words: False | shipping terms: True
verify every edge: leak_marker, status found
plan listed as not reached: history:graphiti:support:history
```

The field that explains the result: the third line. The job did not go through the connector, so nothing checked what
it wrote. The withholding changed one edge; it did not change the episode the job reads.
A common wrong reading: "the fact was withheld and re-embedded, so it is deleted". The episode and the graph history
still hold it, and the plan lists history as not reached. This lesson supports no claim of deletion.

## Change one thing

Make the job write through the connector.

<details><summary>Hint</summary>

The connector wraps `add_triplet`, `add_episode` and `add_episode_bulk`. What does it check before it writes?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.graphiti.regeneration --variant guarded-writer
```

The write is refused and retrieval stays clean. The status is `needs_attention`, not clean: the history channel was
not reached. The [full solution](solution.md) also lets the episode state the discount in other words.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Coordinate multiple scopes](../application-flows.mem0-ts.interrupted-scope/README.md).
