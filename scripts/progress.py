#!/usr/bin/env python3
"""Keep a list of finished lessons on this machine, only if you ask. Nothing is sent anywhere.

    python3 scripts/progress.py                      show what is saved
    python3 scripts/progress.py done <id> --opt-in   save that you finished a lesson
"""
import argparse
import json
import os
from pathlib import Path


def target():
    state = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state"
    return Path(state) / "learn-withsay/progress.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", nargs="?", choices=["done"])
    parser.add_argument("lesson", nargs="?")
    parser.add_argument("--opt-in", action="store_true", help="allow writing the progress file")
    args = parser.parse_args(argv)
    path = target()
    done = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    if args.action is None:
        print("\n".join(done) or "nothing saved")
    elif not args.lesson:
        parser.error("name the lesson you finished")
    elif not args.opt_in:
        print("nothing saved: add --opt-in to keep your progress on this machine")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(sorted({*done, args.lesson}), indent=2) + "\n", encoding="utf-8")
        print(f"saved {args.lesson}; delete {path.name} in the learn-withsay state folder to forget")


if __name__ == "__main__":
    main()
