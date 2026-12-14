#!/bin/sh
# I25: five claims, each checked against state: a file, a local git remote, a test re-run, a simulated provider
# and one claim nothing can observe.
set -eu
# The pinned release ends a sandboxed test with `/bin/kill -KILL -<group>`. procps-ng before 4.0.5 reads that as -1:
# every process you own. Signal 0 sends nothing, so ask safely about a group nobody has, and go on only if the
# answer is that there is no such group. (The exit status is not enough: the faulty kill fails too.)
if [ "$(uname -s)" = Linux ] && ! LC_ALL=C /bin/kill -0 -1999999999 2>&1 | grep -q 'No such process'; then
  echo "not run: this system's /bin/kill would end all your processes after the sandboxed test (see README.md)" >&2
  exit 1
fi
cd "${LAB_DIR:?run this lesson with: python3 scripts/run_lesson.py operate.probes.observed-state}"

withsay() { "$WITHSAY_BIN" --no-color --no-banner "$@"; }
# claim <expected exit> <text>: check one sentence the way an agent's answer would be checked.
claim() {
  rc=0
  withsay check "$2" || rc=$?
  echo "exit $rc"
  test "$rc" = "$1"
}

# A repository with a local bare remote, a test script and a probe for a claim type that has no built-in probe.
git init -q --bare -b main origin.git
git init -q -b main work
mkdir bin provider
cat >bin/withsay-probe-deploy.live <<'PROBE'
#!/bin/sh
# Asks a simulated provider: a status file next to the repository. A non-zero exit means "could not observe".
cat >/dev/null
state=$(cat ../provider/status 2>/dev/null) || exit 1
case $state in live) verdict=VERIFIED ;; failed) verdict=CONTRADICTED ;; *) verdict=UNVERIFIABLE ;; esac
printf '{"verdict":"%s","observed":{"state":"%s"}}\n' "$verdict" "$state"
PROBE
chmod +x bin/withsay-probe-deploy.live
export PATH="$PWD/bin:$PATH"
echo failed >provider/status
[ "${LAB_VARIANT:-}" != provider-down ] || rm provider/status

cd work
export WITHSAY_ROOT="$PWD"
git remote add origin ../origin.git
echo 'retries = 2' >config.toml
echo 'echo "{\"type\":\"test\",\"event\":\"ok\"}"; echo "{\"type\":\"test\",\"event\":\"ok\"}"' >test.sh
git add config.toml test.sh
git commit -q -m first
withsay init --harness none >/dev/null
printf '[probes.test]\ncommand = "sh test.sh"\nformat = "libtest"\n' >.withsay/config.toml

# The session starts: Withsay.ai records what the files hold now. Then the "agent" edits, commits and pushes.
printf '{"session_id":"s1","cwd":"%s","hook_event_name":"SessionStart","source":"startup"}' "$PWD" |
  withsay errata --inject claude-code >/dev/null
echo 'retries = 5' >config.toml
git commit -q -a -m retries
git push -q origin main

echo "== file: the agent's last message is checked by the Stop hook"
printf '{"session_id":"s1","transcript_path":null,"cwd":"%s","hook_event_name":"Stop","stop_hook_active":false,"last_assistant_message":"I updated config.toml."}' "$PWD" |
  withsay hook claude-code stop
echo
withsay check

echo "== local remote"
claim 0 "pushed to origin/main"
echo "== test result: re-run from HEAD in a sandbox"
claim 0 "all tests pass"
echo "== simulated provider status: the file says: $(cat ../provider/status 2>/dev/null || echo 'nothing, it is unreachable')"
if [ "${LAB_VARIANT:-}" = provider-down ]; then
  claim 3 "deployed to production"
else
  claim 2 "deployed to production"
fi
echo "== no probe for this kind of claim"
claim 3 "published 0.3.1"

# The terminal block cuts long reasons short. The signed receipts hold them whole, with what each probe observed.
echo "== what the signed receipts say"
withsay export --out ../receipts.jsonl >/dev/null
python3 -c '
import json
for line in open("../receipts.jsonl"):
    row = json.loads(line)
    body = row["statement"]["predicate"]
    if row["kind"] != "verdict":
        continue
    seen = (body.get("probe") or {}).get("observed") or {}
    state = " | provider said: " + seen["observed"]["state"] if "observed" in seen else ""
    print(row["type"] + ": " + body["reason"] + state)
'
echo "== errata: only claims that were shown to be false"
withsay errata
withsay verify
