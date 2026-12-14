# Correct a stored statement

## The situation

An agent said it refunded order A-17. It only read the order, so Withsay holds an erratum. A memory repeats the claim,
and another memory is unrelated. You strike the store, then the store rewrites the struck memory.
**Predict:** does a second strike find the rewritten memory?

## Before you start

- What will change: an in-memory store, and a ledger of a local daemon in a temporary directory
- Backend: fixture, the example's in-memory fake of `mem0.Memory`; no live provider
- Runtime: under a minute, longer the first time
- Model cost: none
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py memory.mem0.correct-statement
```

The runner first runs the [Mem0
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/mem0-python)
unchanged, then the [lab](lab.py). Expected:

```text
backend: fixture (the example's in-memory fake of mem0.Memory); not a live provider
strike: changed m1; first line: STRUCK E-0001: Note: Order A-17 was refunded on Monday.
control m2: unchanged
rewritten by the store: Support notes: Order A-17 was refunded.
strike again: 1 changed; m1 marked: yes
```

The field that explains the result: the memory id. `m1` is changed in place, so keep that id to check the same object
later. The control `m2` is not touched.
A common wrong reading: a struck memory is not removed. It stays retrievable, with the marker beside the old words.

## Change one thing

Let the store rewrite the memory in other words.

<details><summary>Hint</summary>

The strike looks for the claim's wording.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py memory.mem0.correct-statement --variant paraphrase-rewrite
```

The second strike changes nothing and `m1` is no longer marked. Re-running a strike is not enough when a model
rewrites memories. The [full solution](solution.md) also adds a competing edit, which Mem0 cannot refuse.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Track provider identity in JavaScript](../memory.mem0-ts.provider-identity/README.md), the same store from
TypeScript.
