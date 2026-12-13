#!/usr/bin/env python3
"""Check every lessons/*/lesson.json against the schema and the catalog rules."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYWORDS = {"$schema", "title", "description", "type", "properties", "required", "additionalProperties",
            "items", "enum", "pattern", "minimum", "minLength"}
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "null": type(None)}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        reason = getattr(error, "strerror", None) or error
        sys.exit(f"{path.parent.name}/{path.name}: {reason}")


def lesson_schema():
    return read_json(ROOT / "catalog/lessons.schema.json")["items"]


def schema_errors(value, schema, where):
    """The subset of JSON Schema that lessons.schema.json uses; any other keyword is an error."""
    if unknown := schema.keys() - KEYWORDS:
        raise ValueError(f"schema keyword not supported: {sorted(unknown)}")
    if kinds := schema.get("type"):
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if isinstance(value, bool) or not isinstance(value, tuple(TYPES[k] for k in kinds)):
            return [f"{where}: must be {' or '.join(kinds)}"]
    errors = []
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{where}: must be one of {', '.join(schema['enum'])}")
    if isinstance(value, str):
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            errors.append(f"{where}: does not match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{where}: must not be empty")
    if isinstance(value, int) and value < schema.get("minimum", value):
        errors.append(f"{where}: must be at least {schema['minimum']}")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        errors += [f"{where}.{key}: required" for key in schema.get("required", []) if key not in value]
        for key, item in value.items():
            if key in properties:
                errors += schema_errors(item, properties[key], f"{where}.{key}")
            elif extra is False:
                errors.append(f"{where}.{key}: unknown field")
            elif isinstance(extra, dict):
                errors += schema_errors(item, extra, f"{where}.{key}")
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            errors += schema_errors(item, schema["items"], f"{where}[{index}]")
    return errors


def read_lessons(root=ROOT):
    """[(directory name, record)] for every lesson directory."""
    return [(d.name, read_json(d / "lesson.json")) for d in sorted((root / "lessons").glob("*")) if d.is_dir()]


def build(records):
    return sorted((record for _, record in records), key=lambda r: str(r.get("id")))


def status_errors(name, lesson):
    status = lesson["status"]
    runnable = status == "runnable" or "run" in lesson
    errors = []
    if status in ("unsupported", "planned") and "run" in lesson:
        errors.append(f"{name}: run is forbidden when status is {status}")
    if status == "runnable" and "run" not in lesson:
        errors.append(f"{name}: run is required when status is runnable")
    if runnable and "cleanup" not in lesson:
        errors.append(f"{name}: cleanup is required for a lesson that runs")
    if runnable and lesson["model_cost"] != "none":
        errors.append(f"{name}: model_cost must be none for a lesson that runs")
    needed = {"known-defect": ("affected_versions", "safe_alternative"), "unsupported": ("nearest_alternative",)}
    errors += [f"{name}: {key} is required when status is {status}"
               for key in needed.get(status, ()) if key not in lesson]
    return errors


def cycle_errors(requires):
    done, errors = set(), []

    def visit(node, path):
        if node in path:
            errors.append(f"dependency cycle: {' -> '.join(path[path.index(node):] + [node])}")
        elif node not in done:
            for other in requires.get(node, []):
                visit(other, path + [node])
            done.add(node)

    for node in requires:
        visit(node, [])
    return errors


def switch_errors(lessons):
    """A switch key is the target's framework, or the target's language when the framework is the same."""
    errors = []
    for name, lesson in lessons.items():
        for key, ref in lesson.get("switch", {}).items():
            if other := lessons.get(ref):
                want = other["language" if other["framework"] == lesson["framework"] else "framework"]
                if key != want:
                    errors.append(f"{name}: switch key {key} for {ref} must be {want}")
    return errors


def check(records, features, pins, complete):
    """complete: every lesson is present, so requires, next and switch must resolve."""
    schema = lesson_schema()
    errors, valid = [], []
    for name, lesson in records:
        found = schema_errors(lesson, schema, name)
        errors += found
        if not found:
            valid.append((name, lesson))
    for key in ("id", "code", "route"):
        seen = {}
        for name, lesson in valid:
            if lesson[key] in seen:
                errors.append(f"{name}: duplicate {key} {lesson[key]} (also in {seen[lesson[key]]})")
            seen.setdefault(lesson[key], name)
    ids = {lesson["id"] for _, lesson in valid}
    for name, lesson in valid:
        if lesson["id"] != name:
            errors.append(f"{name}: id {lesson['id']} does not equal the directory name")
        if lesson["core"] not in pins:
            errors.append(f"{name}: core {lesson['core']} is not in versions/pins.json")
        errors += [f"{name}: unknown feature {f}" for f in lesson["features"] if f not in features]
        errors += status_errors(name, lesson)
        if complete:
            refs = lesson["requires"] + list(lesson.get("switch", {}).values())
            refs += [lesson["next"]] if "next" in lesson else []
            errors += [f"{name}: unknown lesson {ref}" for ref in refs if ref not in ids]
    if complete:
        errors += switch_errors({lesson["id"]: lesson for _, lesson in valid})
    return errors + cycle_errors({lesson["id"]: lesson["requires"] for _, lesson in valid})


def finish(name, errors, summary):
    for error in errors:
        print(f"{name}: {error}")
    if errors:
        sys.exit(1)
    print(f"{name}: ok ({summary})")


def main(root=ROOT):
    records = read_lessons(root)
    catalog = read_json(root / "catalog/lessons.json")
    features = {f["id"] for f in read_json(root / "catalog/features.json")}
    # An empty catalog means lessons are still being written, so cross-references may not resolve yet.
    errors = check(records, features, read_json(root / "versions/pins.json"), complete=bool(catalog))
    if catalog and catalog != build(records):
        errors.append("catalog/lessons.json is stale: run scripts/build_catalog.py")
    if records and not catalog:
        print("check_catalog: skipped requires, next and switch resolution (the catalog is empty)")
    finish("check_catalog", errors, f"{len(records)} lessons")


if __name__ == "__main__":
    main()
