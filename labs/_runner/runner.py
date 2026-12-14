"""Run lessons in a throwaway directory. Use it through scripts/run_lesson.py.

For each case the runner builds an isolated environment, runs the lesson's pinned example unchanged (its exit code
is the check), then runs the lab (run.sh, lab.py or lab.ts) with LAB_DIR, an empty directory, as its working
directory. The lab's exit code and normalized stdout must equal expected.json. A variant arrives as LAB_VARIANT.
"""
import argparse
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "checks"))
from check_catalog import read_json, read_lessons  # noqa: E402
from check_pins import head  # noqa: E402

LABS = {"shell": "run.sh", "python": "lab.py", "typescript": "lab.ts"}
TIMEOUT = 600
SECRETS = ("_API_KEY", "_AUTH_TOKEN")
# GIT_DIR and the like could point the fixture repositories at a real one.
DROPPED = ("WITHSAY_", "CLAUDE_", "CODEX_", "XDG_", "GIT_")
INJECTED = {"PYTHONPATH", "VIRTUAL_ENV", "NODE_PATH", "NODE_OPTIONS"}
VOLATILE = [
    (re.compile(r"<tmp>/(?:ws-|tmp\.?)[\w.-]+"), "<tmp>"),  # a temporary directory the lab or example made
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"), "<id>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})?)?"), "<time>"),
    (re.compile(r"\b\d+(?:\.\d+)? ?ms\b"), "<time>"),
    # Short commit ids have seven characters and may be all digits; "ed25519" is not one.
    (re.compile(r"\b(?!ed25519\b)[0-9a-f]{7,}\b"), "<hash>"),
]
ABSOLUTE = re.compile(r"(?<![\w.<>/-])/[^\s'\"/:]+(?:/[^\s'\"/:]*)*")


class Failure(Exception):
    def __init__(self, reason, next_step, output=""):
        super().__init__(reason)
        self.reason, self.next_step, self.output = reason, next_step, output


def real_home():
    """The account's home directory, whatever HOME says."""
    try:
        import pwd
    except ImportError:  # Windows
        return Path.home()
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


def refuse_real_home(path, home=None):
    if Path(path).resolve().is_relative_to((home or real_home()).resolve()):
        raise Failure("WITHSAY_HOME would be under your real home directory",
                      "set TMPDIR to a directory outside your home and run again")


def package_caches(base):
    """The package caches stay where they are, so a new HOME does not download everything again."""
    keep = {"npm_config_cache": base.get("npm_config_cache") or str(Path(base.get("HOME") or real_home()) / ".npm")}
    for name, what in (("UV_CACHE_DIR", "cache"), ("UV_PYTHON_INSTALL_DIR", "python")):
        if name in base:
            keep[name] = base[name]
        elif shutil.which("uv"):
            found = subprocess.run(["uv", what, "dir"], env=base, capture_output=True, text=True, check=True)
            keep[name] = found.stdout.strip()
    return keep


def isolated_env(tmp, base, core, binary, python):
    env = {key: value for key, value in base.items()
           if not key.startswith(DROPPED) and not key.endswith(SECRETS) and key not in INJECTED}
    env.update(package_caches(base))
    home = tmp / "h"
    for directory in (home, tmp / "lab"):
        directory.mkdir()
    (tmp / "gitconfig").touch()
    env.update(
        HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"), CLAUDE_CONFIG_DIR=str(home / ".claude"),
        CODEX_HOME=str(home / ".codex"), WITHSAY_HOME=str(home / "withsay"), WITHSAY_KEY_DIR=str(home / "keys"),
        WITHSAY_SYSTEM_CONFIG=str(tmp / "absent/config.toml"), GIT_CONFIG_GLOBAL=str(tmp / "gitconfig"),
        GIT_CONFIG_SYSTEM=str(tmp / "gitconfig"), GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Learner",
        GIT_AUTHOR_EMAIL="learner@example.invalid", GIT_COMMITTER_NAME="Learner",
        GIT_COMMITTER_EMAIL="learner@example.invalid", LAB_DIR=str(tmp / "lab"),
        WITHSAY_CORE=str(core), WITHSAY_BIN=str(binary), WITHSAY_GITHUB_API="http://127.0.0.1:9",
        OPENAI_AGENTS_DISABLE_TRACING="1", PYTHONDONTWRITEBYTECODE="1", UV_PYTHON=python,
    )  # fmt: skip
    # TMPDIR stays as it is: a daemon socket path may be 100 bytes at most, so nothing is nested under ours.
    return env


def normalize(text, paths=()):
    """Replace only what changes between runs: temporary paths, ids, hashes and times."""
    for path, label in sorted(paths, key=lambda p: -len(p[0])):
        text = text.replace(path, label)
    for pattern, label in VOLATILE:
        text = pattern.sub(label, text)
    return "\n".join(line.rstrip() for line in text.splitlines())


