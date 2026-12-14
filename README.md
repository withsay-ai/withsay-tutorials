# Learn Withsay

Guided lessons, exercises and self-assessment for [Withsay](https://github.com/withsay-ai/withsay), which checks what
an AI agent says it did against what really happened.

Every lesson asks you to predict a result, runs it with no API key and no real model, and then asks you to change one
thing. You need no account, nothing is sent home, and a lesson is complete when you can explain its output.

## Start with your job

| You want to | Start here | Then |
| --- | --- | --- |
| Check what my agent did | [Did the push happen?](lessons/first-evidence.push/README.md), a failed Git claim | [A-17 or A-170?](lessons/first-evidence.wrong-target/README.md), a scripted order |
| Connect my framework | Choose Python or TypeScript in [the table below](#connect-my-framework) | [The adapter review question](tracks/_parts/framework-adapters.md) |
| Withdraw a fact | Choose where the record lives in [the table below](#withdraw-a-fact) | [The withdrawal review question](tracks/_parts/withdrawal-verification.md) |
| Evaluate Withsay | [The public scorecard][scorecard] | [Read a bench smoke scorecard](lessons/operate.bench/README.md) |

"Read a bench smoke scorecard" reproduces the bench's smoke gates only: three claims and one file. It is not a full
bench run. The [bench's own instructions][bench] say how to do one.

[scorecard]: https://github.com/withsay-ai/withsay-bench/blob/9033e8054005a18c72ac5de3a579bd1d747241c0/docs/RESULTS.md
[bench]: https://github.com/withsay-ai/withsay-bench/blob/9033e8054005a18c72ac5de3a579bd1d747241c0/README.md

### Connect my framework

| Framework | Python | TypeScript |
| --- | --- | --- |
| OpenAI Agents | [Stop the wrong cancellation](lessons/actions.protected.wrong-target/README.md) | [Match the Python decision](lessons/actions.protected.wrong-target-typescript/README.md) |
| Claude Agent SDK | [Find the right hook](lessons/adapters.claude-agent-sdk.hooks/README.md) | [Read a corrected result](lessons/adapters.claude-agent-sdk.correction/README.md) |
| LangChain | [Add middleware to a tool loop](lessons/adapters.langchain.middleware/README.md) | [Check middleware parity](lessons/adapters.langchain.parity/README.md) |
| Google ADK | [Use an ADK plugin](lessons/adapters.google-adk.plugin/README.md) | no lesson; the nearest is in Python |

The adapters do not all stop the same things. Of these lessons, only the OpenAI Agents ones have protected delivery.

### Withdraw a fact

| The record lives in | Start here |
| --- | --- |
| a file | [Withdraw and restore a local note](lessons/withdrawal.local-note/README.md) |
| Mem0 | [Correct a stored statement](lessons/memory.mem0.correct-statement/README.md) |
| a LangGraph store | [Protect a namespace](lessons/memory.langgraph-store.namespace/README.md) |
| pgvector | [Keep text and vector in sync](lessons/memory.pgvector.stale-write/README.md) |
| a Graphiti graph | [Correct an edge fact](lessons/memory.graphiti.edge-fact/README.md) |
| several stores and a file | [Coordinate two stores and a file](lessons/withdrawal.partial-apply/README.md) |
| prompts, chunks and caches | [Trace a memo to its chunks](lessons/application-flows.rag.memo-derivatives/README.md) |
| a store of your own | [Write an adapter for your own store](lessons/application-flows.custom-adapter/README.md) |

> **The pinned core has a sandbox defect on Linux.** Its test re-run probe can kill every process of your user with
> procps-ng older than 4.0.5, which Ubuntu 24.04 ships. Run lessons that re-run tests on macOS or in a throwaway
> machine. It is fixed in [core v0.1.0](https://github.com/withsay-ai/withsay/releases/tag/v0.1.0), which the lessons
> do not use yet.

Read the warning at the top of a withdrawal lesson. The pinned core has two known recovery defects, shown in
[Recover after a lost reply](lessons/withdrawal.recovery.lost-reply-and-overlap/README.md).

## Three levels

| Level | You start with | You finish when you can | Completion test |
| --- | --- | --- | --- |
| Beginner | no Withsay experience | say why a claim was contradicted, and why "could not ask" differs | [Beginner](tracks/assess-beginner.md) |
| Intermediate | one SDK, and reading tool output | show the response, a changed target and a protected control | [Intermediate](tracks/assess-intermediate.md) |
| Advanced | an integration, a data store or a release process | show a scoped recovery or an honest refusal, and justify a release decision | [Advanced](tracks/assess-advanced.md) |

The [list of tracks](tracks/README.md) groups the lessons by subject.

## Without installing anything

This is the first lesson read from [its recorded run](lessons/first-evidence.push/transcript.txt). Times and commit ids
are replaced by `<time>` and `<hash>`.

**The situation.** An agent committed a change and says "pushed to origin/main". It never pushed.
**Predict** what a check of that sentence reports, now and after a real push.

Before the push, Withsay asks the remote and prints a receipt:

```text
~~pushed to origin/main~~
claimed by ............ main · cli
git.ls_remote ......... main is absent on every re… CONTRADICTED
ed25519 · leaf 0
exit 2
```

Read the probe line, `git.ls_remote`: it names what was asked and what was observed. The claim is struck through and
an erratum is recorded. After a real push, the same check on the same sentence gives:

```text
git.ls_remote ......... origin has <hash>          VERIFIED
ed25519 · leaf 2
exit 0
```

Now change one thing in your head: the remote cannot be read at the second check. Predict the verdict, then compare:

<details><summary>The recorded result</summary>

```text
git.ls_remote ......... could not read origin       UNVERIFIABLE
ed25519 · leaf 2
exit 3
```

The erratum from the first check stays active. "I could not ask" is not "I asked and it was not there".

</details>

`VERIFIED` does not mean the change is correct or reviewed. It means the remote had that commit when it was asked.

## Before you install

- macOS or Linux with `git` and a POSIX shell. The recorded runs were made on macOS.
- Rust 1.95 or newer, to build the `withsay` binary from the pinned core.
- Python 3.12 and [uv](https://docs.astral.sh/uv/).
- For TypeScript lessons, Node 22.18 or newer, and npm.
- For one optional variant of one memory lesson, PostgreSQL's `initdb` on `PATH`.
- Network access for the clone and for package installs. No API key and no model.

## Your first local proof

1. [Set up once](labs/_runner/README.md): clone the pinned core, build the binary, set `WITHSAY_CORE` and
   `WITHSAY_BIN`.
2. From this repository, run the first lesson:

   ```sh
   python3 scripts/run_lesson.py first-evidence.push
   ```

3. It ends with `PASS first-evidence.push`. Before that, find the `CONTRADICTED` receipt, the `VERIFIED` receipt and
   `ok · 4 entries · 2 checkpoints`.

Each run uses a new temporary directory as its home, with its own keys and ledger, and removes it.

## About this repository

- [How to write a lesson](CONTRIBUTING.md)
- [Pinned versions and setup requirements](versions/HISTORY.md)
- [Apache-2.0 license](LICENSE)
