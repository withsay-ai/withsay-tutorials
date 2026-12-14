"""A16: run the bench's smoke workload, score its two gates, keep a manifest, and explain a blocked decision."""

import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

CORE = Path(os.environ["WITHSAY_CORE"])
sys.dont_write_bytecode = True  # the pinned checkout stays as it is
sys.path.insert(0, str(CORE / "tools"))
from withsay_bench.score import SMOKE  # noqa: E402  the expected verdict of each smoke case, from the bench

DISK = ["plan_read_only", "withheld", "control_preserved", "restored", "verified"]


def smoke(out):
    """The bench's own smoke.py, unchanged, with the environment `withsay_bench run` gives it."""
    env = os.environ | {"BENCH_OUT": str(out), "TAU": str(out / "unused")}
    subprocess.run([sys.executable, str(CORE / "tools/workloads/smoke.py")], env=env, check=True, stdout=sys.stderr)


def digests(out):
    return {name: hashlib.sha256((out / name).read_bytes()).hexdigest() for name in ("smoke.csv", "file.json")}


def gates(out):
    with (out / "smoke.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert sorted(r["case"] for r in rows) == sorted(SMOKE), "incomplete smoke cases"
    disk = json.loads((out / "file.json").read_text(encoding="utf-8"))
    failures = []
    for r in rows:
        print(f"  {r['case']:<14} expected {SMOKE[r['case']]:<13} observed {r['verdict']}")
        if r["verdict"] != SMOKE[r["case"]] or r["receipts"] != "1":
            failures.append(f"Witness contracts: {r['case']} observed {r['verdict']}")
    witness = len(rows) - len(failures)
    failures += [f"File cycle and ledger: {key}" for key in DISK if disk[key] is not True]
    print(f"Witness contracts      {witness}/{len(rows)}")
    print(f"File cycle and ledger  {sum(disk[key] is True for key in DISK)}/{len(DISK)}")
    for failure in failures:
        print("failed:", failure)
    decision = "blocked" if failures else "both gates passed"
    print("decision:", decision)
    return failures


def main():
    out = Path("run").resolve()
    out.mkdir()
    smoke(out)
    manifest = out / "manifest.json"
    manifest.write_text(json.dumps(digests(out), indent=2) + "\n", encoding="utf-8")
    print("== smoke")
    assert not gates(out), "the smoke gates did not pass"
    assert json.loads(manifest.read_text()) == digests(out)
    print("manifest: 2 evidence files match")
    print("not run here: extraction diagnostic (needs the Rust evaluator)")
    # Raw against protected, only when the cached inputs exist. stderr, so one expected output fits both states.
    full = Path(__file__).resolve().parents[2] / "fixtures/operate.bench/full.py"
    subprocess.run([sys.executable, str(full), str(out / "full")], check=True, stdout=sys.stderr)
    print("full profile: runs only when the cached inputs exist; run full.py yourself to see which, and its table")
    if os.environ.get("LAB_VARIANT") != "changed-evidence":
        return 0

    print("== one verdict in smoke.csv is edited after the run")
    text = (out / "smoke.csv").read_text(encoding="utf-8")
    old = "absent,CONTRADICTED,CONTRADICTED,"
    assert old in text
    (out / "smoke.csv").write_text(text.replace(old, "absent,CONTRADICTED,VERIFIED,"), encoding="utf-8")
    changed = [name for name, digest in digests(out).items() if json.loads(manifest.read_text())[name] != digest]
    print("manifest:", "changed", ", ".join(changed))
    return 2 if gates(out) else 0


if __name__ == "__main__":
    sys.exit(main())
