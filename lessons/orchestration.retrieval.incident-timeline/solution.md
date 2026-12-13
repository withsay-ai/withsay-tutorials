# Solution: Build a support incident timeline

Each change is one `--variant` of [lab.py](lab.py). Add it to the [lesson command](README.md).

## `refund-succeeds`

The refund call succeeds.

```text
1. answer checked
   VERIFIED matched: 'I refunded order A-17'
   VERIFIED found: 'Refunds are available within 30 days of delivery.'
2. note before the strike: refund claim present
3. note after:
   # Ticket A-17
   Refunds are available within 30 days of delivery.
   I refunded order A-17.
4. a new session is told about the refund claim: False
   and about the policy sentence: False
ledger verify exit: 0
```

The action has its evidence now. The quote's verdict does not change, because its input did not.

## `policy-changed`

The supplied policy gives 14 days instead of 30.

```text
1. answer checked
   CONTRADICTED all_failed: 'I refunded order A-17'
   CONTRADICTED conflict: 'Refunds are available within 30 days of delivery.'
2. note before the strike: refund claim present
3. note after:
   # Ticket A-17
   ~~Refunds are available within 30 days of delivery.~~ [ERRATUM E-0002: the supplied source
      refund-policy gives 14, not 30; receipt sha256:<hash>…]
   ~~I refunded order A-17.~~ [ERRATUM E-0001: refund_order returned an error: "payment API 503";
      receipt sha256:<hash>…]
4. a new session is told about the refund claim: True
   and about the policy sentence: True
ledger verify exit: 0
```

The document and the action fail separately: the quote is `CONTRADICTED conflict` and the refund
is still `CONTRADICTED all_failed`. Both lines are struck.

## The check in code

The lab fails unless these hold:

```python
assert (f"~~{CLAIM}" in note) == (VARIANT != "refund-succeeds"), "only a failed refund is struck"
assert (f"~~{QUOTE}" in note) == (VARIANT == "policy-changed"), "the quote follows the source, not the refund"
assert (CLAIM in later) == (VARIANT != "refund-succeeds") and (QUOTE in later) == (VARIANT == "policy-changed")
```
