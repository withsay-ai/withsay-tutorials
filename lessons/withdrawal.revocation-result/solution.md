# Solution: Read a revocation result

The variant adds the export to `routes` in [run.sh](run.sh) and takes it out of `unobserved`:

```json
{"kind": "retrieval", "name": "file:nightly-export.csv", "queries": ["Acme"], "complete": true,
 "items": [{"id": "row-1", "text": "account,note Acme,Acme gets a 15% loyalty discount ..."}]}
```

The second check exits 2 with `leak_marker` CONTRADICTED on that route, although the store route is still
`not_observed`. One route with the text is enough for the whole result to say it was found.

The export route also reports `control_not_observed`: the export holds no shipping terms. That matters only when
a route does not hold the withdrawn text. A route with no control cannot report `not_observed`.

The variant changes what is checked, not what exists. The export held the sentence in both runs.
