# Solution: Handle a partial write scan

| Settings | Salt replaced | Daemon stopped | Daemon stopped, Python |
| --- | --- | --- | --- |
| default | written | written | written |
| `onIncomplete: 'stop'` | `WithsayIncomplete` | `WithsayIncomplete` | `WithsayIncomplete` |
| `strict: true` | written | `WithsayUnavailable` | `WithsayUnavailable` |
| both | `WithsayIncomplete` | `WithsayUnavailable` | `WithsayIncomplete` |

The last row differs between the two clients at this version. So do not catch one class only. In code that must hold
every unchecked write, catch `WithsayError`, the base class, and hold:

```ts
catch (e) {
  if (!(e instanceof WithsayError)) throw e;
  // hold the write; e.code is 'incomplete_check', 'unavailable' or 'struck'
}
```

The reason text also starts differently: `scan warning:` in TypeScript, `guard warning:` in Python. Do not match on
it.

The stopped daemon is the variant: add `--variant daemon-stopped` to the [lesson command](README.md). The Python
column comes from the Python lesson's variant of the same name. [lab.ts](lab.ts) asserts the TypeScript column:

```ts
assert.deepEqual(got, ['written', 'held, WithsayIncomplete (incomplete_check)',
  'held, WithsayUnavailable (unavailable)', 'held, WithsayUnavailable (unavailable)']);
```
