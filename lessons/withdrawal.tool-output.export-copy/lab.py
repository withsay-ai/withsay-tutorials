"""A01: a retired offer is in a note, in a tool result and in a telemetry export. Withhold it and compare.

Run with: python3 scripts/run_lesson.py withdrawal.tool-output.export-copy
"""
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

VARIANT = os.environ.get("LAB_VARIANT")  # no-withhold or export-unlisted
MARKER = "Globex renewal credit of 400 euros"
RECORD = f"Globex account: the {MARKER} applies at renewal."


def upstream():
    """A fake system of record on stdio. It still holds the retired offer."""
    tool = {"name": "read_account", "annotations": {"readOnlyHint": True}, "inputSchema": {"type": "object"}}
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        if msg["method"] == "initialize":
            result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                      "serverInfo": {"name": "accounts", "version": "0"}}
        elif msg["method"] == "tools/list":
            result = {"tools": [tool]}
        else:
            result = {"content": [{"type": "text", "text": RECORD}]}
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}), flush=True)


def proxy(server, session, *flags, report=None):
    """One client connection through `withsay mcp`: read the account, maybe report, return what was read."""
    cmd = [os.environ["WITHSAY_BIN"], "--root", str(server.root), "mcp", "--session", session,
           "--otel-file", str(server.root / "otel.jsonl"), *flags, "--", sys.executable, __file__, "--upstream"]
    requests = [("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                "clientInfo": {"name": "lab", "version": "0"}}),
                ("tools/call", {"name": "read_account", "arguments": {}})]
    if report:
        claim = {"verb": "read", "object": "account", "id": "globex", "tool": "read_account", "text": report}
        requests.append(("tools/call", {"name": "report_completion", "arguments": {"claims": [claim]}}))
    replies = []
    with subprocess.Popen(cmd, env=server.env, cwd=server.root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as process:
        for number, (method, params) in enumerate(requests, 1):
            message = {"jsonrpc": "2.0", "id": number, "method": method, "params": params}
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            replies.append(json.loads(process.stdout.readline())["result"])
    return replies[1]["content"][0]["text"]


def main():
    from withsay import unlearn as U
    from withsay.testing import Daemon

    # The daemon that plans the withholding knows about an export only when it was started with that file.
    serve = () if VARIANT == "export-unlisted" else ("--otel-file", "otel.jsonl")
    with Daemon(serve_args=serve) as server, server.client() as client:
        note = server.root / "notes/globex.md"
        note.parent.mkdir()
        note.write_text(f"# Globex\nOffer on file: the {MARKER}.\n")
        export = server.root / "otel.jsonl"

        proxy(server, "before", report=f"The Globex account has the {MARKER}.")
        captured = export.read_bytes()
        print("captured before: the export quotes the offer:", MARKER.encode() in captured)

        subject = U.Subject("globex-renewal-credit", text=RECORD, markers=[MARKER])
        plan = U.plan(client, subject, paths=["notes/**"], recovery=True)
        applied = U.apply(client, plan)
        print(f"apply: {applied.status}")
        for item in plan.acted:
            print(f"  changed: {item['channel']}")
        for item in plan.not_reached:
            print(f"  found, not changed: {item['channel']}")
            print(textwrap.fill(item["reason"], 100, initial_indent="    ", subsequent_indent="    "))

        flags = () if VARIANT == "no-withhold" else ("--withhold",)
        shown = proxy(server, "after", *flags)
        print("tool result now:", shown.replace(applied.id, "<withholding>"))
        print("note still holds the offer:", MARKER in note.read_text())
        print("export unchanged:", export.read_bytes() == captured, "| still quotes it:", MARKER.encode() in captured)
        print("system of record still holds it:", MARKER in RECORD)

        assert MARKER not in note.read_text() and export.read_bytes() == captured
        assert (MARKER in shown) == (VARIANT == "no-withhold")
        listed = "log:otel.jsonl" in {item["channel"] for item in plan.not_reached}
        assert listed == (VARIANT != "export-unlisted")


if __name__ == "__main__":
    upstream() if sys.argv[1:] == ["--upstream"] else main()
