# Solution: Read a bench smoke scorecard

The variant in [lab.py](lab.py) changes one cell of `smoke.csv` after the digests were recorded.

| Check | What it compares | After the edit |
| --- | --- | --- |
| Manifest | the bytes of each evidence file with the recorded digest | `smoke.csv` changed |
| Witness contracts | each observed verdict with the expected one | 2 of 3 |

The digest says the file is not the one the run wrote. The gate says what the new content would mean. Neither is
enough alone: someone who can edit the evidence can also write a new manifest, so a manifest you want to rely on has
to be kept, or its digest recorded, somewhere the editor cannot reach. The bench's `verify` takes such a digest with
`--sha256`.

To explain a blocked decision, name the gate, the case and what was observed, with the denominator:
`Witness contracts 2/3: absent observed VERIFIED`. One failed required check blocks; the others passing does not
offset it.

To confirm it in code, the lab exits 2 when a gate fails.
