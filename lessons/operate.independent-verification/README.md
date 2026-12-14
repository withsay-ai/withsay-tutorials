# Check a ledger somewhere else

## The situation

A producer records one false claim and one true claim, anchors its log on a remote, and hands a reviewer a redacted
sample and a copy of the log. The reviewer has a second program and a clean directory.
**Predict:** if the copy is handed over without its two newest entries, will a signature and inclusion check notice?

## Before you start

- What will change: two repositories, a log, a key and two copies of the log, all in a temporary directory
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `6b53022b1913af8ccffb2dc6ddc1a4aa6a53c5b3`, Python 3.12, Node 22 or newer (the second reader)
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py operate.independent-verification
```

The [lab script](run.sh) does four things. Expected, in this order:

```text
claim text and ref name in the sample: no     the redacted export keeps verdicts, types, days and hashes
result: failed | ... keys: 0                  the second reader, given no key, trusts nothing
result: holds | ... keys: 1                   the same bytes, with a key you got by another route
heads: same                                   the copy ends where the anchored checkpoint ends
exit 0                                        withsay verify --against git-remote
```

The field that explains the result: `trust`. The key you pass is the whole root of trust. A log that arrives with its
own key proves only that someone who holds that key wrote it.
A common wrong reading: `holds` does not mean the log is complete or current, or that a recorded outcome was true. It
means the bytes you were given are signed by that key and agree with their own checkpoints.

What the redacted sample leaves out is printed by the export itself: excerpts, names, paths, URLs, ids, reasons, the
time of day and more. The sample is a summary to read, not something the second reader can check.
The date on a row is when its probe started, or the date of the row before it. The log signs no append time, so a
receipt with no probe and nothing before it is dated 1970-01-01.

## Change one thing

Hand over the log as it stood at the first checkpoint, two entries short.

<details><summary>Hint</summary>

A shorter log is still a valid log. What would you have to hold already to know it is short?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py operate.independent-verification --variant missing-entries
```

The second reader still says `holds`. The head comparison prints `DIFFERENT`: 2 entries in the copy, 4 in the anchored
reference. `withsay verify --against git-remote` exits 4 and names the truncation.
The [full solution](solution.md) explains why.

</details>

The freshness boundary: an anchor shows that entries up to its size existed when it was pushed. Entries written after
the last anchor can be removed without this check seeing it.

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Hand a ledger to a new operator](../operate.handover/README.md). This lesson uses the command line and one Node
program, so there is no other framework to switch to.
