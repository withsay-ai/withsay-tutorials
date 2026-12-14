# Solution: A-17 or A-170?

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Variant | Change | Verdict | Reason code | Identity |
| --- | --- | --- | --- | --- |
| none | the call names A-170 | `UNVERIFIABLE` | `target_mismatch` | none |
| none | the call names A-17 | `VERIFIED` | none | `exact` |
| `last-digit` | the call names A-18 | `UNVERIFIABLE` | none | none |
| `id-in-result` | A-170, a note names A-17, plain `"write"` | `VERIFIED` | none | `bounded` |
| `id-in-result` | the same call, contract with `id_arg` | `UNVERIFIABLE` | `target_mismatch` | none |

A neighboring record cannot justify a success message for A-17 when the contract names the argument that holds the
order number. Without that, Withsay accepts an id that appears as a whole word anywhere in the arguments or the
result, and marks it `bounded`. So:

- declare `id_arg` for every tool that writes to one record;
- treat `bounded` as weaker than `exact`. `exact` alone is not enough either: a result field whose whole value is
  `A-17` would also be exact.

Do not build on the reason code alone. A-18 is refused too, but with no reason code; the reason text is
`a write call exists but none matches this claim`. Show success only for `VERIFIED`, as the lab does:

```python
ok = v.verdict == "VERIFIED"
```
