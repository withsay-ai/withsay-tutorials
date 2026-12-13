"""The lesson runner, changed.py and progress.py. Needs no core checkout, binary or network."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "labs/_runner"), str(ROOT / "scripts"), str(ROOT / "checks")]
import changed  # noqa: E402
import progress  # noqa: E402
import runner  # noqa: E402
from check_catalog import read_lessons  # noqa: E402

PIN = "0" * 40


def quiet(function, *args, **kwargs):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = function(*args, **kwargs)
    return code, out.getvalue()


class Runner(unittest.TestCase):
    def test_refuses_a_withsay_home_under_the_real_home(self):
        with tempfile.TemporaryDirectory() as home:
            with self.assertRaises(runner.Failure):
                runner.refuse_real_home(Path(home, "x/withsay"), Path(home))
            runner.refuse_real_home(Path(home, "withsay"), Path(home, "elsewhere"))

    def test_environment_is_isolated(self):
        base = {"PATH": "/bin", "OPENAI_API_KEY": "k", "MY_API_KEY": "k", "ANTHROPIC_AUTH_TOKEN": "k",
                "GIT_DIR": "/x", "WITHSAY_SERVE": "/x", "CLAUDE_CODE": "1", "PYTHONPATH": "/x",
                "UV_CACHE_DIR": "/c", "UV_PYTHON_INSTALL_DIR": "/p"}
        with tempfile.TemporaryDirectory() as tmp:
            env = runner.isolated_env(Path(tmp), base, Path(tmp), Path("withsay"), "3.12")
            for name in ("OPENAI_API_KEY", "MY_API_KEY", "ANTHROPIC_AUTH_TOKEN", "GIT_DIR", "WITHSAY_SERVE",
                         "CLAUDE_CODE", "PYTHONPATH"):
                self.assertNotIn(name, env)
            for name in ("HOME", "XDG_CONFIG_HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME", "WITHSAY_HOME",
                         "WITHSAY_KEY_DIR", "WITHSAY_SYSTEM_CONFIG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"):
                self.assertTrue(env[name].startswith(tmp), name)
            self.assertFalse(Path(env["WITHSAY_SYSTEM_CONFIG"]).exists())
            self.assertEqual(Path(env["GIT_CONFIG_GLOBAL"]).read_text(), "")

    def test_normalizes_only_what_changes_between_runs(self):
        text = ("RECEIPT r_0000  2026-12-13 15:26Z\n"
                "key ed25519:e8ec707b9ba568c57a9ba0566a47d43a local aaae789 draft P-335a623f\n"
                "E-0001 on 2026-12-13, took 12ms, session 1b4e28ba-2fa1-11d2-883f-0016d3cca427\n"
                "/tmp/ws-1/lab exit 2, 4 entries, A-170, order 100000, 15% off within 5 business days")
        self.assertEqual(
            runner.normalize(text, [("/tmp/ws-1", "<tmp>")]),
            "RECEIPT r_0000  <time>\n"
            "key ed25519:<hash> local <hash> draft P-<hash>\n"
            "E-0001 on <time>, took <time>, session <id>\n"
            "<tmp>/lab exit 2, 4 entries, A-170, order 100000, 15% off within 5 business days")

    def test_a_failing_lesson_prints_a_bundle_without_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, core = Path(tmp, "repo"), Path(tmp, "core")
            (core / ".git").mkdir(parents=True)
            (core / ".git/HEAD").write_text(PIN + "\n")
            lesson = root / "lessons/x.fail"
            lesson.mkdir(parents=True)
            (root / "versions").mkdir()
            (root / "versions/pins.json").write_text(json.dumps({PIN: {"python": "3.12"}}))
            record = {"id": "x.fail", "core": PIN, "language": "shell", "example": None, "variants": [],
                      "run": {}, "status": "runnable"}
            (lesson / "lesson.json").write_text(json.dumps(record))
            (lesson / "expected.json").write_text(json.dumps({"exit": 0, "lines": ["never printed"]}))
            (lesson / "run.sh").write_text(
                'echo "$WITHSAY_CORE $HOME $PWD $WITHSAY_BIN /etc/hosts file:/etc/hosts"\necho oh >&2\nexit 1\n')
            binary = Path(tmp, "withsay")
            binary.write_text("#!/bin/sh\necho withsay 9.9.9\n")
            binary.chmod(0o755)
            env = {"WITHSAY_CORE": str(core), "WITHSAY_BIN": str(binary), "UV_CACHE_DIR": tmp,
                   "UV_PYTHON_INSTALL_DIR": tmp}
            with mock.patch.dict(os.environ, env):
                code, out = quiet(runner.main, ["x.fail"], root)
            self.assertEqual(code, 1)
            for part in ("versions:", "withsay 9.9.9", PIN, "command: python3 scripts/run_lesson.py x.fail",
                         "reason:", "next step:", "oh"):
                self.assertIn(part, out)
            for path in (tmp, str(Path(tmp).resolve()), "/etc/hosts"):
                self.assertNotIn(path, out)
            self.assertFalse((lesson / "transcript.txt").exists())

    def test_a_variant_is_skipped_only_when_it_declares_a_missing_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, core = Path(tmp, "repo"), Path(tmp, "core")
            (core / ".git").mkdir(parents=True)
            (core / ".git/HEAD").write_text(PIN + "\n")
            lesson = root / "lessons/x.skip"
            lesson.mkdir(parents=True)
            (root / "versions").mkdir()
            (root / "versions/pins.json").write_text(json.dumps({PIN: {"python": "3.12"}}))
            record = {"id": "x.skip", "core": PIN, "language": "shell", "example": None, "run": {},
                      "variants": [{"name": "declared", "needs": "no-such-command"}, {"name": "silent"}]}
            (lesson / "lesson.json").write_text(json.dumps(record))
            case = {"exit": 0, "lines": ["checked"]}
            (lesson / "expected.json").write_text(json.dumps(case | {"variants": {"declared": case, "silent": case}}))
            (lesson / "run.sh").write_text('if [ -z "${LAB_VARIANT:-}" ]; then echo checked; else echo skipped; fi\n')
            env = {"WITHSAY_CORE": str(core), "WITHSAY_BIN": "withsay", "UV_CACHE_DIR": tmp,
                   "UV_PYTHON_INSTALL_DIR": tmp}
            with mock.patch.dict(os.environ, env):
                code, out = quiet(runner.main, ["x.skip", "--variant", "declared"], root)
                self.assertEqual(code, 77)
                self.assertIn("SKIP x.skip (declared): no-such-command is not on PATH", out)
                self.assertNotIn("PASS", out)
                self.assertEqual(quiet(runner.main, ["x.skip", "--variant", "silent"], root)[0], 1)
                code, out = quiet(runner.main, ["--all", "x.skip"], root)
                self.assertEqual(code, 1)
                self.assertIn("0 of 1 lessons passed; cases skipped: x.skip (declared)", out)
                record["variants"].pop()
                (lesson / "lesson.json").write_text(json.dumps(record))
                code, out = quiet(runner.main, ["x.skip", "--record"], root)
                self.assertEqual(code, 0)
                self.assertIn("not recorded", out)
                self.assertFalse((lesson / "transcript.txt").exists())

    def test_committed_lessons_keep_the_conventions(self):
        for name, lesson in read_lessons(ROOT):
            with self.subTest(name):
                directory = ROOT / "lessons" / name
                expected = json.loads((directory / "expected.json").read_text(encoding="utf-8"))
                self.assertEqual(sorted(v["name"] for v in lesson["variants"]), sorted(expected.get("variants", {})))
                if "run" in lesson:
                    self.assertEqual(lesson["run"], {"cmd": f"python3 scripts/run_lesson.py {name}", "cwd": "."})
                    self.assertTrue((directory / runner.LABS[lesson["language"]]).is_file())
                    self.assertTrue((directory / "transcript.txt").is_file())


class Changed(unittest.TestCase):
    RECORDS = [
        ("a.base", {"example": "cli", "requires": [], "source": [{"repo": "examples", "path": "cli"}]}),
        ("a.next", {"example": None, "requires": ["a.base"], "source": [{"repo": "bench", "path": "workloads"}]}),
        ("b.other", {"example": "mcp", "requires": [], "source": []}),
    ]

    def test_a_changed_example_runs_its_lessons_and_their_dependents(self):
        self.assertEqual(changed.affected(["examples/cli/run.sh"], self.RECORDS), ["a.base", "a.next"])
        self.assertEqual(changed.affected(["examples/mcp/main.py"], self.RECORDS), ["b.other"])

    def test_a_changed_source_path_or_lesson_file(self):
        self.assertEqual(changed.affected(["tools/workloads/sdk.py"], self.RECORDS), ["a.next"])
        self.assertEqual(changed.affected(["lessons/b.other/README.md", "README.md"], self.RECORDS), ["b.other"])

    def test_a_changed_runner_or_framework_runs_everything(self):
        for path in ("labs/_runner/runner.py", "scripts/run_lesson.py", "versions/pins.json",
                     "catalog/lessons.schema.json", "clients/python/src/withsay/client.py"):
            self.assertEqual(changed.affected([path], self.RECORDS), ["a.base", "a.next", "b.other"], path)


class Progress(unittest.TestCase):
    def test_writes_nothing_without_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"XDG_STATE_HOME": tmp}):
            quiet(progress.main, ["done", "first-evidence.push"])
            self.assertEqual(list(Path(tmp).iterdir()), [])
            quiet(progress.main, ["done", "first-evidence.push", "--opt-in"])
            self.assertIn("first-evidence.push", quiet(progress.main, [])[1])


if __name__ == "__main__":
    unittest.main()
