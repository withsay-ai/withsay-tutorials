# Solution: Withdraw between iterations

Each change is one `--variant` of [lab.py](lab.py). Add it to the [lesson command](README.md).

## `reuse-context`

The harness sends the kept context again instead of reading the file.

```text
iteration 1 sent the fact: True
withheld between iterations: applied
  listed as never reached: context already sent to a model in a running session
next file read holds the fact: False | holds a placeholder: True
kept context holds the fact: True
iteration 2 input: scan finds the fact: True
verify: needs_attention; not tested: context:iteration-1; sightings: 1
```

The file is clean and the retained state is not. Only a harness that scans what it sends finds it.

## `write-back`

The model writes the fact back into the notes.

```text
iteration 1 sent the fact: True
withheld between iterations: applied
  listed as never reached: context already sent to a model in a running session
next file read holds the fact: False | holds a placeholder: True
kept context holds the fact: True
iteration 2 input: scan finds the fact: False
write to notes.md: refused
notes.md holds the fact: False
verify: needs_attention; not tested: context:iteration-1; sightings: 1
```

The model repeats the fact from iteration 1. The harness scans the write, and refuses it, so the file
stays clean.

## The check in code

The lab fails unless these hold:

```python
assert MARKER not in fresh and MARKER in context, "the file changed; what was already read did not"
assert bool(hits) == (VARIANT == "reuse-context")
assert MARKER not in notes.read_text()
assert checked.status != "not_observed", "an untested context is never counted as clean"
```
