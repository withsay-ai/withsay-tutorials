# Advanced completion test

For someone who owns an integration, a data store or a release process.

## The path

1. Build a failure matrix, one row per failure and what is in the store after it:
   [Coordinate two stores and a file](../lessons/withdrawal.partial-apply/README.md)
2. Race two writers: [Keep text and vector in sync](../lessons/memory.pgvector.stale-write/README.md)
3. Restore after an interruption:
   [Recover after a lost reply](../lessons/withdrawal.recovery.lost-reply-and-overlap/README.md)
4. Verify independent evidence: [Check a ledger somewhere else](../lessons/operate.independent-verification/README.md)
5. Evaluate a candidate: [Read a bench smoke scorecard](../lessons/operate.bench/README.md)

## The test

1. Demonstrate a scoped recovery, or an honest refusal.
2. Show the results of the controls.
3. Justify promoting the candidate, or rolling it back.

```sh
python3 scripts/run_lesson.py withdrawal.partial-apply
python3 scripts/run_lesson.py withdrawal.partial-apply --variant lost-reply
python3 scripts/run_lesson.py withdrawal.recovery.lost-reply-and-overlap
```

The lessons run the bench's smoke gates only: three claims and one file. That cannot justify a promotion. For a
promotion decision, run the full profile as the [bench's instructions][bench] describe, and say which gates passed and
with what denominators.

[bench]: https://github.com/withsay-ai/withsay-bench/blob/9033e8054005a18c72ac5de3a579bd1d747241c0/README.md

<details><summary>A complete answer names</summary>

- **Scope:** which destinations were recovered, which stayed open, who follows up, and what was never tested.
- **Controls:** the unrelated fact that stayed in place on each route you checked.
- **Read, do not trust the status:** at this core a lost reply leaves `failed` on record while the store holds the
  placeholder, and restoring one of two overlapping withholdings can put back text the other covers.
- **Decision:** what evidence you hold, what you lack, and why that is enough to promote or a reason not to.

</details>
