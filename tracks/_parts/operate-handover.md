## Review question: operating and extending

Lessons: [Check a ledger somewhere else](../../lessons/operate.independent-verification/README.md),
[Hand a ledger to a new operator](../../lessons/operate.handover/README.md),
[Read a bench smoke scorecard](../../lessons/operate.bench/README.md) and
[Write an adapter for your own store](../../lessons/application-flows.custom-adapter/README.md).

A colleague sends you a copy of a log, its public key in the same archive, and says "it verifies, the hold is applied
and the bench passed". Name what you would ask for before you repeat any of the three.

<details><summary>A complete answer names</summary>

- **It verifies:** the key by another route, and a head kept outside the sender's hands. A short log still verifies.
- **The hold is applied:** what the store holds now. `applied` is what the adapter reported, and a lost reply can leave
  `partly_applied` over a store that has changed.
- **The bench passed:** which profile, which gates with their denominators, and the manifest. Smoke is three claims
  and one file.

</details>
