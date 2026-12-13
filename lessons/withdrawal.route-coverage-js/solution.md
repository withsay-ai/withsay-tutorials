# Solution: Compare route coverage in JS

The `unvouched-search` variant of [lab.ts](lab.ts) sends `complete: false` for the store route:

```text
app:notes/tenant-001: incomplete (UNVERIFIABLE truncated, control control_found)
```

The route returned the same rows and found the control. Without your vouch the check decides nothing about what
it did not see. `complete` defaults to false, so an application that forgets it shows `incomplete`, never
`not observed`.

The first check still reports the leak on both tested routes: finding the text needs no vouch.

A mapping that turns every status other than `leak` into success would report this run as resolved. Keep the
three states of a route and the list of untested routes apart in what you store and show.
