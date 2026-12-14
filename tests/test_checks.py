import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "checks"), str(ROOT / "scripts")]

import build_catalog  # noqa: E402
import check_catalog  # noqa: E402
import check_features  # noqa: E402
import check_links  # noqa: E402
import check_pins  # noqa: E402
import check_text  # noqa: E402

PINS = check_catalog.read_json(ROOT / "versions/pins.json")
CORE, PIN = next(iter(PINS.items()))

# The sample record of the framework review (page 38), with a full commit and the fields the schema adds.
SAMPLE = {
    "id": "actions.protected.wrong-target",
    "code": "I04",
    "title": "Stop the wrong cancellation",
    "question": "Which order is cancelled?",
    "track": "adapters",
    "level": "intermediate",
    "requires": ["first-receipt", "tool-contracts"],
    "features": ["protected-actions"],
    "framework": "openai-agents",
    "language": "python",
    "enforcement": "before delivery",
    "example": "openai-agents-python",
    "source": [{"repo": "bench", "path": "workloads/sdk_protected.py"}],
    "core": CORE,
    "backend": "scripted-local",
    "network": "setup-only",
    "model_cost": "none",
    "runtime": "seconds",
    "duration_min": 10,
    "status": "runnable",
    "run": {"cmd": "python3 lab.py", "cwd": "."},
    "expected": {"decision": "hold", "unintended_effects": 0},
    "variants": [{"expected": {"decision": "hold"}}],
    "cleanup": "Remove the temporary directory.",
    "next": "actions.protected.retry",
    "route": "/learn/actions/wrong-target",
    "exclusions": ["Does not observe the outside system."],
    "owner": "tutorial maintainers",
}


def lesson(**changes):
    record = copy.deepcopy(SAMPLE)
    record.update(changes)
    return {key: value for key, value in record.items() if value is not ...}


def errors(*lessons, complete=False):
    records = [(record["id"], record) for record in lessons]
    return check_catalog.check(records, {"protected-actions"}, PINS, complete)


def write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


class Temporary(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name).resolve()


class Catalog(unittest.TestCase):
    def assertRejected(self, found, message):
        self.assertTrue(any(message in error for error in found), found)

    def test_accepts_the_sample(self):
        self.assertEqual(errors(lesson()), [])

    def test_accepts_every_optional_field(self):
        record = lesson(switch={"langchain": "a.b"}, affected_versions="x", safe_alternative="x",
                        nearest_alternative="x", last_run="x")
        self.assertEqual(errors(record), [])

    def test_field_rules(self):
        cases = [
            ({"core": CORE[:7]}, ".core: does not match"),
            ({"core": CORE + "\n"}, ".core: does not match"),
            ({"core": "0" * 40}, "not in versions/pins.json"),
            ({"language": "ruby"}, ".language: must be one of"),
            ({"id": "undotted"}, ".id: does not match"),
            ({"code": "I27"}, ".code: does not match"),
            ({"duration_min": True}, ".duration_min: must be integer"),
            ({"title": ...}, ".title: required"),
            ({"colour": "red"}, ".colour: unknown field"),
            ({"source": [{"repo": "core", "path": "../x"}]}, ".source[0].path: does not match"),
            ({"features": ["nothing"]}, "unknown feature nothing"),
            ({"status": "unsupported", "nearest_alternative": "x"}, "run is forbidden"),
            ({"status": "planned"}, "run is forbidden"),
            ({"status": "unsupported", "run": ...}, "nearest_alternative is required"),
            ({"status": "known-defect", "safe_alternative": "x"}, "affected_versions is required"),
            ({"status": "known-defect", "affected_versions": "x"}, "safe_alternative is required"),
            ({"cleanup": ...}, "cleanup is required"),
            ({"run": ...}, "run is required"),
            ({"model_cost": "paid"}, "model_cost must be none"),
        ]
        for changes, message in cases:
            with self.subTest(changes=changes):
                self.assertRejected(errors(lesson(**changes)), message)

    def test_duplicates(self):
        other = lesson(id="a.b", code="I05", route="/other")
        for key in ("id", "code", "route"):
            with self.subTest(key=key):
                self.assertRejected(errors(lesson(), {**other, key: SAMPLE[key]}), f"duplicate {key}")

    def test_directory_name(self):
        found = check_catalog.check([("a.b", lesson())], {"protected-actions"}, PINS, False)
        self.assertRejected(found, "does not equal the directory name")

    def test_dependency_cycle(self):
        first = lesson(requires=["a.b"])
        second = lesson(id="a.b", code="I05", route="/other", requires=[SAMPLE["id"]])
        self.assertRejected(errors(first, second), "dependency cycle")

    def test_switch_keys(self):
        alone = {"requires": [], "next": ...}
        here = lesson(switch={"typescript": "a.b", "langchain": "a.c"}, **alone)
        same = lesson(id="a.b", code="B01", route="/b", language="typescript", **alone)
        other = lesson(id="a.c", code="B02", route="/c", framework="langchain", **alone)
        self.assertEqual(errors(here, same, other, complete=True), [])
        here = lesson(switch={"typescript-sdk": "a.b"}, **alone)
        self.assertRejected(errors(here, same, complete=True), "switch key typescript-sdk for a.b must be typescript")

    def test_references_resolve_only_in_a_complete_catalog(self):
        self.assertEqual(errors(lesson()), [])
        found = errors(lesson(), complete=True)
        self.assertRejected(found, "unknown lesson actions.protected.retry")
        self.assertRejected(found, "unknown lesson first-receipt")

    def test_unknown_schema_keyword_is_an_error(self):
        with self.assertRaises(ValueError):
            check_catalog.schema_errors("x", {"maxLength": 1}, "x")


