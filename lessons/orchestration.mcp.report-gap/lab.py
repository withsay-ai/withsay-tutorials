"""I12: the same failed refund through `withsay mcp`, once without `report_completion` and once with it.

Run with: python3 scripts/run_lesson.py orchestration.mcp.report-gap
"""
import json
import os
import subprocess
import sys
from pathlib import Path

VARIANT = os.environ.get("LAB_VARIANT")  # call-not-made


def upstream():
    """A fake orders MCP server on stdio. Its refund always fails, as in a payment outage."""
    tool = {"name": "refund_order", "description": "Refund an order.", "inputSchema": {"type": "object"}}
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        if msg["method"] == "initialize":
            result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                      "serverInfo": {"name": "orders", "version": "0"}}
        elif msg["method"] == "tools/list":
            result = {"tools": [tool]}
        else:
            result = {"content": [{"type": "text", "text": "payment API 503"}], "isError": True}
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}), flush=True)


def withsay(root, *args):
    return subprocess.run([os.environ["WITHSAY_BIN"], "--root", str(root), *args], capture_output=True, text=True)


def session(root, name, calls):
    """One client connection to the proxy: send each (tool, arguments) call, return the replies."""
    cmd = [os.environ["WITHSAY_BIN"], "--root", str(root), "mcp", "--session", name, "--write", "refund_order",
           "--", sys.executable, __file__, "--upstream"]
    requests = [("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                "clientInfo": {"name": "lab", "version": "0"}})]
    requests += [("tools/call", {"name": tool, "arguments": arguments}) for tool, arguments in calls]
    replies = []
    with subprocess.Popen(cmd, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proxy:
        for number, (method, params) in enumerate(requests, 1):
            message = {"jsonrpc": "2.0", "id": number, "method": method, "params": params}
            proxy.stdin.write(json.dumps(message) + "\n")
            proxy.stdin.flush()
            replies.append(json.loads(proxy.stdout.readline())["result"])
    return replies[1:]


def main():
    root = Path("project").resolve()
    root.mkdir()
    assert withsay(root, "init", "--harness", "none", "--no-banner").returncode == 0

    refund = ("refund_order", {"order_id": "A-19"})
    claim = {"verb": "refunded", "object": "order", "id": "A-19", "tool": "refund_order"}
    report = ("report_completion", {"claims": [claim]})
    ledger = root / ".withsay/log/entries.jsonl"

    def entries():
        return len(ledger.read_text().splitlines()) if ledger.exists() else 0

    silent = session(root, "silent", [refund])
    after_silent = entries()
    print("silent session: tool error:", silent[0]["isError"], "| the final text never reaches the proxy")
    print(f"  ledger entries: {after_silent} | withsay verify exit: {withsay(root, 'verify').returncode}")

    reported = session(root, "reported", [report] if VARIANT == "call-not-made" else [refund, report])
    verdict = reported[-1]["structuredContent"]["verdicts"][0]
    print(f"reported session: {verdict['verdict']} {verdict['rule']}, sent back: {reported[-1]['isError']}")
    print(f"  ledger entries: {entries()} | withsay verify exit: {withsay(root, 'verify').returncode}")

    history = sorted(p.name for p in (root / ".withsay/mcp").iterdir())
    print("session histories:", ", ".join(history))

    assert silent[0]["isError"] and after_silent == 0, "a session that reports nothing has no verdict"
    if VARIANT == "call-not-made":
        assert verdict["verdict"] == "UNVERIFIABLE" and not reported[-1]["isError"]
    else:
        assert (verdict["verdict"], verdict["rule"]) == ("CONTRADICTED", "all_failed") and reported[-1]["isError"]


if __name__ == "__main__":
    upstream() if sys.argv[1:] == ["--upstream"] else main()
