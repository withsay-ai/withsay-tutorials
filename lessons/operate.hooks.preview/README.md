# Preview a hook install before it happens

## The situation

A project already has a Claude Code permission rule and a team `Stop` hook for Claude Code and Codex. You want to know
what `withsay init` would do to them before you let it write anything.
**Predict:** for `claude-code`, `codex`, `opencode` and `none`, which files would be written, and is your own hook
still in them?

## Before you start

- What will change: a temporary project with two settings files. The previews are dry runs; then OpenCode's plugin is
  installed and removed for real, which also creates a ledger and a key in temporary directories
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py operate.hooks.preview
```

The [lab script](run.sh) previews each harness, then previews an uninstall. These lines appear in this order:

```text
would write .claude/settings.json          six events added; your permissions and ./notify-team.sh stay
would write .codex/hooks.json              SessionStart and Stop added; ./notify-team.sh stays
would write .opencode/plugins/withsay.ts   a new plugin file, the same text as core's plugins/opencode/withsay.ts
no hook file would be written              none: a ledger and a key only
no withsay hooks found; nothing to take out
after five dry runs: no file created, removed or changed
```

It then does for OpenCode what was previewed, and takes it out:

```text
plugin installed in .../.opencode/plugins/withsay.ts
would take out the OpenCode plugin ...     uninstall --dry-run: the file is still there
took out the OpenCode plugin ...           uninstall: the file is gone
```

Last, it puts a `withsay.ts` of your own at that path. The preview still says `would write`; `init` and `uninstall`
both leave your file as it is and exit 1.

The field that explains the result: `would write`. It names the only file that harness would add or change, apart from
the ledger and key named on the last line of each preview.
A common wrong reading: `would write` is not a promise that `init` will write. The preview does not look at a
`withsay.ts` that is already there, and `init` does not overwrite one that differs from the plugin it ships.

The preview also does not say what `init` says when it installs: OpenCode 1.x loads this plugin and OpenCode 2.x does
not run it yet. This lesson does not run OpenCode.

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
are not listed because those files are not touched. The plugin goes to `.config/opencode/plugins/withsay.ts` there
(under `XDG_CONFIG_HOME` when that is set). The [full solution](solution.md) has the check.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

To see a real install and removal of Claude Code hooks, the pinned `cli` example does both inside its own temporary
directory. The [first lesson](../first-evidence.push/README.md) runs it.

## Next

[Check claims against observed state](../operate.probes.observed-state/README.md). This lesson uses the command line
only, so there is no other framework to switch to.
