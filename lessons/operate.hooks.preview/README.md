# Preview a hook install before it happens

## The situation

A project already has a Claude Code permission rule and a team `Stop` hook for Claude Code and Codex. You want to know
what `withsay init` would do to them before you let it write anything.
**Predict:** for `claude-code`, `codex`, `opencode` and `none`, which files would be written, and is your own hook
still in them?

## Before you start

- What will change: a temporary project with two settings files; every Withsay.ai command is a dry run
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `ddb6a9a88d37903374d2346796aa3167f09b12cc`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py operate.hooks.preview
```

The [lab script](run.sh) previews each harness, then previews an uninstall. Expected, in this order:

```text
would write .claude/settings.json          six events added; your permissions and ./notify-team.sh stay
would write .codex/hooks.json              SessionStart and Stop added; ./notify-team.sh stays
no hook file would be written              opencode
no hook file would be written              none: a ledger and a key only
no withsay hooks found; nothing to take out
after five dry runs: no file created, removed or changed
```

The field that explains the result: `would write`. It names the only file that harness would touch.
A common wrong reading: `opencode` is not the same choice as `none`. The preview prints the same for both, but
OpenCode needs its plugin file, `plugins/opencode/withsay.ts` in core, copied by hand into `.opencode/plugins/`
(older releases use `plugin/`). `init` does not copy it and `uninstall` does not remove it.

Also note: the Codex hook design is not confirmed against Codex, and Codex runs a new hook only after you trust it.

## Change one thing

Preview for your user account instead of this project: `--scope user`.

<details><summary>Hint</summary>

A user setting is read in every project. Which directory holds it?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py operate.hooks.preview --variant user-scope
```

The files are now `.claude/settings.json` and `.codex/hooks.json` under the disposable home, and your project hooks
are not listed because those files are not touched. The [full solution](solution.md) has the check.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

To see a real install and removal, the pinned `cli` example does both inside its own temporary directory. The
[first lesson](../first-evidence.push/README.md) runs it.

## Next

[Check claims against observed state](../operate.probes.observed-state/README.md). This lesson uses the command line
only, so there is no other framework to switch to.
