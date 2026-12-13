#!/usr/bin/env python3
"""Write catalog/lessons.json from lessons/*/lesson.json. With --check, fail if it is out of date."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "checks"))
from check_catalog import ROOT, build, read_lessons  # noqa: E402


def render(root=ROOT):
    return json.dumps(build(read_lessons(root)), indent=2, ensure_ascii=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    target = ROOT / "catalog/lessons.json"
    if not parser.parse_args().check:
        target.write_text(render(), encoding="utf-8", newline="\n")
    elif target.read_text(encoding="utf-8") != render():
        sys.exit("catalog/lessons.json is out of date: run scripts/build_catalog.py")


if __name__ == "__main__":
    main()
