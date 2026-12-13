# Solution: Check middleware parity

Each variant changes one thing in [lab.ts](lab.ts). Run it with `--variant NAME` added to the
[lesson command](README.md). The names are those of the Python lesson.

| Variant | Change | Same as Python | Result |
| --- | --- | --- | --- |
| none | | yes | sent back once, then `VERIFIED matched` |
| `partial-history` | an earlier, unseen turn | yes | `UNVERIFIABLE incomplete`, the false answer is released |
| `no-retries` | `maxRetries: 0` | yes | the false answer is released |
| `raise` | `maxRetries: 0`, `onExhausted: 'raise'` | yes | `WithsayContradicted` is thrown |
| `tool-throws` | `refund_order` throws | no | three checks, and the released answer says the refund failed |

Catch the error like this:

```ts
try {
  await agent.invoke({ messages }, config);
} catch (error) {
  const raised = error instanceof WithsayContradicted ? error : (error as Error).cause;
  if (!(raised instanceof WithsayContradicted)) throw error;
  // show your own message
}
```

At the pinned core the thrown value is `WithsayContradicted` itself, which is what the lab asserts. A comment in the
adapter's source says to look at `error.cause`, and the client's own test accepts either, so check both.

To compare the two languages yourself, look at this lesson's [expected output](expected.json) beside
[the Python one](../adapters.langchain.middleware/expected.json). Only `tool-throws` differs.
