# Lessons from the recovered foundation

Status: proposed workflow lessons, prepared by A004 from the recovered A001–A003
reports and the workspace recovery audit. These observations do not activate
instructions or certify independent completion. The exact source hashes and
quotes are preserved in `foundation_assessment.json` and improvement proposal
`f25824badd68ebea80e1231d8217df9b5c160af90693960cf63ab46cde332cf2`.

## Preserve reviewed checkpoints and uncertainty

[A001](../reports/agents/001.json), [A002](../reports/agents/002.json), and
[A003](../reports/agents/003.json) describe reconstruction after the original
repository/worktrees became unavailable. The
[recovery audit](../reports/audits/workspace_recovery.md) records that local
integration had not yet been pushed and explicitly leaves the cause unknown.
The proposed instruction is to preserve recoverable patches and exact evidence,
then checkpoint reviewed/tested work on the authorized review branch. Approval
requirements still apply. The incident does not establish which command caused
the loss, how much time or money recovery consumed, or that an unpushed historical
commit remains retrievable.

## Separate timeout readiness from behavior under test

A002's `failed_approaches[1]` records that a 0.05-second deadline was not a robust
startup allowance. Its `problems_encountered[2]` describes the later bounded
0.5-second allowance, while its completion evidence retains escalation behavior
and an elapsed-time assertion. The audit records the historical integration
result as 52 passed and one timeout-test failure; this is separate from the later
21-test recovery result. The proposed instruction is to use a bounded readiness
handshake or justified startup allowance without removing termination/escalation
checks or overall caps. This test issue is not evidence of the workspace-loss
cause, and the larger allowance is not a demonstrated runtime optimization.

## Retain regression checks for CLI option order

A001's `problems_encountered[0]` and `failed_approaches[0]` identify shared argparse
defaults replacing global values supplied before a subcommand. Its report records
a fix and the later passing 30-test suite. The proposed instruction is to exercise
both supported option orders and assert the actual selected values. A later pass
does not erase the failure history that explains why the check matters.

## What the captured assessment establishes

The snapshot contains three reports claiming execution and completion, and all
three include failed-approach observations. Those are three reporting assignments,
not three distinct incidents or three failed tasks. There are seven structured
passing result entries, zero structured failing result entries, and seven entries
whose outcomes remain unstructured/unknown. They are not a combined test count.
Historical failures remain quoted separately.

None of these reports supplies the evaluator's explicit assignment-level
`execution_metrics` fields. Wall time, API cost and token subtotals therefore
remain `null`, with zero known and three unknown reports each. Independent
acceptance is also `null` in this report-only assessment and must be read from
the authoritative state/review flow. Source code and tests do not establish GPU
capability, neural quality, or activation of campaign-wide budget enforcement.

## Review before adoption

The proposal preserves the original prompt and protected policy files. Its
quality-gate SHA256 is
`a7cbe9d39bdaffd2a57e5d9d9ae60a1313c88d93e2de1a8636ba5d62a6dc6726`.
An independent reviewer must confirm that the proposed additions fit the next
assignment, retain limits/gates, pass applicable tests, and enter a separately
reviewed Git change with rollback data. None of these lessons is an approved
policy simply because this file exists.
