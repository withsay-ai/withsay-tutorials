# Withholding in application flows

A learner who finishes these lessons can trace the inputs that bring a retired price back into an application: a
rendered prompt, a derived chunk, a tool argument, a session's context, a graph rebuild or a memory scope. Each
lesson keeps one unrelated current fact as a control. Without the toolchain, start from a lesson's `transcript.txt`.

| Lesson | Level | What it adds |
| --- | --- | --- |
| [Remove a clause from a template](../../lessons/application-flows.prompt.rendered-copy/README.md) | intermediate | old copies |
| [Trace a memo to its chunks](../../lessons/application-flows.rag.memo-derivatives/README.md) | advanced | derivatives |
| [Hold a repeated pricing claim](../../lessons/application-flows.openai-agents.repeated-claim/README.md) | intermediate | writes |
| [Review instructions and memory](../../lessons/application-flows.claude.retained-context/README.md) | intermediate | sessions |
| [Inspect a request rewrite](../../lessons/application-flows.adk.request-rewrite/README.md) | intermediate | a known defect |
| [Check graph regeneration](../../lessons/application-flows.graphiti.regeneration/README.md) | advanced | rebuilds |
| [Coordinate multiple scopes](../../lessons/application-flows.mem0-ts.interrupted-scope/README.md) | advanced | a known defect |

Two lessons reproduce defects. An adapter's `write_tools` check ignores withdrawal holds (request rewrite), and
restore can answer `restored` while a store still holds a placeholder (multiple scopes). Read their warnings before
using a write tool or more than one store.

## Review question

Connect one agent and two storage surfaces, then withdraw one retired claim. Report:

1. the routes on which the claim survives, and the routes you did not test;
2. the recovery method, and the references needed to use it;
3. the owner who follows up;
4. exactly what users saw.

A complete answer names all four. For example, after "Coordinate multiple scopes": the claim survives in Mem0
history rows, which were not reached; recovery is the withholding id, the operation id and your own copy of each
value; a named person reads the failed scope; and no user saw an answer, because the lab has none.