def scrub(text, paths):
    """For a diagnostic bundle: normalize, then remove every other absolute path."""
    return ABSOLUTE.sub("<path>", normalize(text, paths))


def step(what, cmd, cwd, env):
    try:
        done = subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              errors="replace", timeout=TIMEOUT)
    except FileNotFoundError:
        raise Failure(f"{cmd[0]} is not installed", "install it (see versions/HISTORY.md) and run again") from None
    except subprocess.TimeoutExpired:
        raise Failure(f"{what} took more than {TIMEOUT} seconds", "run it again on an idle machine") from None
    return done


def must(what, cmd, cwd, env):
    done = step(what, cmd, cwd, env)
    if done.returncode:
        raise Failure(f"{what} failed with exit {done.returncode}",
                      "check that WITHSAY_CORE and WITHSAY_BIN match versions/pins.json", done.stdout + done.stderr)


def typescript_dir(core, tmp, example, env):
    """A copy of the TypeScript client and the example, so that nothing is built inside the checkout."""
    mirror = tmp / "core"
    client = "clients/typescript"
    shutil.copytree(core / client, mirror / client, ignore=shutil.ignore_patterns("node_modules", "dist", "build"))
    install = ["npm", "ci", "--no-audit", "--no-fund"]
    must("installing the TypeScript client", install, mirror / client, env)
    must("building the TypeScript client", ["npm", "run", "build"], mirror / client, env)
    if example is None:
        work = mirror / "examples/lab"
        (work / "node_modules").mkdir(parents=True)
        (work / "node_modules/withsay").symlink_to(mirror / client, target_is_directory=True)
        (work / "package.json").write_text('{"type": "module"}\n', encoding="utf-8")
    else:
        work = mirror / "examples" / example
        shutil.copytree(core / "examples" / example, work, ignore=shutil.ignore_patterns("node_modules", "build"))
        must("installing the example", install, work, env)
    return work


def run_example(directory, env):
    """The pinned example, unchanged. It checks its own scenarios."""
    if (directory / "package.json").is_file():
        cmd = ["npm", "start"]
    elif (directory / "run.sh").is_file():
        cmd = ["sh", "run.sh"]
    elif (directory / "pyproject.toml").is_file():
        cmd = ["uv", "run", "--locked", "main.py"]
    else:
        cmd = ["uv", "run", "--no-project", "main.py"]
    must("the pinned example", cmd, directory, env)


def lab_command(lab, language, core, example, work, env):
    if language == "shell":
        return ["sh", str(lab)]
    if language == "typescript":
        shutil.copy(lab, work / lab.name)
        return ["node", str(work / lab.name)]
    project = core / "examples" / (example or "")
    if example and (project / "pyproject.toml").is_file():
        return ["uv", "run", "--locked", "--project", str(project), "python", str(lab)]
    env["PYTHONPATH"] = str(core / "clients/python/src")
    return ["uv", "run", "--no-project", "python", str(lab)]


