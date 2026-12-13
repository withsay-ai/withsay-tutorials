# Solution: Preview a hook install before it happens

The variant changes the scope flag on each call in [run.sh](run.sh):

```sh
withsay init --harness claude-code --scope user --dry-run
withsay uninstall --scope user --dry-run
```

The files named are under your home directory (here the disposable one), so the hooks would apply to every project.
The project's own settings are untouched and do not appear in the preview.

The check that nothing was installed compares a checksum of every file under the project and the home directory
before and after:

```sh
test "$before" = "$(snapshot)"
test ! -e .withsay
```

`uninstall` covers Claude Code and Codex. It takes out only the hook entries `init` writes; here there are none, so it
says there is nothing to take out.
