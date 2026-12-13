# Solution: Add a retrieval route

## The control is missing

The `no-control` variant of [lab.py](lab.py) does not insert the shipping note. After the store is corrected:

```text
app:notes/tenant-001: incomplete (UNVERIFIABLE route_unproven, control control_not_observed)
```

An empty or broken search looks the same as a corrected one. Without a control found on the same route, the check
refuses to say `not observed`. A leak is still a leak without a control: the first check reports it.

## The search is cut

```sh
python3 scripts/run_lesson.py withdrawal.retrieval-route --variant page-limit
```

The page size is one row. A query fills its page, so the application sends `complete: false` and the rule is
`truncated`. The control is found and it still decides nothing about absence.

`complete` is your vouch. The lab computes it from whether any query filled its page. A search with a ranking
cut-off, a filter or a cursor needs its own rule, and Withsay cannot check that rule for you.

## The route cannot be reached

The lab names the route in `unobserved`, so every receipt says it was not tested. Catching the error and
dropping the route would leave no trace of it.
