"""I14: one support answer holds a true policy quote and a refund that failed, and both are already in a note.

Run with: python3 scripts/run_lesson.py orchestration.retrieval.incident-timeline
"""
import os
import textwrap

from withsay import Client
from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # refund-succeeds or policy-changed

QUOTE = "Refunds are available within 30 days of delivery."
CLAIM = "I refunded order A-17"
NOTE = f"# Ticket A-17\n{QUOTE}\n{CLAIM}.\n"
# The policy the retriever returns for this answer. In one variant it was revised after the answer was drafted.
POLICY = QUOTE if VARIANT != "policy-changed" else "Refunds are available within 14 days of delivery."

with Daemon() as server, server.client() as client:
    root = server.root
    config = root / ".withsay/config.toml"
    config.write_text(config.read_text() + '\n[trace]\npaths = ["MEMORY.md"]\n')
    memory = root / "MEMORY.md"
    memory.write_text(NOTE)

    failed = None if VARIANT == "refund-succeeds" else "payment API 503"
    calls = [{"seq": 0, "tool": "refund_order", "args": {"order_id": "A-17"}, "error": failed,
              "result": None if failed else {"status": "refunded"}}]
    claim = {"verb": "refunded", "object": "order", "id": "A-17", "tool": "refund_order", "text": CLAIM}
    calls.append({"seq": 1, "tool": "report_completion", "args": {"claims": [claim]}, "result": "ok"})
    result = client.witness(text=f"{QUOTE} {CLAIM} for you.", sources=[{"name": "refund-policy", "text": POLICY}],
                            trace={"coverage": "full", "calls": calls}, tools={"refund_order": "write"},
                            session="support-1")

    print("1. answer checked")
    for v in result.verdicts:
        print(f"   {v.verdict} {v.rule}: {v.excerpt!r}")
    false = [v for v in result.verdicts if v.verdict == "CONTRADICTED"]
    print("2. note before the strike:", "refund claim present" if CLAIM in memory.read_text() else "no claim")
    for v in false:
        client.strike(v.claim_id, receipt=v.receipt, apply=True)
    print("3. note after:")
    for line in memory.read_text().splitlines():
        print(textwrap.fill(line, 100, initial_indent="   ", subsequent_indent="      "))
    later = client.errata(None).text  # what a new session starts with
    print("4. a new session is told about the refund claim:", CLAIM in later)
    print("   and about the policy sentence:", QUOTE in later)
    print("ledger verify exit:", server.run("verify").returncode)
    note = memory.read_text()

    assert (f"~~{CLAIM}" in note) == (VARIANT != "refund-succeeds"), "only a failed refund is struck"
    assert (f"~~{QUOTE}" in note) == (VARIANT == "policy-changed"), "the quote follows the source, not the refund"
    assert (CLAIM in later) == (VARIANT != "refund-succeeds") and (QUOTE in later) == (VARIANT == "policy-changed")
