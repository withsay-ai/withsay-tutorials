# Review instructions and memory

## The situation

A pricing claim sits in two files a Claude agent reads: `CLAUDE.md` and a note. A session has already read both. You
withdraw the claim, and the same session takes another turn.
**Predict:** which inputs of that turn still hold the claim?

## Before you start

- What will change: two files, a planted session transcript and a ledger, all in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; no model is called and the Claude Code CLI is not started
- Network: package installs during setup only
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12, the Claude Agent SDK locked by the example
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.claude.retained-context
```

The runner first runs the [Claude Agent SDK withholding
example](https://github.com/withsay-ai/withsay-examples/tree/1dd3cd5743e81f93abcb779710300218b03a63fd/unlearn-claude-agent-sdk-python)
unchanged, then the [lab](lab.py). The lab keeps the session's context as a list, loads `CLAUDE.md` once when the
session starts, and calls the adapter's hooks as the CLI would. Expected:

```text
plan withholds on: file:notes.md, instructions:CLAUDE.md
plan lists as not reached: transcript:claude-code/live
live: CLAUDE.md loaded at session start holds the claim: True
live: notes read in the first turn hold the claim: True
live: the hook added a notice to this turn: True
live: notes read again in this turn hold the claim: False
live: an answer from the old context is sent back: True
new: CLAUDE.md holds the claim: False | support hours: True
```

The field that explains the result: the first two `live:` lines. A withholding rewrites files. Text the session had
already read stays in its context. What this turn adds is a notice and a fresh read of the note.
A common wrong reading: the notice does not remove the old text, and a sent-back answer does not either. Start a new
session to stop reading it. Resuming the old one loads its transcript again.

## Change one thing

Edit the two files by hand in place of the withholding.

<details><summary>Hint</summary>

Both hooks look for subjects the daemon holds. What does the daemon know after a hand edit?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.claude.retained-context --variant edit-by-hand
```

The files are clean, the live session still holds the claim, no notice is added and the old answer is released. The
[full solution](solution.md) also takes a third turn.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Inspect a request rewrite](../application-flows.adk.request-rewrite/README.md), where the request the model reads is
rewritten before each call.
