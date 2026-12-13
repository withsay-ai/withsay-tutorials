"""I23: a retired claim leaves the files; which inputs of the next turn are refreshed, and which were already there?

The Claude Code CLI is not run. The lab keeps each session's context as a list, loads CLAUDE.md into it when the
session starts, and calls the adapter's hooks with the events the CLI would send.
Run with: python3 scripts/run_lesson.py application-flows.claude.retained-context
"""
import asyncio
import json
import os
import re
from pathlib import Path

from withsay import unlearn as U
from withsay.claude_agent_sdk import withsay_hooks
from withsay.testing import Daemon

VARIANT = os.environ.get("LAB_VARIANT")  # edit-by-hand or third-turn

MARKER = "15% loyalty discount for Globex"
CLAIM = f"Standing terms: {MARKER}."
HOURS = "Support is open 9am to 5pm on weekdays."


async def main(daemon, client):
    instructions, notes = daemon.root / "CLAUDE.md", daemon.root / "notes.md"
    instructions.write_text(f"{CLAIM}\n{HOURS}\n")
    notes.write_text(f"Agreed in March. {CLAIM}\n")
    hooks = withsay_hooks(client=client, tiers=(0,))

    async def fire(event, session, **data):
        data.update(session_id=session, hook_event_name=event, transcript_path="/nonexistent", cwd="/nonexistent")
        out = {}
        for matcher in hooks[event]:
            for callback in matcher.hooks:
                out.update(await callback(data, None, {"signal": None}))
        return out

    async def submit(session, turn):
        out = await fire("UserPromptSubmit", session, prompt="What are Globex's terms?", prompt_id=turn)
        return out.get("hookSpecificOutput", {}).get("additionalContext", "")

    # Turn 1: the session loads CLAUDE.md and reads the notes.
    live = {"instructions": instructions.read_text(), "notes": notes.read_text()}
    await submit("live", "t1")
    transcript = Path(daemon.env["CLAUDE_CONFIG_DIR"], "projects", re.sub(r"[^A-Za-z0-9]", "-", str(daemon.root.resolve())))
    transcript.mkdir(parents=True)
    (transcript / "live.jsonl").write_text(
        json.dumps({"type": "user", "message": {"role": "user", "content": CLAIM}}) + "\n")

    if VARIANT == "edit-by-hand":
        instructions.write_text(HOURS + "\n")
        notes.write_text("Agreed in March.\n")
    else:
        plan = U.plan(client, U.Subject("globex-pricing", text=CLAIM, markers=[MARKER]), paths=["notes.md"])
        U.apply(client, plan)
        print("plan withholds on:", ", ".join(sorted(a["channel"] for a in plan.acted)))
        print("plan lists as not reached:", ", ".join(n["channel"] for n in plan.not_reached))

    # Turn 2, same session: what is new, and what was already there?
    notice = await submit("live", "t2")
    reread = notes.read_text()
    stop = await fire("Stop", "live", prompt_id="t2", stop_hook_active=False, last_assistant_message=CLAIM)
    print("live: CLAUDE.md loaded at session start holds the claim:", MARKER in live["instructions"])
    print("live: notes read in the first turn hold the claim:", MARKER in live["notes"])
    print("live: the hook added a notice to this turn:", bool(notice))
    print("live: notes read again in this turn hold the claim:", MARKER in reread)
    print("live: an answer from the old context is sent back:", stop.get("decision") == "block")

    if VARIANT == "third-turn":
        print("live: the hook added the notice again on the third turn:", bool(await submit("live", "t3")))

    fresh = instructions.read_text()
    await submit("fresh", "t1")
    print("new: CLAUDE.md holds the claim:", MARKER in fresh, "| support hours:", HOURS in fresh)
    assert MARKER in live["instructions"] + live["notes"], "no hook rewrites what the session already holds"
    assert MARKER not in reread + fresh and HOURS in fresh


with Daemon() as server, server.client() as c:
    asyncio.run(main(server, c))
