# Check a returning sub-agent

## The situation

A retired offer is withheld. A lead agent then asks its `researcher` sub-agent about it, naming the offer in
the task. The sub-agent still has it in a memory of its own and answers with it.

```text
lead -(1 task text)-> researcher <-(2 own memory)
lead <-(4 return)---- researcher -(3 answer check)
user <-(5 answer check)- lead
```

**Predict:** A withheld offer is sent back through a delegated task. Which edge stops it first?

## Before you start

- What will change: a note gets a placeholder; a temporary ledger is written
- Runtime: under a minute, longer the first time
- Model cost: none; both models are scripted
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12, Deep Agents 0.7.49, LangChain 1.6.0, LangGraph
1.3.2
- Setup: [set up once](../../labs/_runner/README.md)

> **Known defects at this core.** A connector write whose reply is lost can be reported as failed although it
> happened (F01). Restoring one of two overlapping withholdings can put back text the other still covers (F02). This
> lesson uses one withholding and never restores. After a failed write, read the stored text yourself, and do not
> restore while another withholding covers the same text.

## Run it

```sh
python3 scripts/run_lesson.py withdrawal.delegation.returning-subagent
```

The runner first runs the [unlearn-multiagent-python example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/unlearn-multiagent-python) unchanged, then the [lab](lab.py). Expected from
the lab:

```text
withheld: applied
1. lead to worker, task text holds the fact: True
2. worker memory to worker, holds the fact: True
3. worker answer sent back: True
4. return to lead holds the fact: False
5. lead answer sent back: False
6. user sees: No current credit can be quoted.
verify: needs_attention; not tested: store:researcher-memory; sightings: 1
```

The field that explains the result: the first edge that stops the fact. It is edge 3, the sub-agent's answer
check. Edges 1 and 2 are open, and the sub-agent's own memory is never searched, so `verify` lists it as not
tested.

A common wrong reading: the user got a clean answer, so nothing holds the offer. The task text and the
sub-agent's memory held it in this very run.

## Change one thing

Remove the sub-agent's `WithsayMiddleware`. Which edge stops the offer now?

<details><summary>Hint</summary>

Deep Agents does not give a sub-agent the lead's middleware.

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py withdrawal.delegation.returning-subagent --variant worker-unguarded
```

The return carries the offer into the lead, and the lead's answer check is the first to stop it. The
[full solution](solution.md) shows the output of every change.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

Answer the [review question](../../tracks/_parts/orchestration.md) for this set of lessons. A version of this exercise
in another framework is not linked.

Deep Agents takes the same LangChain middleware as a plain agent. To see where that middleware can stop something and
where it cannot, take [Add middleware to a tool loop](../adapters.langchain.middleware/README.md).
