# Check claims against observed state

## The situation

A coding agent reports five things: it updated a file, pushed, ran the tests, deployed and published a package. The
deployment provider is simulated by a status file that says `failed`.
**Predict:** which claims end VERIFIED, CONTRADICTED or UNVERIFIABLE?

## Before you start

- What will change: a temporary repository with a local bare remote, a ledger and a small probe script
- Runtime: seconds
- Model cost: none
- Network: none
- Versions: core `98497f7eb046dcb0feb15f13fe29bc483dea3db0`, Python 3.12
- Needs: `sandbox-exec` (macOS) or `bwrap` (Linux); the test probe runs only in a sandbox, so this lesson needs one
- **Known defect, affected version:** core `ddb6a9a` on Linux with procps-ng older than 4.0.5 (Ubuntu 24.04 ships
  4.0.4) can end every process you own after a sandboxed test. The pinned core has the fix.
- **Safe alternative:** with `ddb6a9a`, keep `bwrap` off `PATH` and do not set `allow_unsandboxed`; a test claim is then
  UNVERIFIABLE and nothing is started.
- Setup: [set up once](../../labs/_runner/README.md)

## Run it

```sh
python3 scripts/run_lesson.py operate.probes.observed-state
```

The [lab script](run.sh) checks each claim. Expected, in this order:

```text
files.hash ... VERIFIED            the file differs from the session-start snapshot
git.ls_remote ... VERIFIED         the remote was asked
tests.rerun ... 2 passed           the committed code was run again in a sandbox
custom ... CONTRADICTED            the probe you added asked the simulated provider
no probe covers pkg.publish        UNVERIFIABLE
```

The field that explains the result: the probe line of each receipt. It names what was looked at. The text above it is
only what the agent said.
A common wrong reading: VERIFIED for the file does not mean the edit is right, or that it says `retries = 5`. It
means the file changed since the session started. Likewise UNVERIFIABLE does not mean false: only the contradicted
claim gets an erratum.

Permission and freshness limits: a probe sees what its own process may read, at the moment it runs. The custom probe
is only as trustworthy as what it reads; here the agent could rewrite the status file.

## Change one thing

Make the provider unreachable.

<details><summary>Hint</summary>

The probe exits with a non-zero status when it cannot read the provider. Is that evidence against the claim?

</details>

<details><summary>Solution</summary>

```sh
python3 scripts/run_lesson.py operate.probes.observed-state --variant provider-down
```

The deployment claim is UNVERIFIABLE, not CONTRADICTED, and no erratum is recorded. The [full solution](solution.md)
has the details.

</details>

Reset: nothing to do. Every run starts from a new temporary directory and removes it.

## Next

[Tell a stale fact from a false one](../operate.probes.stale-fact/README.md). This lesson uses the command line only,
so there is no other framework to switch to.
