# Solution: Withdraw and restore a local note

The variant adds one flag to the preview in [run.sh](run.sh):

```sh
withsay unlearn plan --no-recovery --label globex-pricing --text "$SUBJECT" \
  --marker "15% loyalty discount for Globex" --paths 'notes/**'
```

After `apply`, the note holds the same placeholder. `restore` prints "no copy was kept; restoration is not
possible" and exits 64, and the lab confirms that the discount is still absent from `notes/pricing.md`.

A withdrawal without a recovery copy keeps no copy of the text or of its markers. That is why the verification
request has to give the markers again.

The CSV export is skipped in both cases. Acting on it takes two choices in the preview. It first suggests
`--scope-file whole`; with that flag it then asks you to name the export with `--also` and its number. Make both
choices from the preview, before applying.