class Pins(Temporary):
    def setUp(self):
        super().setUp()
        write(self.tmp, ".git/HEAD", CORE + "\n")
        write(self.tmp, "docs/.git", "gitdir: ../.git/modules/docs\n")
        write(self.tmp, ".git/modules/docs/HEAD", PIN["docs"] + "\n")
        write(self.tmp, "examples/.git/HEAD", PIN["examples"] + "\n")
        write(self.tmp, "tools/.git/HEAD", PIN["bench"] + "\n")
        write(self.tmp, "tools/workloads/sdk_protected.py", "")
        for name in ("openai-agents-python", "stories", ".github"):
            (self.tmp / "examples" / name).mkdir()
        self.excluded = [{"example": "stories", "reason": "data", "owner": "maintainers"}]

    def errors(self, *lessons, excluded=None, complete=True):
        records = [(record["id"], record) for record in lessons]
        excluded = self.excluded if excluded is None else excluded
        return check_pins.source_errors(records, excluded, self.tmp, PINS, complete)

    def test_committed_pins_are_valid(self):
        self.assertEqual(check_pins.pin_errors(PINS), [])
        self.assertNotEqual(check_pins.pin_errors({CORE[:7]: PIN}), [])
        self.assertNotEqual(check_pins.pin_errors({CORE: {**PIN, "docs": "main"}}), [])

    def test_present_sources_pass(self):
        self.assertEqual(self.errors(lesson()), [])

    def test_missing_source_path(self):
        found = self.errors(lesson(source=[{"repo": "examples", "path": "nowhere/main.py"}]))
        self.assertEqual(found, [f"{SAMPLE['id']}: missing source path examples:nowhere/main.py"])

    def test_orphan_example(self):
        (self.tmp / "examples/orphan").mkdir()
        message = "example orphan has no lesson and no excluded.json row"
        self.assertEqual(self.errors(lesson()), [message])
        self.assertEqual(self.errors(lesson(), complete=False), [])
        row = {"example": "orphan", "reason": "r", "owner": "o"}
        self.assertEqual(self.errors(lesson(), excluded=self.excluded + [row]), [])

    def test_excluded_row_needs_reason_and_owner(self):
        self.assertNotEqual(check_pins.excluded_errors([{"example": "stories"}]), [])

    def test_checkout_at_another_commit(self):
        write(self.tmp, "tools/.git/HEAD", "ref: refs/heads/main\n")
        self.assertIn("bench checkout is not detached", self.errors(lesson())[0])


class Markdown(Temporary):
    def test_links_and_anchors(self):
        write(self.tmp, "b.md", "# A `b` heading\n\n## A `b` heading\n")
        good = write(self.tmp, "a.md", "[one](b.md#a-b-heading-1) [web](https://example.com/x)\n```\n[x](no)\n```\n")
        self.assertEqual(check_links.link_errors([good], self.tmp), [])
        bad = write(self.tmp, "c.md", "[one](missing.md) [two](b.md#none) [three](../outside)\n")
        self.assertEqual(len(check_links.link_errors([bad], self.tmp)), 3)

    def test_text(self):
        good = write(self.tmp, "a.md", "[The first lesson](a.md) ![Receipt fields](r.png) CONTRADICTED\n")
        self.assertEqual(check_text.text_errors([good]), [])
        bad = write(self.tmp, "b.md", "[here](a.md)\n![](r.png)\n✅\n" + "x" * 121 + "\n")
        self.assertEqual(len(check_text.text_errors([bad])), 4)


class Skeleton(Temporary):
    def test_build_is_sorted_and_stable(self):
        self.assertEqual(build_catalog.render(self.tmp), "[]\n")
        for name in ("b.two", "a.one"):
            write(self.tmp, f"lessons/{name}/lesson.json", f'{{"id": "{name}"}}')
        first = build_catalog.render(self.tmp)
        self.assertLess(first.index("a.one"), first.index("b.two"))
        self.assertEqual(first, build_catalog.render(self.tmp))

    def test_committed_features(self):
        features = check_catalog.read_json(ROOT / "catalog/features.json")
        self.assertEqual(check_features.feature_errors(features), [])


class TrackPages(Temporary):
    def test_pages_resolve_links_and_move_part_links_up_one_level(self):
        record = lesson(requires=[], next=..., track="operate",
                        variants=[{"name": "live", "needs": "initdb", "expected": {}}])
        write(self.tmp, "lessons/a.b/lesson.json", json.dumps(record | {"id": "a.b"}))
        write(self.tmp, "tracks/_parts/operate-recovery.md", "# Recovery\n\n[one](../../lessons/a.b/README.md)\n")
        write(self.tmp, "tracks/_parts/operate-handover.md", "[x]: ../../lessons/a.b/README.md\n")
        page = build_catalog.outputs(self.tmp)[self.tmp / "tracks/operate.md"]
        for wanted in ("## Recovery", "[one](../lessons/a.b/README.md)", "[x]: ../lessons/a.b/README.md",
                       "the live variant is skipped without initdb"):
            self.assertIn(wanted, page)
        self.assertNotIn("](../../", page)


if __name__ == "__main__":
    unittest.main()
