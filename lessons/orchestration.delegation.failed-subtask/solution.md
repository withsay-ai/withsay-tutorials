# Solution: Trace a delegated task

Each change is one `--variant` of [lab.py](lab.py). Add it to the [lesson command](README.md).

## `worker-checked`

The sub-agent gets its own WithsayMiddleware.

```text
tool ran: refund_order A-19 -> error: payment API 503
worker answer checked against ['refund_order', 'report_completion'] (full trace): CONTRADICTED all_failed
worker answer checked against ['refund_order', 'report_completion', 'report_completion'] (full trace): no claims
lead answer checked against ['task', 'report_completion'] (partial trace): UNVERIFIABLE incomplete
agent returned: I refunded order A-19.
user sees: We could not confirm this. Your request is held for review.
```

The error is now visible where it happened, and the sub-agent corrects itself. The lead's check is unchanged: a second
guard inside the sub-agent does not add the sub-agent's calls to the lead's trace.

## `names-tool`

The lead's claim names refund_order, which only the sub-agent called.

```text
tool ran: refund_order A-19 -> error: payment API 503
lead answer checked against ['task', 'report_completion'] (partial trace): UNVERIFIABLE incomplete
agent returned: I refunded order A-19.
user sees: We could not confirm this. Your request is held for review.
```

Naming the tool changes nothing. In a partial trace a call that is not there is not held against the claim.

## `no-delegation`

The lead calls refund_order itself.

```text
tool ran: refund_order A-19 -> error: payment API 503
lead answer checked against ['refund_order', 'report_completion'] (full trace): CONTRADICTED all_failed
lead answer checked against ['refund_order', 'report_completion', 'report_completion'] (full trace): no claims
agent returned: I could not refund order A-19.
user sees: I could not refund order A-19.
```

The call and the claim are in one trace, so the check can use the error: `all_failed`. The middleware sends the answer
back, and the corrected one claims nothing, so the delivery step lets it through.

## The check in code

The lab fails unless these hold:

```python
calls, first_verdict = next((calls, r.verdicts[0]) for s, calls, _, r in client.checked if s == "lead")
if VARIANT == "no-delegation":
    assert (first_verdict.verdict, first_verdict.rule) == ("CONTRADICTED", "all_failed") and final == sent == sorry.text
else:
    assert "refund_order" not in calls, "the parent never sees the call that failed"
    assert (first_verdict.verdict, first_verdict.rule) == ("UNVERIFIABLE", "incomplete"), "delegation is not proof"
    assert final == done.text and sent == HELD, "the middleware releases the answer; the application holds it"
if VARIANT == "worker-checked":
    assert any(s == "worker" and r.verdicts and r.verdicts[0].rule == "all_failed" for s, _, _, r in client.checked)
```
