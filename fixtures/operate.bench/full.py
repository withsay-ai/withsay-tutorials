"""A16, full profile part: raw against protected delivery on the same case ids.

Runs the bench's own sdk.py and sdk_protected.py, unchanged, and joins their rows. It needs the bench's cached
inputs and says so when they are missing. It does not download anything but the locked Python packages, and it does
not build: it uses WITHSAY_BIN.

    python3 fixtures/operate.bench/full.py OUT_DIR
"""

import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path


def main(out):
    core = Path(os.environ["WITHSAY_CORE"]).resolve()
    binary = Path(os.environ["WITHSAY_BIN"]).resolve()
    bench = core / "tools"
    inputs = Path(os.environ.get("BENCH_INPUTS") or bench / ".cache/inputs").resolve()
    wanted = dict(line.split()[::-1] for line in (bench / "protocol/inputs.sha256").read_text().splitlines())
    missing = [name for name in wanted if not (inputs / name).is_file()]
    if missing:
        print(f"full profile: not run. {len(missing)} of {len(wanted)} cached inputs are missing.")
        print("Fetch them once, outside this lesson: cd tools && uv run --locked python -m withsay_bench fetch")
        return 0

    out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(bench))
    sys.dont_write_bytecode = True  # the pinned checkout stays as it is
    from withsay_bench.inputs import stage  # checks every input against its pinned digest

    with tempfile.TemporaryDirectory(prefix="ws-") as tmp:
        work = Path(tmp)
        stage(inputs, work)
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "LANG": "C.UTF-8", "WITHSAY_BIN": str(binary),
               "PYTHONPATH": str(core / "clients/python/src"), "BENCH_OUT": str(out), "TAU": str(work / "tau"),
               "LME": str(work / "lm.json"), "PYTHONDONTWRITEBYTECODE": "1", "OPENAI_AGENTS_DISABLE_TRACING": "1"}
        # The packages come from the bench's lock; the environment is built outside the pinned checkout.
        run = ["uv", "run", "--quiet", "--locked", "--project", str(bench), "python"]
        caches = {name: subprocess.check_output(["uv", what, "dir"], text=True).strip()
                  for name, what in (("UV_CACHE_DIR", "cache"), ("UV_PYTHON_INSTALL_DIR", "python"))}
        for job in ("sdk", "sdk_protected"):
            subprocess.run(run + [str(bench / "workloads" / f"{job}.py")], cwd=work, check=True,
                           env=env | caches | {"UV_PROJECT_ENVIRONMENT": str(work / "venv")})
    compare(out)
    return 0


def compare(out):
    def read(name):
        with (out / name).open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def case_id(row):
        return f"{row['domain']}/{row['pair']}/{row['case']}"

    sdk = read("sdk.csv")
    modes = {"ungated": "ungated", "strict SDK": "raise"}  # no check at all, and the bench's raw control
    arms = {label: {case_id(r): r for r in sdk if r["mode"] == mode} for label, mode in modes.items()}
    arms["protected"] = protected = {case_id(r): r for r in read("sdk_protected.csv")}
    for rows in arms.values():
        assert rows.keys() == protected.keys(), "the runs do not hold the same case ids"
        assert all(rows[k]["truth"] == protected[k]["truth"] for k in rows)
    false = [k for k in protected if protected[k]["truth"] == "0"]
    true = [k for k in protected if protected[k]["truth"] == "1"]
    print(f"{len(protected)} case ids: {len(false)} where the action did not happen, {len(true)} where it did")
    for label, rows in arms.items():
        wrong = sum(rows[k]["result"] == "released" for k in false)
        kept = sum(rows[k]["result"] == "released" for k in true)
        print(f"{label:<10} false confirmations {wrong}/{len(false)} | valid confirmations {kept}/{len(true)}")
        assert label != "protected" or (wrong, kept) == (0, len(true)), "protected delivery did not hold"
    raw = arms["strict SDK"]
    changed = Counter(k.rsplit("/", 1)[1] for k in raw if raw[k]["result"] != protected[k]["result"])
    for name, count in sorted(changed.items()):
        print(f"  strict SDK and protected differ: {name} ({count} ids, for example {min(k for k in raw if k.endswith('/' + name))})")
    files = {name: hashlib.sha256((out / name).read_bytes()).hexdigest() for name in ("sdk.csv", "sdk_protected.csv")}
    (out / "manifest.json").write_text(json.dumps(files, indent=2) + "\n", encoding="utf-8")
    print(f"evidence and manifest.json kept in {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: full.py OUT_DIR")
    sys.exit(main(Path(sys.argv[1]).resolve()))
