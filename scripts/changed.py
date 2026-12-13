#!/usr/bin/env python3
"""Print the lessons to run after a change, one id per line.

Paths come as arguments or on stdin, relative to this repository (lessons/..., labs/...) or to a core checkout
(examples/..., tools/..., clients/...). Lessons that require a changed lesson are included.
"""
import posixpath
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "checks"))
from check_catalog import read_lessons  # noqa: E402
from check_pins import REPOS  # noqa: E402

# A change here reaches every lesson: the runner, the pins, the schema, or the framework code under the lessons.
EVERYTHING = ("labs/", "scripts/run_lesson.py", "versions/", "catalog/lessons.schema.json", "clients/", "crates/",
              "Cargo.")


def affected(paths, records):
    names = {name for name, _ in records}
    if any(path.startswith(EVERYTHING) for path in paths):
        return sorted(names)
    hit = {path.split("/")[1] for path in paths if path.startswith(("lessons/", "fixtures/"))} & names
    for name, lesson in records:
        covered = [posixpath.normpath(f"{REPOS[s['repo']]}/{s['path']}") for s in lesson["source"]]
        covered += [f"examples/{lesson['example']}"] if lesson["example"] else []
        if any(path == c or path.startswith(c + "/") for path in paths for c in covered):
            hit.add(name)
    while more := {name for name, lesson in records if name not in hit and hit & set(lesson["requires"])}:
        hit |= more
    return sorted(hit)


def main(argv):
    for name in affected(argv or sys.stdin.read().split(), read_lessons()):
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
