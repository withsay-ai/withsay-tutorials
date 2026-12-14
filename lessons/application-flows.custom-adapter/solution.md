# Solution: Write an adapter for your own store

The variant takes one branch in each adapter ([lab.py](lab.py) and
[adapter.ts](../../fixtures/application-flows.custom-adapter/adapter.ts)): on `202` it returns `applied` at once.

| | Reads back | Trusts the 202 |
| --- | --- | --- |
| Hold status after `apply` | `partly_applied` | `applied` |
| Items the provider still holds | 2 of 2 | 2 of 2 |
| `verify` with the search route | `found` | `found` |
| `reconcile` at once | writes both again | nothing to settle |
| `reconcile` after the provider finishes | `applied`, no write | nothing to settle |

The rule: return `applied` only after you have read the item and it equals the placeholder. A promise, a queued job or
a `200` from a write call is not that. Return `failed` only when the write certainly did not happen, such as a
rejection. When it may still happen, return `unknown` (or let the call raise), give the adapter a `read`, run
`reconcile` once the provider has settled, and run `verify` with a route built from your provider's real search.

For a custom application the second half of the lesson is the same rule at the boundary: build the claim and the
trace yourself, call `witness`, and pass `None` (`null`) to `decide` when the daemon cannot be reached. The decision
is `hold`, and the only text to show is the fallback.

To confirm it in code, `lab.py` requires the Python rows and the TypeScript rows to be identical, and the expected
output pins every row.
