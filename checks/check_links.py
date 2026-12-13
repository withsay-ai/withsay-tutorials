#!/usr/bin/env python3
"""Check that relative links and anchors in Markdown resolve inside this repository. No network."""
import re
import sys
from pathlib import Path
from urllib.parse import unquote

from check_catalog import ROOT, finish

SKIP = {".git", ".venv", "node_modules"}
INLINE = re.compile(r"(!?)\[([^\]]*)\]\(\s*<?([^)\s>]*)>?(?:\s+\"[^\"]*\")?\s*\)")
DEFINITION = re.compile(r"^\s*\[[^\]]+\]:\s*<?([^\s>]+)")


def markdown_files(paths):
    files = []
    for path in paths:
        found = [path] if path.is_file() else sorted(
            p for p in path.rglob("*.md") if not SKIP & set(p.relative_to(path).parts))
        if not found:
            sys.exit(f"no Markdown found at {path.name}")
        files += found
    return files


def lines(path):
    """(number, line, inside a fenced block)"""
    fence = None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        mark = re.match(r"\s*(`{3,}|~{3,})", line)
        if fence is None and mark:
            fence = mark[1]
            yield number, line, True
        elif fence is not None:
            yield number, line, True
            if mark and mark[1].startswith(fence) and not line.strip()[len(mark[1]):]:
                fence = None
        else:
            yield number, line, False


def without_code(line):
    return re.sub(r"`[^`]*`", "code", line)


def anchors(path):
    seen, result = {}, set()
    for _, line, fenced in lines(path):
        if not fenced and (heading := re.match(r"#{1,6}\s+(.*?)\s*#*$", line)):
            text = INLINE.sub(lambda m: m[2], heading[1]).lower()
            slug = re.sub(r"[^\w\- ]", "", text).replace(" ", "-")
            result.add(f"{slug}-{seen[slug]}" if slug in seen else slug)
            seen[slug] = seen.get(slug, 0) + 1
    return result


def link_errors(files, root=ROOT):
    root = root.resolve()
    errors = []
    for path in files:
        where = path.resolve().relative_to(root).as_posix()
        for number, line, fenced in lines(path):
            if fenced:
                continue
            line = without_code(line)
            targets = [m[3] for m in INLINE.finditer(line)] + DEFINITION.findall(line)
            for target in targets:
                if re.match(r"[a-zA-Z][\w+.-]*:", target):
                    continue
                file, _, anchor = unquote(target).partition("#")
                other = (path.parent / file).resolve() if file else path.resolve()
                if file.startswith("/") or not other.is_relative_to(root) or not other.exists():
                    errors.append(f"{where}:{number}: broken link {target}")
                elif anchor and other.suffix == ".md" and anchor not in anchors(other):
                    errors.append(f"{where}:{number}: missing anchor {target}")
    return errors


def main(argv):
    files = markdown_files([Path(a).resolve() for a in argv] or [ROOT])
    finish("check_links", link_errors(files), f"{len(files)} files")


if __name__ == "__main__":
    main(sys.argv[1:])
