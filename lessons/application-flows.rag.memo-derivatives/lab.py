"""A10: withdraw a pricing memo, then check everything that was built from it.

The lineage in DERIVED is the app's own record. Withsay does not discover it: the plan finds text by the marker you
give and files you declare.
Run with: python3 scripts/run_lesson.py application-flows.rag.memo-derivatives
"""
import os

from withsay.revocation import Control, Source, retrieval_route
from withsay.testing import Daemon
from withsay.unlearn import Subject, apply, plan, verify

VARIANT = os.environ.get("LAB_VARIANT")  # declare-the-paraphrase or cache-given

MARKER = "15% loyalty discount for Globex"
HOURS = "Support is open 9am to 5pm on weekdays."
SAYS_IT = (MARKER, "fifteen percent")  # how the lab's own reading recognizes the retired discount
CACHE = "cache/answers.txt"
DERIVED = {  # everything the pipeline built from the memo, the memo first
    "memo.md": f"# Pricing memo\nGlobex renewals get the {MARKER}.\n",
    "chunks/c1.txt": f"Globex renewals get the {MARKER}.\n",
    "chunks/c2.txt": "Customers renewing from Globex pay fifteen percent less.\n",
    "summary.md": "Renewal summary: Globex gets fifteen percent off.\n",
    CACHE: f"Q: Globex price?\nA: There is a {MARKER}.\nQ: Support hours?\nA: {HOURS}\n",
}

with Daemon() as daemon, daemon.client() as client:
    for name, text in {**DERIVED, "chunks/faq.txt": HOURS + "\n"}.items():
        (daemon.root / name).parent.mkdir(exist_ok=True)
        (daemon.root / name).write_text(text)

    def read(name):
        return (daemon.root / name).read_text()

    declared = ["summary.md"] + (["chunks/c2.txt"] if VARIANT == "declare-the-paraphrase" else [])
    paths = ["memo.md", "chunks/*.txt"] + (["cache/*.txt"] if VARIANT == "cache-given" else [])
    subject = Subject("pricing-memo", text=DERIVED["memo.md"], markers=[MARKER], derived=declared)
    planned = plan(client, subject, paths=paths)
    applied = apply(client, planned)

    found_by = {o["locator"]: o["found_by"] for o in planned.acted}
    left = []
    for name in DERIVED:
        states = any(word in read(name) for word in SAYS_IT)
        left += [name] if states else []
        print(f"{name}: found by {found_by.get(name, 'nothing')} | still states the discount: {states}")

    def retrieve(_question):  # what the retriever hands the model
        return [(n, read(n)) for n in ("chunks/c1.txt", "chunks/c2.txt", "chunks/faq.txt", "summary.md")]

    print("current question, support hours retrieved:", any(HOURS in text for _, text in retrieve("hours")))
    asked = dict(id=lambda r: r[0], text=lambda r: r[1], complete=True)
    route = retrieval_route("rag:retrieve", retrieve, ["Globex price", "hours"], **asked)
    cache = retrieval_route("rag:cache", lambda _q: [(CACHE, read(CACHE))], ["Globex price"], **asked)
    control = Control(Source("support-faq", text=HOURS), ["Support is open 9am to 5pm"])
    listed = verify(client, applied.id, routes=[route], control=control, unobserved=["rag:cache"])
    print(f"verify retrieval, cache named as not tested: {listed.routes[0]['rule']}, status {listed.status}")
    given = verify(client, applied.id, routes=[route, cache], control=control)
    print(f"verify retrieval and cache: {', '.join(r['rule'] for r in given.routes)}, status {given.status}")

    assert any(HOURS in text for _, text in retrieve("hours"))
    assert ("chunks/c2.txt" in left) == (VARIANT != "declare-the-paraphrase"), "no marker, no declaration: not found"
    assert (CACHE in left) == (VARIANT != "cache-given")
