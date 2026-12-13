#!/bin/sh
# Everything CI runs: the tests, the checks and every lesson.
# Usage: WITHSAY_CORE=<pinned core checkout> WITHSAY_BIN=<binary> sh scripts/ci_local.sh
set -eu
cd "$(dirname "$0")/.."
: "${WITHSAY_CORE:?set WITHSAY_CORE to a checkout of the pinned core}"
: "${WITHSAY_BIN:?set WITHSAY_BIN to a withsay binary built from it}"
export PYTHONDONTWRITEBYTECODE=1

python3 -m unittest discover -s tests
for check in check_catalog check_pins check_features check_links check_text; do
  python3 "checks/$check.py"
done
# The catalog stays empty while lessons are being written (see CONTRIBUTING.md).
if [ "$(tr -d '[:space:]' <catalog/lessons.json)" = "[]" ]; then
  echo "build_catalog: skipped (the catalog is not generated yet)"
else
  python3 scripts/build_catalog.py --check
fi
python3 scripts/run_lesson.py --all
