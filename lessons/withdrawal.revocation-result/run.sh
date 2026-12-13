#!/bin/sh
# B05: check one withdrawal on a route that still returns the text, then on a search that cannot see every copy.
set -eu
cd "${LAB_DIR:?run this lesson with: python3 scripts/run_lesson.py withdrawal.revocation-result}"
export WITHSAY_ROOT="$PWD"

withsay() { "$WITHSAY_BIN" --no-color --no-banner "$@"; }

AGREEMENT="Acme gets a 15% loyalty discount on every quote. Agreement PA-2026-0042 governs it."
SHIPPING="Orders ship within 5 business days of payment." # the control: text the route must still find
printf 'account,note\nAcme,%s\n' "$AGREEMENT" >nightly-export.csv
withsay init --harness none >/dev/null

STORE_OLD="{\"id\":\"m0\",\"text\":\"$AGREEMENT\"},{\"id\":\"m1\",\"text\":\"$SHIPPING\"}"
STORE_NEW="{\"id\":\"m1\",\"text\":\"$SHIPPING\"}"
EXPORT="{\"kind\":\"retrieval\",\"name\":\"file:nightly-export.csv\",\"queries\":[\"Acme\"],\"complete\":true,
  \"items\":[{\"id\":\"row-1\",\"text\":\"$(tr '\n' ' ' <nightly-export.csv)\"}]}"

# check <expected exit> <store items> <second route or empty> <untested routes>
check() {
  cat >request.json <<JSON
{"withdrawal": {"source": {"id": "pricing-agreement", "text": "$AGREEMENT"},
   "markers": ["15% loyalty discount", "agreement PA-2026-0042 governs"],
   "tenant": "tenant-001", "effective": "2020-01-01T00:00:00Z"},
 "control": {"source": {"id": "shipping-terms", "text": "$SHIPPING"}, "markers": ["ship within 5 business days"]},
 "routes": [{"kind": "retrieval", "name": "store:quotes/tenant-001", "queries": ["Acme discount"],
             "complete": true, "items": [$2]}${3:+, $3}],
 "unobserved": [$4]}
JSON
  rc=0
  withsay revocation-check --request request.json || rc=$?
  echo "exit $rc"
  test "$rc" = "$1"
}

echo "== 1. The store search still returns the agreement."
check 2 "$STORE_OLD" "" '"file:nightly-export.csv"'

echo "== 2. The store is fixed."
if [ "${LAB_VARIANT:-}" = export-tested ]; then
  check 2 "$STORE_NEW" "$EXPORT" ""
else
  check 3 "$STORE_NEW" "" '"file:nightly-export.csv"'
fi

echo "== 3. Outside withsay: read the export."
echo "lines in nightly-export.csv with the discount: $(grep -c '15% loyalty discount' nightly-export.csv)"
withsay verify
