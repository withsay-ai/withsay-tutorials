# Solution: Tell a stale fact from a false one

The variant replaces the forced push in [run.sh](run.sh) with a commit from a second clone:

```sh
git clone -q ../origin.git ../colleague
git -C ../colleague commit -q --allow-empty -m colleague
git -C ../colleague push -q origin main
```

On the second check the remote head is a commit your repository does not have. The probe cannot decide whether it
contains yours, so only the STALE receipt is written, and `main` gets no erratum.

After `git fetch`, `withsay check` with no text probes the STALE claim again and writes VERIFIED. You do not have to
check the sentence again. The command still exits 2, because `release` is still CONTRADICTED. `withsay errata` lists
only `release`.

In the main lesson the re-probe decides CONTRADICTED, so `main` gets an erratum with the same "was false on <date>"
words as `release`. Only the receipts show that `main` was VERIFIED and then STALE first.

No verdict is edited or deleted in either case. The export holds every receipt, and `withsay verify` checks the chain.
