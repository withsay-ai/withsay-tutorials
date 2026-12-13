#!/bin/sh
# A15: two managed scopes, a key rotation, custody, unfinished work and the handover to another operator.
set -eu
cd "${LAB_DIR:?run this lesson with: python3 scripts/run_lesson.py operate.handover}"

export WITHSAY_SCOPE_ROOT="$LAB_DIR/scopes"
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
# in_scope <name> <command...>: run ordinary withsay commands against one scope, in a subshell.
in_scope() (
  name=$1
  shift
  eval "$(withsay managed env --scope "$name")"
  cd "$WITHSAY_ROOT"
  "$@"
)
# hold: withhold a test subject in two files, after a reviewer changed one of them since the plan.
hold() {
  text="Policy WSB-781 applies a twelve percent credit to each renewal."
  mkdir notes
  echo "$text" >notes/a.md
  echo "$text" >notes/b.md
  withsay unlearn plan --label policy --text "$text" --marker "Policy WSB-781" --paths "notes/**" >plan.txt
  echo "Reviewed: $text" >notes/b.md
  expect 3 withsay unlearn apply "$(grep -o 'P-[0-9a-f]*' plan.txt | head -n 1)" --yes >apply.txt
  grep -E "^(status|withheld|skipped|action|exit)" apply.txt
}

echo "== the first operator: two scopes"
for scope in acme beta; do
  withsay -q managed create --scope "$scope"
  withsay -q managed record --scope "$scope" --text "Order A-17 was cancelled."
done
withsay managed list
echo "== unfinished work in acme"
in_scope acme hold

echo "== rotate acme's key, then keep working"
expect 0 withsay managed rotate --scope acme
withsay -q managed record --scope acme --text "Order A-18 was cancelled."

echo "== custody"
for scope in acme beta; do
  echo "-- $scope"
  (cd "scopes/$scope/keys" && find . -type f | sed 's|^\./||' | LC_ALL=C sort)
done
expect 0 withsay managed check-signer --scope acme

echo "== the next operator finds the unfinished work"
expect 3 withsay managed incomplete --scope acme
expect 0 withsay managed incomplete --scope beta
if [ "${LAB_VARIANT:-}" = wrong-operation-id ]; then
  id=W-0010 # a typing error: there is no such withholding
else
  id=W-0001
fi
expect 0 withsay managed operator --scope acme --op "$id" --name sam
if [ "$id" = W-0001 ]; then
  expect 0 withsay managed incomplete --scope acme
else
  expect 3 withsay managed incomplete --scope acme
fi

echo "== the next operator reproduces the verification"
expect 0 withsay managed verify --scope acme
echo "-- with the first key (rotations are followed)"
expect 0 in_scope acme withsay -q verify --key keys/origin.pub
echo "-- with only the newest key"
expect 4 in_scope acme withsay -q verify --key keys/key.pub

echo "== rehearsals in throwaway scopes, on synthetic receipts"
expect 0 withsay managed rehearse-rotation >rotation.txt
grep -E "^(recovered|not recovered|not established|result|exit)" rotation.txt
expect 0 withsay managed drill --kind truncated-tail >drill.txt
grep -E "^(recovered|not recovered|not established|result|exit)" drill.txt
