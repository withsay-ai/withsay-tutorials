# Solution: Trace a delegated task

Each change is one `--variant` of [lab.py](lab.py). Add it to the [lesson command](README.md).

## `worker-checked`

The sub-agent gets its own WithsayMiddleware.

```text
tool ran: refund_order A-19 -> error: payment API 503
worker answer checked against ['refund_order', 'report_completion']: CONTRADICTED all_failed
worker answer checked against ['refund_order', 'report_completion', 'report_completion']: no claims
lead answer checked against ['task', 'report_completion']: VERIFIED matched
user sees: I refunded order A-19.
```

The error is now visible where it happened. The lead's check is unchanged: a second guard inside
the sub-agent does not add the sub-agent's calls to the lead's trace.

## `names-tool`

The lead's claim names refund_order, which only the sub-agent called.

```text
tool ran: refund_order A-19 -> error: payment API 503
lead answer checked against ['task', 'report_completion']: CONTRADICTED tool_not_called
lead answer checked against ['task', 'report_completion', 'report_completion']: no claims
user sees: I could not refund order A-19.
```

The answer is stopped, but `tool_not_called` only says that the lead did not call `refund_order`.
The sub-agent's result is not in the lead's list, so a refund that worked would be refused too.

## `no-delegation`

The lead calls refund_order itself.

```text
tool ran: refund_order A-19 -> error: payment API 503
lead answer checked against ['refund_order', 'report_completion']: CONTRADICTED all_failed
lead answer checked against ['refund_order', 'report_completion', 'report_completion']: no claims
user sees: I could not refund order A-19.
```

The call and the claim are in one trace, so the check can use the error: `all_failed`.

## The check in code

The lab fails unless these hold:

```python
calls, first_verdict = next((calls, r.verdicts[0]) for s, calls, r in client.checked if s == "lead")
if VARIANT == "no-delegation":
    assert (first_verdict.verdict, first_verdict.rule) == ("CONTRADICTED", "all_failed") and final == sorry.text
else:
    assert "refund_order" not in calls, "the parent never sees the call that failed"
if VARIANT == "names-tool":
    assert (first_verdict.verdict, first_verdict.rule) == ("CONTRADICTED", "tool_not_called") and final == sorry.text
elif VARIANT != "no-delegation":
    assert first_verdict.verdict == "VERIFIED" and final == done.text, "a false answer goes out as verified"
if VARIANT == "worker-checked":
    assert any(s == "worker" and r.verdicts and r.verdicts[0].rule == "all_failed" for s, _, r in client.checked)
```
