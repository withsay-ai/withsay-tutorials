# Solution: Check a ledger somewhere else

The variant in [run.sh](run.sh) keeps the first checkpoint record and the entries it covers, and drops the rest.
What is left is exactly what the producer's log looked like a moment earlier.

| Check | Full copy | Short copy |
| --- | --- | --- |
| Second reader: signatures and inclusion | `holds` | `holds` |
| Head of the copy against the anchored head | same size and root | 2 entries against 4 |
| `withsay verify --against git-remote` | exit 0 | exit 4, truncated after anchoring |

The second reader cannot know about entries it was never given. Only something kept outside the sender's hands, here
the checkpoint on a remote, shows that the copy is short. So an independent check needs three things that do not come
with the log: the public key, a reference head, and knowledge of how old that head is.

In this lab the remote is a local bare repository. It stands for one that the producer cannot rewrite.

To confirm it in code, the lab runs `verify --against git-remote` and requires exit 4 for the short copy.
