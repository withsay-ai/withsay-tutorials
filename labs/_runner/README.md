# Running and writing labs

## Set up once

You need a checkout of the pinned core with its submodules and a `withsay` binary built from it. The exact commits
and tool versions are in [the version history](../../versions/HISTORY.md). Lessons also need `git`, a POSIX shell,
Python 3.12 and [uv](https://docs.astral.sh/uv/). TypeScript lessons also need Node 22.18 or newer, and npm.

```sh
git clone --recurse-submodules https://github.com/withsay-ai/withsay.git
git -C withsay checkout --detach 98497f7eb046dcb0feb15f13fe29bc483dea3db0
git -C withsay submodule update --init --recursive
(cd withsay && cargo build --locked -p withsay-cli)
export WITHSAY_CORE="$PWD/withsay"
export WITHSAY_BIN="$WITHSAY_CORE/target/debug/withsay"
```

Then, from this repository:

```sh
python3 scripts/run_lesson.py first-evidence.push
python3 scripts/run_lesson.py first-evidence.push --variant remote-unavailable
```

`python3 scripts/run_lesson.py --all` runs every case of every lesson; add lesson ids to run every case of those only.
A variant that needs a command you do not have, such as PostgreSQL's `initdb`, is printed as `SKIP`, not as a pass.

Every run uses a new temporary directory as its home, with its own keys and ledger, and removes it at the end.
Your settings and agent configuration are not touched. The first run of a lesson may download packages.

## What the runner does

1. Removes API keys from the environment and points the home and configuration directories at the temporary one.
2. Runs the lesson's pinned example unchanged. It must exit 0.
3. Runs the lab, `run.sh`, `lab.py` or `lab.ts`, in an empty directory, `LAB_DIR`. With `--variant NAME`, step 2 is
   left out and the lab gets `LAB_VARIANT=NAME`.
4. Compares the lab's exit code and standard output with `expected.json`, after replacing only temporary paths, ids,
   hashes and times.

## For lesson authors

- A Python lab runs in the locked environment of its example, so it can import what the example imports.
- A TypeScript lab is copied next to a copy of its example, so it can import what the example imports.
- Without an example, a lab can import the Withsay client only.
- `lab.py` and `lab.ts` state what they prove with assertions; a shell lab checks exit codes with `test`.
- `expected.json` is `{"exit", "lines", "variants": {name: {"exit", "lines"}}}`. The variant names match those in
  `lesson.json`, whose `expected` objects summarize the result for the catalog.
- `python3 scripts/run_lesson.py <id> --record` runs every case, then writes `transcript.txt` and `last_run`.
