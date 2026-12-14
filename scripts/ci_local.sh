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
python3 scripts/build_catalog.py --check
python3 scripts/run_lesson.py --all
