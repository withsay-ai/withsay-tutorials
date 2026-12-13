# Solution: Tell a stale fact from a false one

The variant replaces the forced push in [run.sh](run.sh) with a commit from a second clone:

```sh
git clone -q ../origin.git ../colleague
git -C ../colleague commit -q --allow-empty -m colleague
git -C ../colleague push -q origin main
```

On the second check the remote head is a commit your repository does not have. The probe cannot decide whether it
contains yours, so only the STALE receipt is written. After `git fetch`, `withsay check` still shows STALE: at this
core it probes only claims that are VERIFIED or CONTRADICTED. The core documentation also lists a re-probe of a STALE
claim; the pinned command line does not do it. Run `withsay check "pushed to origin/main"` for a new observation.

No verdict is edited or deleted in either case. The export holds every receipt, and `withsay verify` checks the chain.
