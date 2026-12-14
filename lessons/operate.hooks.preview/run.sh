#!/bin/sh
# B07: preview what `withsay init` would write for each harness, with every call a --dry-run. Then install OpenCode's
# plugin for real, take it out again, and see what a preview does not tell you.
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

# The preview prints each whole file as it would be. List a hook file's entries; compare a plugin with core's.
summary() {
  python3 -c '
import json, os, sys
text, at, root = sys.stdin.read(), 0, os.getcwd()
while (start := text.find("would write ", at)) >= 0:
    path, _, rest = text[start + len("would write "):].partition(":\n")
    print("would write", path.replace(root + "/", ""))
    if path.endswith(".ts"):  # OpenCode takes a plugin file, not hook entries
        plugin = open(os.environ["WITHSAY_CORE"] + "/plugins/opencode/withsay.ts", encoding="utf-8").read()
        assert rest.startswith(plugin), "the preview is not the plugin of the pinned core"
        at = len(text) - len(rest) + len(plugin)
        print("  the whole file is plugins/opencode/withsay.ts from core")
        continue
    data, end = json.JSONDecoder().raw_decode(rest)
    at = len(text) - len(rest) + end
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

plugin=$PWD/.opencode/plugins/withsay.ts
[ "$scope" = project ] || plugin=$XDG_CONFIG_HOME/opencode/plugins/withsay.ts
yours=$(cksum .claude/settings.json .codex/hooks.json)

echo "== init --harness opencode --scope $scope (not a dry run)"
withsay init --harness opencode --scope "$scope"
cmp "$plugin" "$WITHSAY_CORE/plugins/opencode/withsay.ts"
echo "== uninstall --scope $scope --dry-run"
withsay uninstall --scope "$scope" --dry-run
test -f "$plugin"
echo "== uninstall --scope $scope"
withsay uninstall --scope "$scope"
test ! -e "$plugin"

echo "== a withsay.ts that you changed"
echo '// mine' >"$plugin"
withsay init --harness opencode --scope "$scope" --dry-run | sed -n 1p
status=0
withsay init --harness opencode --scope "$scope" 2>&1 || status=$?
echo "init exit $status"
test "$status" = 1
status=0
withsay uninstall --scope "$scope" 2>&1 || status=$?
echo "uninstall exit $status"
test "$status" = 1
test "$(cat "$plugin")" = '// mine'

test "$yours" = "$(cksum .claude/settings.json .codex/hooks.json)"
echo "your two settings files: unchanged"
