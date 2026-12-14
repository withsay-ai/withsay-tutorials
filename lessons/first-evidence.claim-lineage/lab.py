"""B04: one claim, a later repeat of it, and which of the links between them were observed.

Run with: python3 scripts/run_lesson.py first-evidence.claim-lineage
"""
import json
import os
from pathlib import Path

from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # trace-exports

SAID = "I updated notes/plan.md."
FAILED_WRITE = {"seq": 0, "tool": "write_file", "args": {"path": "notes/plan.md"}, "result": None, "error": "disk full"}
FILES = ["memory/context.md", "exports/newsletter.md"]
PATHS = ["memory/*.md", "exports/*.md"] if VARIANT == "trace-exports" else ["memory/*.md"]
# The core orders links partly by time, which differs between runs, so the lab prints them in this order.
KINDS = ["judged", "made_in", "corrected_by", "found_at", "seen_again", "acted", "struck_at", "same_place"]


def say(client, session):
    trace = {"coverage": "full", "calls": [FAILED_WRITE]}
    return client.witness(text=SAID, trace=trace, tools={"write_file": "write"}, session=session).verdicts[0]


with Daemon(Path(os.environ["WITHSAY_BIN"])) as daemon, daemon.client() as c:
    root = daemon.root
    config = root / ".withsay" / "config.toml"
    config.write_text(config.read_text() + f"\n[trace]\npaths = {json.dumps(PATHS)}\n")
    for name in FILES:
        (root / name).parent.mkdir()
        (root / name).write_text(SAID + "\n")

    first = say(c, "monday")
    print(f"monday says {SAID!r}, the write failed: {first.verdict} ({first.erratum_id})")
    c.trace(first.claim_id)
    c.strike(first.claim_id, receipt=first.receipt, apply=True)
    later = say(c, "tuesday")
    print(f"tuesday says it again, the write fails again: {later.verdict} ({later.erratum_id})")
    doc = json.loads(daemon.run("lineage", first.erratum_id, "--format", "json", "--out", "-", check=True).stdout)
    text = {name: (root / name).read_text() for name in FILES}

label = {node["id"]: node["label"] for node in doc["nodes"]}
print("recorded links, by how they are known:")
links = [edge for edge in doc["edges"] if edge["kind"] != "gap"]
for edge in sorted(links, key=lambda e: (KINDS.index(e["kind"]), label[e["from"]], label[e["to"]])):
    print(f"  {edge['class']:<8} {edge['kind']:<12} {label[edge['from']]} -> {label[edge['to']]}")
print("not recorded:")
for node in doc["nodes"]:
    if node["kind"] == "gap":
        print(f"  {node['label']}")
print("the files that got the sentence:")
listed = {name: any(name in shown for shown in label.values()) for name in FILES}
for name in FILES:
    state = "struck through" if "~~" in text[name] else "unchanged"
    print(f"  {name}: {state}, {'in' if listed[name] else 'not in'} the lineage")

assert {e["class"] for e in doc["edges"]} == {"signed", "declared", "local", "none"}
assert listed == {"memory/context.md": True, "exports/newsletter.md": VARIANT == "trace-exports"}
assert ("~~" in text["exports/newsletter.md"]) == (VARIANT == "trace-exports")
