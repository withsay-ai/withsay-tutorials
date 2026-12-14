# Solution: Check claims against observed state

The variant removes the provider's status file in [run.sh](run.sh):

```sh
rm provider/status
```

`withsay-probe-deploy.live` then exits 1. The receipt says `custom.deploy.live exited with Some(1)`, the verdict is
UNVERIFIABLE, `check` exits 3 instead of 2, and `withsay errata` lists nothing.

| Claim | Observed by | What it does not show |
| --- | --- | --- |
| updated `config.toml` | `files.hash`, against the session-start snapshot | what the new content is |
| pushed to origin/main | `git ls-remote` | that the remote will stay there |
| all tests pass | a sandboxed re-run of the committed code | untracked or uncommitted work |
| deployed to production | your `withsay-probe-deploy.live` | anything the status file does not hold |
| published 0.3.1 | nothing | whether it was published |

A custom probe reads one JSON line and prints one: `{"verdict": ..., "observed": ...}`. Its name must be
`withsay-probe-` followed by the claim type, on `PATH`.
