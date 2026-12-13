#!/usr/bin/env python3
"""Accessibility lint for Markdown: link text, image alt text, verdicts in words, line width.

Usage: check_text.py [file or directory ...]   (default: the whole repository)
"""
import re
import sys
from pathlib import Path

from check_catalog import ROOT, finish
from check_links import INLINE, lines, markdown_files, without_code

WIDTH = 120
VAGUE = {"", "here", "click here", "this", "link", "this link", "read more", "more"}
# Check marks, crosses and coloured circles: a verdict must also be readable as a word.
SYMBOLS = re.compile("[✅❌✓✔✗✘✖❎\U0001f534\U0001f7e0\U0001f7e1\U0001f7e2]")


def text_errors(files):
    errors = []
    for path in files:
        where = path.resolve()
        where = where.relative_to(ROOT).as_posix() if where.is_relative_to(ROOT) else path.name
        for number, line, fenced in lines(path):
            at = f"{where}:{number}"
            if len(line) > WIDTH and not line.startswith("|") and "://" not in line:
                errors.append(f"{at}: line is wider than {WIDTH} characters")
            if fenced:
                continue
            line = without_code(line)
            for image, text, _ in INLINE.findall(line):
                words = text.strip().strip(".:!").lower()
                if image and not words:
                    errors.append(f"{at}: image has no alt text")
                elif not image and (words in VAGUE or "://" in words):
                    errors.append(f"{at}: link text does not describe the target: '{text}'")
            if re.search(r"<img(?![^>]*\balt=\"[^\"]+\")", line):
                errors.append(f"{at}: image has no alt text")
            if SYMBOLS.search(line):
                errors.append(f"{at}: write the verdict as a word, not as a symbol or colour")
    return errors


def main(argv):
    files = markdown_files([Path(a).resolve() for a in argv] or [ROOT])
    finish("check_text", text_errors(files), f"{len(files)} files")


if __name__ == "__main__":
    main(sys.argv[1:])
