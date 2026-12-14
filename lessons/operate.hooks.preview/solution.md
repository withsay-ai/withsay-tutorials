# Solution: Preview a hook install before it happens

The variant changes the scope flag on each call in [run.sh](run.sh):

```sh
withsay init --harness claude-code --scope user --dry-run
withsay uninstall --scope user --dry-run
```

The files named are under your home directory (here the disposable one), so the hooks would apply to every project.
The project's own settings are untouched and do not appear in the preview. For OpenCode the file is
`$XDG_CONFIG_HOME/opencode/plugins/withsay.ts`, or `~/.config/opencode/plugins/withsay.ts` when that is not set.

The check that the previews installed nothing compares a checksum of every file under the project and the home directory
before and after:

```sh
test "$before" = "$(snapshot)"
test ! -e .withsay
```

`uninstall` takes out only what `init` wrote: the hook entries for Claude Code and Codex, and the OpenCode plugin file
when its text is the one this version ships. After the previews there is none, so it says there is nothing to take out.
After the real OpenCode install it names the plugin, and removes it.
