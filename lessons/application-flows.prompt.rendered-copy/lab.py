"""I21: the template loses a retired clause; a prompt rendered before that still holds it.

Run with: python3 scripts/run_lesson.py application-flows.prompt.rendered-copy
"""
import os

from withsay.revocation import Control, Source, retrieval_route
from withsay.testing import Daemon
from withsay.unlearn import Subject, apply, plan, scan, verify

VARIANT = os.environ.get("LAB_VARIANT")  # edit-only or saved-copy-given

MARKER = "15% loyalty discount for Globex"
CLAUSE = f"Apply the {MARKER} until the price book changes."
HOURS = "Support is open 9am to 5pm on weekdays."

with Daemon() as daemon, daemon.client() as client:
    template = daemon.root / "prompts/system.md"
    saved = daemon.root / "outbox/job-1.md"
    template.parent.mkdir()
    saved.parent.mkdir()
    template.write_text(f"You quote renewals.\n- {CLAUSE}\n- {HOURS}\n")

    def render():
        return template.read_text() + "\nQ: Quote the Globex renewal.\n"

    queued = render()  # rendered before the change and held by a job
    saved.write_text(queued)  # the job also saves it to disk

    if VARIANT == "edit-only":
        template.write_text(template.read_text().replace(CLAUSE, "Quote list price."))
    else:
        paths = ["prompts/*.md"] + (["outbox/*.md"] if VARIANT == "saved-copy-given" else [])
        applied = apply(client, plan(client, Subject("globex-pricing", text=CLAUSE, markers=[MARKER]), paths=paths))

    fresh = render()
    flagged = bool(scan(client, [queued], record=False))
    print("next render holds the clause:", MARKER in fresh, "| support hours:", HOURS in fresh)
    print("prompt held in memory holds the clause:", MARKER in queued)
    print("saved prompt file holds the clause:", MARKER in saved.read_text())
    print("guard flags the prompt held in memory:", flagged)
    assert MARKER not in fresh and HOURS in fresh, "the change must reach the next render and keep the control"
    assert MARKER in queued, "a string that was already rendered cannot be recalled"
    assert flagged == (VARIANT != "edit-only")

    if VARIANT != "edit-only":
        route = lambda name, path: retrieval_route(  # noqa: E731
            name, lambda _q: [(name, path.read_text())], ["pricing"], id=lambda r: r[0], text=lambda r: r[1],
            complete=True)
        control = Control(Source("support-hours", text=HOURS), ["Support is open 9am to 5pm"])
        result = verify(client, applied.id, control=control,
                        routes=[route("next-render", template), route("saved-prompt", saved)])
        for r in result.routes:
            print(f"verify {r['name']}: {r['rule']}, control {r['control']['rule']}")
        print("status:", result.status)
        # not_observed speaks for the two routes given, not for the string the job still holds in memory.
        assert result.status == ("not_observed" if VARIANT else "found")
