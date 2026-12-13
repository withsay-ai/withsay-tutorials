## Review question: orchestration and retrieval

Trace one user-visible answer back to specific observations. Mark where the system sees a report only, and identify
what is needed for enforceable delivery.

<details><summary>What a good answer holds</summary>

- The answer's claims, and for each one the tool call, document or export it was checked against.
- The boundaries that give a report only: a sub-agent's work seen as one `task` call, an MCP session that sees what
  the agent chooses to report, and spans exported after their calls.
- For enforceable delivery: a check where the call runs, before it runs; a host that sends its own text from a
  confirmed result; and a named owner for every copy and route that no check reaches.

</details>
