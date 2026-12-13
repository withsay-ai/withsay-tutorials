#!/usr/bin/env python3
"""Check versions/pins.json and, with WITHSAY_CORE set, what lessons take from the pinned checkout.

WITHSAY_CORE is a core checkout with its submodules, each detached at the pinned commit. No git command is run.
"""
import os
import re
from pathlib import Path

from check_catalog import ROOT, finish, lesson_schema, read_json, read_lessons, schema_errors

# repo name in lesson.json -> directory in a core checkout
REPOS = {"core": ".", "docs": "docs", "examples": "examples", "bench": "tools"}
SHA = re.compile(r"[0-9a-f]{40}")


def pin_errors(pins):
    if not isinstance(pins, dict) or not pins:
        return ["versions/pins.json must be an object with at least one core commit"]
    errors = []
    for core, pin in pins.items():
        if not SHA.fullmatch(core):
            errors.append(f"{core}: the core commit must be 40 hex characters")
        if not isinstance(pin, dict):
            errors.append(f"{core}: must be an object")
            continue
        errors += [f"{core}: {key} must be a 40 hex commit" for key in ("docs", "examples", "bench")
                   if not SHA.fullmatch(str(pin.get(key, "")))]
        errors += [f"{core}: {key} is required" for key in ("rust", "python", "node", "note") if not pin.get(key)]
    return errors


def head(checkout):
    """The content of HEAD, read without running git: a commit id when the checkout is detached."""
    try:
        git = checkout / ".git"
        if git.is_file():  # a submodule or worktree: "gitdir: <path>"
            git = checkout / git.read_text(encoding="utf-8").partition(":")[2].strip()
        return (git / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def examples_at(core_dir):
    return {d.name for d in (core_dir / "examples").iterdir() if d.is_dir() and not d.name.startswith(".")}


def excluded_errors(excluded):
    return [f"excluded.json row {index}: example, reason and owner are required" for index, row in enumerate(excluded)
            if not all(row.get(key) for key in ("example", "reason", "owner"))]


def source_errors(records, excluded, core_dir, pins, complete):
    """complete: every lesson is present, so every example must be named or excluded."""
    core = head(core_dir)
    if core not in pins:
        return ["WITHSAY_CORE is not a checkout detached at a core commit of versions/pins.json"]
    errors = [f"the {repo} checkout is not detached at its pin {pins[core][repo]}"
              for repo, directory in REPOS.items()
              if repo != "core" and head(core_dir / directory) != pins[core][repo]]
    if errors:
        return errors
    examples = examples_at(core_dir)
    skipped = {row.get("example") for row in excluded}
    errors = [f"excluded.json: no example {name} at the pin" for name in sorted(skipped - examples - {None})]
    named = set()
    schema = lesson_schema()
    for name, lesson in records:
        if schema_errors(lesson, schema, name):
            errors.append(f"{name}: not a valid record; run checks/check_catalog.py")
            continue
        # shortcut: one checkout verifies one core pin; take a checkout per pin when a second pin appears.
        if lesson["core"] != core:
            errors.append(f"{name}: WITHSAY_CORE is not at this lesson's core {lesson['core']}")
            continue
        errors += [f"{name}: missing source path {s['repo']}:{s['path']}" for s in lesson["source"]
                   if not (core_dir / REPOS[s["repo"]] / s["path"]).exists()]
        if lesson["example"] is not None:
            named.add(lesson["example"])
            if lesson["example"] not in examples:
                errors.append(f"{name}: no example {lesson['example']} at the pin")
    if complete:
        errors += [f"example {name} has no lesson and no excluded.json row"
                   for name in sorted(examples - named - skipped)]
    return errors


def main(root=ROOT):
    pins = read_json(root / "versions/pins.json")
    excluded = read_json(root / "catalog/excluded.json")
    records = read_lessons(root)
    complete = bool(read_json(root / "catalog/lessons.json"))
    errors = pin_errors(pins) + excluded_errors(excluded)
    core_dir = os.environ.get("WITHSAY_CORE")
    if errors:
        pass
    elif core_dir:
        errors = source_errors(records, excluded, Path(core_dir), pins, complete)
        if not complete:
            print("check_pins: skipped the orphan example rule (the catalog is empty)")
    elif records or complete:
        errors = ["WITHSAY_CORE is not set, so lesson sources and examples cannot be checked"]
    else:
        print("check_pins: skipped source paths and examples (no lessons and WITHSAY_CORE is not set)")
    finish("check_pins", errors, f"{len(pins)} pin(s)")


if __name__ == "__main__":
    main()
