# Solution: Review instructions and memory

Each variant changes one thing in [lab.py](lab.py). Run it with `--variant NAME` added to the
[lesson command](README.md).

| Input of the second turn | Refreshed or already present | Holds the claim |
| --- | --- | --- |
| `CLAUDE.md` loaded at session start | already present | yes |
| notes read in the first turn | already present | yes |
| the notice from `UserPromptSubmit` | added this turn | see the variants |
| notes read again | refreshed | no |

| Variant | Change | Notice added | Old answer sent back |
| --- | --- | --- | --- |
| none | a withholding | on the second turn | yes |
| `edit-by-hand` | the files are edited, nothing is declared | no | no |
| `third-turn` | one more turn after the second | not repeated on the third turn | yes, on the second |

The notice is not repeated on the third turn. The adapter's module notes say it is added again after a compaction, on
the next tool result; this lab does not test that.

This adapter refuses `withhold_context=True`: no hook of this SDK can rewrite what a session holds. The nearest
alternative is a new session. An adapter that rewrites the request before each model call is in the Google ADK lesson.

The transcript of the live session is listed as not reached. Resuming the session loads it again.
