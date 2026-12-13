# Solution: Port a source check

The three shared sentences get the same verdict, rule and reason from [lab.ts](lab.ts) as from the Python lab. The
field names differ only in spelling where they have two words (`claim_id` in Python, `claimId` in TypeScript).

| Spelling of the wrong figure | Verdict | Note |
| --- | --- | --- |
| `$490,000` | `CONTRADICTED` | |
| `$490K` | `CONTRADICTED` | `other-spellings` |
| `490,000 dollars` | `CONTRADICTED` | `other-spellings` |
| `USD 490,000` | `CONTRADICTED` | `other-spellings` |
| `€490,000` | `UNVERIFIABLE` | another currency than the table's |
| `490,000` | `UNVERIFIABLE` | no currency |
| `four hundred and ninety thousand dollars` | `UNVERIFIABLE` | only `four hundred` is parsed |

Run a variant with `--variant other-spellings` added to the [lesson command](README.md).

The lab asserts it:

```ts
assert.ok(spelled.every((v) => v.verdict === want));
```
