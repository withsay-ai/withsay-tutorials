#!/usr/bin/env python3
"""Check the shape of catalog/features.json: unique ids, each with a title."""
import re

from check_catalog import ROOT, finish, read_json


def feature_errors(features):
    if not isinstance(features, list) or not all(isinstance(f, dict) for f in features):
        return ["features.json must be a list of objects"]
    errors, seen = [], set()
    for feature in features:
        name = str(feature.get("id", ""))
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            errors.append(f"bad feature id '{name}'")
        if name in seen:
            errors.append(f"duplicate feature id {name}")
        seen.add(name)
        if not feature.get("title"):
            errors.append(f"{name}: title is required")
    return errors


def main():
    features = read_json(ROOT / "catalog/features.json")
    finish("check_features", feature_errors(features), f"{len(features)} features")


if __name__ == "__main__":
    main()
