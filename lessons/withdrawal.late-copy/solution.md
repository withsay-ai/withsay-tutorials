# Solution: Find a stale source across agents

## The copy is paraphrased

The `paraphrased-copy` variant of [lab.py](lab.py) changes only the desk note.

```text
checked langgraph:desk: not_observed, control control_found
round two: the plan finds nothing to act on
desk note now: Enterprise clients renewing get eighteen percent off.
```

The control is found, so the route works. The check compares markers and tags, and this copy has neither. The
record looks the same as a store that never held the claim, while the store still states it.

To catch it you need something else: a source version tag written when the note was made, more markers for the
wordings you expect, or a person who reads the store.

## Round two is not run

```sh
python3 scripts/run_lesson.py withdrawal.late-copy --variant skip-round-two
```

The last check of the desk stays `leak_marker`. The first withholding is complete for its two destinations and
says nothing about the third.
