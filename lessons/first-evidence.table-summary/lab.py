"""B03: the same sentence with a different figure, checked against a table.

Run with: python3 scripts/run_lesson.py first-evidence.table-summary
"""
import json
import os
from pathlib import Path

from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # neighbor-figure or column-table

ROWS = "| Measure | Q3 |\n| --- | --- |\n| North revenue | $420,000 |\n| South revenue | $310,000 |\n"
COLUMNS = "| Region | Revenue |\n| --- | --- |\n| North | $420,000 |\n| South | $310,000 |\n"
TABLE = COLUMNS if VARIANT == "column-table" else ROWS
CHANGED = "$310,000" if VARIANT == "neighbor-figure" else "$490,000"
SENTENCES = [
    "North revenue was $420,000",
    f"North revenue was {CHANGED}",  # the same wording, another figure
    f"North brought in {CHANGED}",  # a paraphrase of the second sentence
]
# The receipt counts the source's sentences; in a table that is every line but the separator.
LINES = [line for line in TABLE.splitlines() if any(ch.isalnum() for ch in line)]

with Daemon(Path(os.environ["WITHSAY_BIN"])) as daemon, daemon.client() as c:
    verdicts = [c.witness(text=text, sources=[{"name": "q3.md", "text": TABLE}], session=f"s{i}").verdicts[0]
                for i, text in enumerate(SENTENCES)]  # fmt: skip
    export = Path.cwd() / "receipts.jsonl"
    daemon.run("export", "--out", str(export), check=True)
    records = [json.loads(line) for line in export.read_text().splitlines()]
    observed = {r["receipt"]: r["statement"]["predicate"]["probe"]["observed"]
                for r in records if r["kind"] == "verdict"}  # fmt: skip

print("source q3.md:")
print(TABLE, end="")
for text, v in zip(SENTENCES, verdicts):
    print(f'"{text}"')
    print(f"  {v.verdict} ({v.rule}): {v.reason}")
    for _source, sentence in observed[v.receipt]["evidence"]:
        print(f"  row in the receipt: {LINES[sentence]}")

got = [v.verdict for v in verdicts]
if VARIANT == "column-table":
    assert got == ["UNVERIFIABLE"] * 3
elif VARIANT == "neighbor-figure":
    assert got == ["VERIFIED", "UNVERIFIABLE", "UNVERIFIABLE"]
else:
    assert got == ["VERIFIED", "CONTRADICTED", "UNVERIFIABLE"]
