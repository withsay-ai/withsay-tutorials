#!/bin/sh
# A14: export a redacted sample, check the log with a second reader, compare its head with an independent copy.
set -eu
cd "${LAB_DIR:?run this lesson with: python3 scripts/run_lesson.py operate.independent-verification}"

withsay() { "$WITHSAY_BIN" --no-color --no-banner "$@"; }
# expect <exit code> <command...>: run it, show its exit code, and fail if it is another one.
expect() {
  want=$1
  shift
  rc=0
  "$@" || rc=$?
  echo "exit $rc"
  test "$rc" = "$want"
}

git init -q --bare -b main origin.git
git init -q -b main work
cd work
git remote add origin ../origin.git
echo hello >README.md
git add README.md
git commit -q -m first

echo "== producer: one false and one true claim, then an anchor"
withsay init --harness none >/dev/null
printf '\n[ledger]\nanchor = "git-remote"\n' >>.withsay/config.toml
expect 2 withsay -q check "pushed to origin/main"
git push -q origin main
expect 0 withsay -q check "pushed to origin/main"
expect 0 withsay -q anchor

echo "== redacted export"
expect 0 withsay export --redact --out ../sample.jsonl 2>&1
python3 - ../sample.jsonl <<'PY'
import json, sys

text = open(sys.argv[1]).read()
rows = [json.loads(line) for line in text.splitlines()]
print("kept fields:", " ".join(sorted({key for row in rows for key in row})))
for row in rows:
    print("row:", row["kind"], row["type"], row["verdict"] or row["action"], row["date"])
assert "origin/main" not in text and "pushed" not in text
print("claim text and ref name in the sample: no")
PY

echo "== the second reader, in a clean directory"
cd ..
mkdir second trust
if [ "${LAB_VARIANT:-}" = missing-entries ]; then
  # The sender hands over the log as it was after the first checkpoint: the two newest entries are left out.
  cp -R work cut
  python3 - cut/.withsay/log <<'PY'
import pathlib, sys

log = pathlib.Path(sys.argv[1])
entries = (log / "entries.jsonl").read_bytes().splitlines(keepends=True)
notes = (log / "checkpoints.txt").read_bytes()
first = notes[: notes.index(b"\n\n", notes.index(b"\n\n") + 2) + 2]
(log / "checkpoints.txt").write_bytes(first)
(log / "entries.jsonl").write_bytes(b"".join(entries[: int(first.split(b"\n")[1])]))
PY
  sent=cut
else
  sent=work
fi
cp -R "$sent/.withsay/log" second/log
cp "$WITHSAY_KEY_DIR/key.pub" trust/key.pub # in real use this arrives by another route than the log

# second_reader <args...>: the dependency-free Node verifier; print the fields that answer "what was checked".
second_reader() {
  rc=0
  node "$WITHSAY_CORE/spec/verifier/verify.mjs" second "$@" >report.json || rc=$?
  python3 - report.json <<'PY'
import json, sys

report = json.load(open(sys.argv[1]))
print("result:", report["result"], "| trust:", report["trust"]["source"], "| keys:", len(report["trust"]["key_ids"]))
for step in report["steps"]:
    print(f"  step {step['n']} {step['name']}: {step['status']}")
PY
  echo "exit $rc"
}
echo "-- with no key from you"
second_reader
echo "-- with the key you got separately"
second_reader --key "$(cat trust/key.pub)"

echo "== compare heads"
git -C origin.git show refs/withsay/checkpoints:checkpoints >anchored.txt
python3 - second/log/checkpoints.txt anchored.txt <<'PY'
import sys


def head(path):
    """(origin, size, root) of the newest checkpoint; each record is origin, size, root, ..."""
    lines = open(path, encoding="utf-8").read().split("\n")
    at = max(i for i, line in enumerate(lines) if line.startswith("withsay.local/"))
    return tuple(lines[at : at + 3])


copy, anchored = head(sys.argv[1]), head(sys.argv[2])
print(f"copy: {copy[1]} entries | anchored reference: {anchored[1]} entries")
print("heads:", "same" if copy == anchored else "DIFFERENT")
PY

echo "== withsay's own check against the anchor"
cd "$sent"
if [ "$sent" = cut ]; then
  expect 4 withsay verify --against git-remote
else
  expect 0 withsay verify --against git-remote
fi
