#!/usr/bin/env python3
"""Run one lesson, or all of them, against a pinned core.

    WITHSAY_CORE=<pinned core checkout> WITHSAY_BIN=<binary built from it> \\
        python3 scripts/run_lesson.py <id>|--all [--variant NAME] [--record]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "labs/_runner"))
from runner import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
