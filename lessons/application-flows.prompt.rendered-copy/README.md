# Remove a clause from a template

## The situation

A pricing clause was retired, but a quoting app still has it in its prompt template. One prompt was rendered before
the change: a job holds it in memory and also saved it to a file. You withdraw the clause from the template.
**Predict:** does the prompt that was rendered earlier still hold the clause?

## Before you start

- What will change: two files and a ledger in a temporary directory
- Runtime: under a minute, longer the first time
- Model cost: none; no model is called
- Network: package installs during setup only
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py application-flows.prompt.rendered-copy
```

The runner first runs the [prompt app
example](https://github.com/withsay-ai/withsay-examples/tree/06e92508c8ea13b33e70652aaf2029796498d8ac/unlearn-prompt-python)
unchanged, then the [lab](lab.py). Expected:

```text
next render holds the clause: False | support hours: True
prompt held in memory holds the clause: True
saved prompt file holds the clause: True
guard flags the prompt held in memory: True
verify next-render: not_observed, control control_found
verify saved-prompt: leak_marker, control control_found
status: found
```

The field that explains the result: the plan's `paths`. They name `prompts/*.md` only, so only the template is
rewritten. The next render reads the template and gets the placeholder. The job's string and its file are copies made
earlier. A withholding does not call them back.
A common wrong reading: "the template is clean, so the clause is gone". The unrelated support hours still render, the
next prompt is clean, and an older prompt that can still be sent holds the clause. The guard flags that prompt only
if the host asks it before sending.

## Change one thing

Skip the withholding: let the operator edit the template by hand.

<details><summary>Hint</summary>

The guard can only look for a subject it was told about. Who tells it, if you just edit a file?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py application-flows.prompt.rendered-copy --variant edit-only
```

The next render is clean and both older copies still hold the clause, but now the guard flags nothing. The
[full solution](solution.md) also gives the saved file to the plan.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Trace a memo to its chunks](../application-flows.rag.memo-derivatives/README.md).
