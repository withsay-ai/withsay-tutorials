# Trace a memo to its chunks

## The situation

A pricing memo was retired. A pipeline had already built two chunks, a summary and a cached answer from it. One chunk
states the discount in other words. You withdraw the memo: you give the plan the memo and the chunks, a marker, and
the summary as derived from the memo.
**Predict:** which of the five artifacts still state the discount afterwards?

## Before you start

- What will change: a few text files and a ledger in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; no model is called
- Network: package installs during setup only
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.rag.memo-derivatives
```

The runner first runs the [RAG
example](https://github.com/withsay-ai/withsay-examples/tree/63568c22f4419c7c0e951211c7077b026c9ad319/unlearn-rag-python)
unchanged, which uses the pgvector connector. The [lab](lab.py) then uses plain files and keeps its own record of
what was built from the memo. Expected:

```text
memo.md: found by marker:0 | still states the discount: False
chunks/c1.txt: found by marker:0 | still states the discount: False
chunks/c2.txt: found by nothing | still states the discount: True
summary.md: found by declared | still states the discount: False
cache/answers.txt: found by nothing | still states the discount: True
current question, support hours retrieved: True
verify retrieval, cache named as not tested: not_observed, status incomplete
verify retrieval and cache: not_observed, leak_marker, status found
```

The field that explains the result: `found by`. A marker or a declaration puts an artifact in the plan. The
paraphrased chunk has neither, and the cache was never given.
A common wrong reading: `not_observed` on the retrieval route does not mean retrieval no longer states the discount.
That route returns the paraphrased chunk. It holds no marker, so the check cannot see it.

## Change one thing

Declare the paraphrased chunk as derived from the memo.

<details><summary>Hint</summary>

The plan found the summary although it holds no marker. What did the lab tell it?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.rag.memo-derivatives --variant declare-the-paraphrase
```

`chunks/c2.txt` is now found by `declared`, and the lab asserts that it no longer states the discount. The cache
still does. The [full solution](solution.md) also gives the cache to the plan.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Hold a repeated pricing claim](../application-flows.openai-agents.repeated-claim/README.md).
