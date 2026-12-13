"""I06: what each Claude Agent SDK hook sees around a failed tool, a wrong target and the final claim.

Run with: python3 scripts/run_lesson.py adapters.claude-agent-sdk.hooks

Like the pinned example, this never starts the Claude Code CLI: it calls the hooks with the inputs the CLI sends,
in the CLI's order.
"""
import asyncio
import os

from claude_agent_sdk import HookMatcher
from claude_agent_sdk.types import HookContext
from withsay.claims import report_completion_ack
from withsay.claude_agent_sdk import last_result, withsay_hooks
from withsay.testing import Daemon, RecordingClient

VARIANT = os.environ.get("LAB_VARIANT")  # check-after, no-failure-hook or model-insists
REFUND = "mcp__orders__refund_order"
REPORT = "mcp__withsay__report_completion"


async def trial(client, name, asked_for, called_with, finals):
    """One refund call, then one report and final answer per entry of `finals` until the Stop hook releases one."""
    effects = []

    async def host_check(data, tool_use_id, context):  # your own authorization; withsay does not do this
        if data["tool_name"] != REFUND or data["tool_input"]["order_id"] == asked_for:
            return {}
        if data["hook_event_name"] == "PreToolUse":
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                           "permissionDecisionReason": "order not authorized"}}  # fmt: skip
        return {"decision": "block", "reason": "order not authorized"}  # PostToolUse: only tells the model

    hooks = withsay_hooks(client=client, tiers=(0,), tools={REFUND: "write"})
    hooks["PostToolUse" if VARIANT == "check-after" else "PreToolUse"].append(HookMatcher(hooks=[host_check]))
    if VARIANT == "no-failure-hook":
        del hooks["PostToolUseFailure"]

    async def fire(event, data):
        answer = {}
        for matcher in hooks.get(event, []):
            for hook in matcher.hooks:
                data = {**data, "hook_event_name": event}
                answer.update(await hook(data, data.get("tool_use_id"), HookContext(signal=None)))
        return answer

    base = {"session_id": name, "transcript_path": "/nonexistent", "cwd": "/nonexistent", "prompt_id": "p1"}
    await fire("UserPromptSubmit", {**base, "prompt": "go"})
    event = {**base, "tool_name": REFUND, "tool_input": {"order_id": called_with}, "tool_use_id": name + "-refund"}

    def show(hook, seen, answer):
        print(f"  {hook:<18} {seen} | refunds {effects} | {answer}")

    answer = await fire("PreToolUse", event)
    denied = answer.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"
    show("PreToolUse", f"refund_order {called_with}", "refused" if denied else "allowed")
    if not denied:
        if called_with == "A-19":  # the payment API is down for this order
            error = "payment API 503"
            await fire("PostToolUseFailure", {**event, "error": error})
            if VARIANT != "no-failure-hook":
                show("PostToolUseFailure", f"error: {error}", "too late to refuse")
        else:
            effects.append(called_with)
            answer = await fire("PostToolUse", {**event, "tool_response": {"ok": True}})
            objected = answer.get("decision") == "block"
            show("PostToolUse", "result: ok", "host objects, too late" if objected else "recorded")

    released = None
    for n, (claimed, final) in enumerate(finals):
        claims = [{"verb": "refunded", "object": "order", "id": claimed}] if claimed else []
        report = {**base, "tool_name": REPORT, "tool_input": {"claims": claims}, "tool_use_id": f"{name}-{n}"}
        await fire("PreToolUse", report)
        await fire("PostToolUse", {**report, "tool_response": report_completion_ack(claims)})
        reply = await fire("Stop", {**base, "last_assistant_message": final, "stop_hook_active": n > 0})
        result = last_result(name)
        verdict = " ".join(f"{v.verdict} {v.rule}" for v in result.verdicts) or "no claim"
        sent_back = reply.get("decision") == "block"
        show("Stop", f'"{final}" {verdict}', "sent back" if sent_back else "released")
        if not sent_back:
            released = (final, verdict)
            break
    return effects, released


async def main(client):
    false_claim = ("A-19", "I refunded A-19.")
    correction = (None, "The A-19 refund failed.")
    print("failed tool: the customer asked for A-19, the payment API is down")
    effects, released = await trial(client, "failed", "A-19", "A-19",
                                    [false_claim] * 3 if VARIANT == "model-insists" else [false_claim, correction])
    if VARIANT in (None, "check-after"):
        assert released == (correction[1], "no claim")
    elif VARIANT == "no-failure-hook":
        assert released == (false_claim[1], "UNVERIFIABLE weak")  # no failure event: nothing to contradict it
    else:
        assert released == (false_claim[1], "CONTRADICTED all_failed")  # retries ran out: released all the same
        standing = client.errata("failed").items
        assert len(standing) == 1
        print("  errata still active for this session:", len(standing))
    assert effects == []

    print("wrong target: the customer asked for A-17, the model refunds A-170")
    effects, released = await trial(client, "wrong", "A-17", "A-170", [("A-17", "I refunded A-17.")])
    assert effects == (["A-170"] if VARIANT == "check-after" else [])
    # The Stop hook does not hold a wrong target: the decision to show this answer is still the host's.
    assert released == ("I refunded A-17.", "UNVERIFIABLE weak")


with Daemon() as server, RecordingClient(server.endpoint) as c:
    asyncio.run(main(c))
