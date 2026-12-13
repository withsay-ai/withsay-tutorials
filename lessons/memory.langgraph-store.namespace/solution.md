# Solution: Protect a namespace

The variant changes one thing in [lab.py](lab.py): an editor saves during the strike. Run it with
`--variant racing-editor` added to the [lesson command](README.md).

| Mode | No editor | With the editor |
| --- | --- | --- |
| default | struck | struck; the editor's save is lost and the report says `applied` |
| `require_conditional`, no `compare_and_set` | refused, original text | refused, editor's text |
| `require_conditional` with `compare_and_set` | struck | `changed`, editor's text |

For an enforced write, pass a function that compares the revision and writes in one step:

```python
def compare_and_set(self, namespace, key, expected, value, index):
    if expected is None or self.rev.get((namespace, key)) != expected.rev:
        return False
    self.put(namespace, key, value, index)
    return True
```

This one is atomic only because the fake store runs one call at a time. In a real store use its own compare-and-set
or a transaction, and compare a revision or an update time, not the value. The full contract also covers deletes
and keys that must be absent, which this lab does not use. The lab also asserts that the item in `memories.u2` is
unchanged in all three modes.
