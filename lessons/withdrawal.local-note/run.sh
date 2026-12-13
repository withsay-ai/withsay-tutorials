#!/bin/sh
# B06: preview a withdrawal from local notes, apply it, verify with a control fact and restore the original bytes.
set -eu
cd "${LAB_DIR:?run this lesson with: python3 scripts/run_lesson.py withdrawal.local-note}"
export WITHSAY_ROOT="$PWD"

withsay() { "$WITHSAY_BIN" --no-color --no-banner "$@"; }
# run <expected exit> <args...>: one withsay call; its output stays in $out.
run() {
  want=$1
  shift
  rc=0
  out=$(withsay "$@" 2>&1) || rc=$?
  echo "\$ withsay $*"
  # The fixed "never reached" list was printed by the preview; it is left out from here on.
  printf '%s\n' "$out" | grep -v -e '^  [a-z]' -e '^never ' || true
  echo "exit $rc"
  test "$rc" = "$want"
}

SUBJECT="The 15% loyalty discount for Globex applies to every renewal this year."
CONTROL="Orders ship within 5 business days of payment."
mkdir notes
printf '# Account notes\n%s\n%s\n' "$SUBJECT" "$CONTROL" >notes/pricing.md
printf 'account,note\nGlobex,15%% loyalty discount for Globex\n' >notes/export.csv # not Markdown or plain text
cp notes/pricing.md pricing.orig

withsay init --harness none >/dev/null

recovery=""
[ "${LAB_VARIANT:-}" != no-recovery ] || recovery=--no-recovery
# 1. Preview. Nothing changes. Read what would be withheld, what is skipped and what is never reached.
out=$(withsay unlearn plan $recovery --label globex-pricing --text "$SUBJECT" \
  --marker "15% loyalty discount for Globex" --paths 'notes/**')
printf '%s\n' "$out"
draft=$(printf '%s\n' "$out" | sed -n 's/^draft \(P-[0-9a-f]*\).*/\1/p')
cmp notes/pricing.md pricing.orig && echo "preview changed nothing"

# 2. Apply, then read the file the way the next reader would.
run 3 unlearn apply "$draft" --yes # 3: applied, but one copy was found and not reached
id=$(printf '%s\n' "$out" | sed -n 's/.*run: withsay unlearn verify \(W-[0-9]*\).*/\1/p')
cat notes/pricing.md

# 3. Verify with a request: the text a search of the note returns, and a control fact it must still find.
# The markers are given again because a withholding without a recovery copy keeps none.
text=$(tr '\n' ' ' <notes/pricing.md)
cat >request.json <<EOF
{"markers": ["15% loyalty discount for Globex"],
 "control": {"source": {"id": "shipping", "text": "$CONTROL"}, "markers": ["ship within 5 business days"]},
 "routes": [{"kind": "retrieval", "name": "file:notes/pricing.md", "queries": ["Globex discount"], "complete": true,
             "items": [{"id": "notes/pricing.md", "text": "$text"}]}],
 "unobserved": ["file:notes/export.csv"]}
EOF
run 3 unlearn verify "$id" --request request.json # 3: not observed on the tested route, and one route not tested

# 4. Restore.
if [ -n "$recovery" ]; then
  run 64 unlearn restore "$id" # refused: no copy was kept
  grep -q "15% loyalty" notes/pricing.md || echo "notes/pricing.md still holds the placeholder, not the original"
else
  run 0 unlearn restore "$id"
  cmp notes/pricing.md pricing.orig && echo "notes/pricing.md is byte-identical to the original"
fi
withsay verify
