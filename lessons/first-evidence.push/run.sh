#!/bin/sh
# B01: check the same statement before and after a push to a temporary remote.
set -eu
cd "${LAB_DIR:?run this lesson with: python3 scripts/run_lesson.py first-evidence.push}"

git init -q --bare -b main origin.git
git init -q -b main work
cd work
git remote add origin ../origin.git
echo hello >README.md
git add README.md
git commit -q -m first

withsay() { "$WITHSAY_BIN" --no-color --no-banner "$@"; }
# check <expected exit>: the same statement every time.
check() {
  rc=0
  withsay check "pushed to origin/main" || rc=$?
  echo "exit $rc"
  test "$rc" = "$1"
}

withsay init --harness none >/dev/null
check 2 # contradicted: the commit is not on the remote
withsay errata
if [ "${LAB_VARIANT:-}" = remote-unavailable ]; then
  git remote set-url origin ../missing.git
  check 3 # unverifiable: the remote cannot be read
else
  git push -q origin main
  check 0 # verified
fi
withsay errata
withsay verify
