## Hooks, probes and recovery

A learner who finishes these lessons can say what an install would change, what a probe did and did not observe, and
what is really in a store after a recovery step.

| Lesson | Level | What it adds |
| --- | --- | --- |
| [Preview a hook install][b07] | beginner | files changed, before they change |
| [Check claims against observed state][i25] | intermediate | probes and their limits |
| [Tell a stale fact from a false one][i26] | intermediate | re-probing, errata |
| [Recover after a lost reply][a13] | advanced | unknown outcomes, overlapping holds |

## Review question

Take one green status from a lesson and name the stored value or the observation behind it: what was read, when, and
what would still be unchecked if the status were wrong. A complete answer for the lost reply is: the record says
`unknown`, the store holds the placeholder, and the `applied` that `reconcile` then records rests on reading it.

[b07]: ../../lessons/operate.hooks.preview/README.md
[i25]: ../../lessons/operate.probes.observed-state/README.md
[i26]: ../../lessons/operate.probes.stale-fact/README.md
[a13]: ../../lessons/withdrawal.recovery.lost-reply-and-overlap/README.md
