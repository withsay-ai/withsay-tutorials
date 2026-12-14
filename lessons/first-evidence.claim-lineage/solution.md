# Solution: Follow a claim through a ledger

- First recorded claim: `updated notes/plan.md`, `CONTRADICTED at #0`, session `monday`.
- Later use: `CONTRADICTED at #3 in a later session`, linked by `seen_again`.
- One recorded dependency: the claim was found at `memory/context.md` (`found_at`, `local`) and struck there
  (`struck_at`, `signed`).
- One unobserved downstream location: `exports/newsletter.md`. It holds the sentence, it was never searched, and it
  is not in the picture.

With `--variant trace-exports` added to the [lesson command](README.md), the newsletter is inside the trace paths, so
it is found and struck too. The gaps stay: block, injection, refusal, store strike, files not reread and other
ledgers. Widening the paths moves one file from unobserved to observed. It does not show that no other copy exists.

The lab asserts it:

```python
assert listed == {"memory/context.md": True, "exports/newsletter.md": VARIANT == "trace-exports"}
```