def run_case(directory, lesson, want, variant, core, binary, pin):
    """One run of one lesson. Returns (raw stdout, normalized stdout) or raises Failure with the paths removed."""
    tmp = Path(tempfile.mkdtemp(prefix="ws-")).resolve()  # macOS: the temp dir is behind a symlink
    paths = [(str(tmp), "<tmp>"), (str(core), "<core>"),
             (str(directory.parents[1]), "<repo>"), (str(binary), "withsay"), (str(real_home()), "<home>"),
             (tempfile.gettempdir(), "<tmp>"), (str(Path(tempfile.gettempdir()).resolve()), "<tmp>")]
    try:
        refuse_real_home(tmp / "h/withsay")
        env = isolated_env(tmp, dict(os.environ), core, binary, pin["python"])
        example, language = lesson["example"], lesson["language"]
        if language == "typescript":
            work = typescript_dir(core, tmp, example, env)
        else:
            work = core / "examples" / example if example else None
        if example and variant is None:
            run_example(work, env)
        if variant:
            env["LAB_VARIANT"] = variant
        cmd = lab_command(directory / LABS[language], language, core, example, work, env)
        done = step("the lab", cmd, env["LAB_DIR"], env)
        got = normalize(done.stdout, paths)
        lines, wanted = got.splitlines(), want["lines"]
        if done.returncode != want["exit"]:
            reason = f"the lab exited {done.returncode}, expected {want['exit']}"
        elif lines != wanted:
            at = next((i for i, (a, b) in enumerate(zip(lines, wanted)) if a != b), min(len(lines), len(wanted)))
            reason = (f"output line {at + 1} is {lines[at] if at < len(lines) else '(missing)'!r}, "
                      f"expected {wanted[at] if at < len(wanted) else '(nothing)'!r}")
        else:
            return done.stdout, got
        raise Failure(reason, "compare the output with transcript.txt and check the pinned versions",
                      done.stdout + done.stderr)
    except Failure as failure:
        failure.reason, failure.output = scrub(failure.reason, paths), scrub(failure.output, paths)
        raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def bundle(name, command, failure, lesson, binary):
    try:
        withsay = subprocess.run([str(binary), "--version"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        withsay = "withsay: no version"
    versions = f"core {lesson.get('core')}, {withsay}, runner python {platform.python_version()}"
    if lesson.get("language") == "typescript" and shutil.which("node"):
        versions += f", node {subprocess.run(['node', '--version'], capture_output=True, text=True).stdout.strip()}"
    output = "".join(f"\n  {line}" for line in failure.output.splitlines()[-40:])
    print(f"FAIL {name}\nversions: {versions}\ncommand: {command}\nreason: {failure.reason}\n"
          f"next step: {failure.next_step}\noutput (paths removed):{output}")


def run_lesson(directory, lesson, variants, core, binary, pins, record, skipped):
    """Run the named cases (None is the lesson without a change). True when none of them fails.

    A variant whose lesson.json row names a command in `needs` is skipped when that command is not on PATH: it is
    added to `skipped`, not passed, and nothing is recorded.
    """
    needs = {row["name"]: row.get("needs") for row in lesson.get("variants", [])}
    before = len(skipped)
    name = directory.name
    command = f"python3 scripts/run_lesson.py {name}"
    transcript = []
    passed = True
    for variant in variants:
        shown = command + (f" --variant {variant}" if variant else "")
        try:
            pin = pins.get(lesson["core"])
            if pin is None or head(core) != lesson["core"]:
                raise Failure("WITHSAY_CORE is not detached at this lesson's pinned core",
                              "check out the core commit named in lesson.json, with its submodules")
            expected = read_json(directory / "expected.json")
            want = expected if variant is None else expected.get("variants", {}).get(variant)
            if want is None:
                known = ", ".join(expected.get("variants", {})) or "none"
                raise Failure(f"no variant {variant}", f"use one of: {known}")
            tool = needs.get(variant)
            if tool and not shutil.which(tool):
                print(f"SKIP {name} ({variant}): {tool} is not on PATH")
                skipped.append(f"{name} ({variant})")
                continue
            raw, got = run_case(directory, lesson, want, variant, core, binary, pin)
        except Failure as failure:
            bundle(name, shown, failure, lesson, binary)
            passed = False
            continue
        print(raw, end="")
        print(f"PASS {name}" + (f" ({variant})" if variant else ""))
        transcript.append(f"$ {shown}\n{got}\n")
    if record and passed and len(skipped) > before:
        print(f"not recorded: {name} has a skipped case")
    elif record and passed:
        (directory / "transcript.txt").write_text("\n".join(transcript), encoding="utf-8", newline="\n")
        lesson["last_run"] = datetime.date.today().isoformat()
        (directory / "lesson.json").write_text(json.dumps(lesson, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf-8", newline="\n")
    return passed


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(prog="run_lesson.py", description="Run a lesson in a throwaway directory.")
    parser.add_argument("lesson", nargs="*")
    parser.add_argument("--all", action="store_true", help="every variant too, of the lessons named or of all of them")
    parser.add_argument("--variant", help="one of the lesson's variants")
    parser.add_argument("--record", action="store_true", help="run every case, then write transcript.txt and last_run")
    args = parser.parse_args(argv)
    if (not args.all and len(args.lesson) != 1) or (args.variant and (args.all or args.record)):
        parser.error("give one lesson id, or --all with any ids; --variant goes with one lesson id alone")
    missing = [name for name in ("WITHSAY_CORE", "WITHSAY_BIN") if not os.environ.get(name)]
    if missing:
        parser.error(f"set {' and '.join(missing)}: see versions/HISTORY.md")
    core, binary = (Path(os.path.abspath(os.environ[name])) for name in ("WITHSAY_CORE", "WITHSAY_BIN"))
    lessons = dict(read_lessons(root))
    runnable = {name: lesson for name, lesson in lessons.items() if "run" in lesson}
    if unknown := [name for name in args.lesson if name not in runnable]:
        parser.error(f"no runnable lesson {', '.join(unknown)}; lessons: {', '.join(lessons) or 'none'}")
    chosen = {name: runnable[name] for name in args.lesson} or runnable
    pins = read_json(root / "versions/pins.json")
    results, skipped = [], []
    for name, lesson in chosen.items():
        variants = [args.variant]
        if args.all or args.record:
            variants += [variant["name"] for variant in lesson["variants"]]
        results.append(run_lesson(root / "lessons" / name, lesson, variants, core, binary, pins, args.record, skipped))
    if args.all:
        note = f"; cases skipped: {', '.join(skipped)}" if skipped else ""
        print(f"{sum(results)} of {len(results)} lessons passed{note}")
    if not all(results):
        return 1
    return 77 if args.variant and skipped else 0  # 77: the one case asked for was skipped, not passed
