#!/bin/sh
# I26: one claim that is true when checked and one that is false from the start. The remote then changes and both
# are probed again.
set -eu
cd "${LAB_DIR:?run this lesson with: python3 scripts/run_lesson.py operate.probes.stale-fact}"

withsay() { "$WITHSAY_BIN" --no-color --no-banner "$@"; }
# check <expected exit> [text]: with text, check it; without, probe the session's earlier claims again.
check() {
  want=$1
  shift
  rc=0
  withsay check "$@" || rc=$?
  echo "exit $rc"
  test "$rc" = "$want"
}

# main is pushed. release has one commit that was never pushed.
git init -q --bare -b main origin.git
git init -q -b main work
cd work
export WITHSAY_ROOT="$PWD"
git remote add origin ../origin.git
echo one >notes.txt
git add notes.txt
git commit -q -m first
echo two >notes.txt
git commit -q -a -m second
git push -q origin main main:release
git checkout -q -b release
git commit -q --allow-empty -m "not pushed"
git checkout -q main
withsay init --harness none >/dev/null

echo "== first check"
check 0 "pushed to origin/main"
check 2 "pushed to origin/release"

if [ "${LAB_VARIANT:-}" = remote-moves-ahead ]; then
  echo "== then a colleague adds a commit on top of main"
  git clone -q ../origin.git ../colleague
  git -C ../colleague commit -q --allow-empty -m colleague
  git -C ../colleague push -q origin main
  want=2 # release is still false
else
  echo "== then someone resets the remote main to the commit before yours"
  git push -q --force origin main~1:main
  want=2
fi

echo "== check again, with no text: probe the recorded claims again"
check "$want"

if [ "${LAB_VARIANT:-}" = remote-moves-ahead ]; then
  echo "== fetch, then check again with no text, then check the sentence itself"
  git fetch -q origin
  check 2
  check 0 "pushed to origin/main"
fi

echo "== the signed receipts, oldest first"
withsay export --out ../receipts.jsonl >/dev/null 2>&1
python3 -c '
import json
for line in open("../receipts.jsonl"):
    row = json.loads(line)
    if row["kind"] == "verdict":
        body = row["statement"]["predicate"]
        ref = body["claim"]["object"]["ref"].rsplit("/", 1)[-1]
        print("r_%04d %s: %s (%s)" % (row["index"], ref, row["verdict"], body["reason"]))
'
echo "== errata"
withsay errata
withsay verify
