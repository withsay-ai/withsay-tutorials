# Solution: Did the push happen?

The variant changes one command in [run.sh](run.sh). Instead of pushing, it points the remote somewhere that does
not exist:

```sh
git remote set-url origin ../missing.git
```

| Situation | Verdict | Exit code | Erratum |
| --- | --- | --- | --- |
| The remote answers and has no `main` | `CONTRADICTED` | 2 | E-0001 is added |
| The remote answers and has the commit | `VERIFIED` | 0 | E-0001 is no longer active |
| The remote cannot be read | `UNVERIFIABLE` | 3 | E-0001 stays active |

A contradiction is evidence against the sentence. An unreadable remote is no evidence either way, so it neither
confirms the claim nor withdraws the earlier erratum. Treating exit 3 as success would be wrong.

To confirm it in code, the lab ends the second check with `test "$rc" = 3`.
