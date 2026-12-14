#!/bin/sh
# B07: preview what `withsay init` would write for each harness. Every call is a --dry-run: nothing is installed.
set -eu
cd "${LAB_DIR:?run this lesson with: python3 scripts/run_lesson.py operate.hooks.preview}"

withsay() { "$WITHSAY_BIN" --no-color --no-banner "$@"; }

scope=project
[ "${LAB_VARIANT:-}" != user-scope ] || scope=user

git init -q -b main project
cd project
export WITHSAY_ROOT="$PWD"
# Settings that are yours and have nothing to do with Withsay.ai.
mkdir .claude .codex
cat >.claude/settings.json <<'JSON'
{"permissions": {"deny": ["Read(./secrets/**)"]},
 "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "./notify-team.sh"}]}]}}
JSON
echo '{"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "./notify-team.sh"}]}]}}' >.codex/hooks.json

# Every file under the project and the disposable home, with its checksum.
snapshot() { find . "$HOME" -type f ! -path './.git/*' -exec cksum {} + | sort -k3; }
before=$(snapshot)

# The preview prints each whole file as it would be. List what it adds and what of yours is still in it.
summary() {
  python3 -c '
import json, os, sys
text, at, root = sys.stdin.read(), 0, os.getcwd()
while (start := text.find("would write ", at)) >= 0:
    path, _, rest = text[start + len("would write "):].partition(":\n")
    data, end = json.JSONDecoder().raw_decode(rest)
    at = len(text) - len(rest) + end
    print("would write", path.replace(root + "/", ""))
    for key in data:
        if key != "hooks":
            print("  keeps your setting:", key)
    for event, groups in data["hooks"].items():
        for hook in (h for group in groups for h in group["hooks"]):
            command = " ".join([hook["command"], *hook.get("args", [])])
            print("  " + ("adds" if command.startswith("withsay ") else "keeps your"), event + ":", command)
if not at:
    print("no hook file would be written")
'
}

for harness in claude-code codex opencode none; do
  echo "== init --harness $harness --scope $scope --dry-run"
  preview=$(withsay init --harness "$harness" --scope "$scope" --dry-run)
  printf '%s\n' "$preview" | summary
  printf '%s\n' "$preview" | tail -n 1
done

echo "== uninstall --scope $scope --dry-run"
withsay uninstall --scope "$scope" --dry-run

test "$before" = "$(snapshot)"
test ! -e .withsay
echo "after five dry runs: no file created, removed or changed"
