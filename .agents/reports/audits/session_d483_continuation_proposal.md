# Proposed bounded continuation for the renewed eighty-worker request

**Preparation only. The active campaign policy and canonical state have not changed.**

Worker: `/root/support07_continuation`, actual support worker 7 in the renewed session.
Reviewed base: `09a96a3dabd19c10f57255dd704c02253e0dd884`.
Scope: the migration implementation, its focused tests, a deliberately inactive draft
template, and this preparation record. This is not an original campaign assignment
or an independent approval of the worker's own change.

## Why the change is proposed

The latest owner request asks for eighty actual agents to complete unaccepted
RePixel assignments. At the inspected source, 48 assignments are accepted and
A049 is active. The coordinator requested a finite continuation allowance so the
remaining implementation and independent reviews can proceed without resetting
the original campaign or treating a new worker as a new clock.

The proposed maximum is **86,400 total wall seconds and 28,800 cumulative
owned-local command seconds**. The original clock is
`2026-12-01T21:00:16.561446+00:00`; therefore the proposed wall deadline is
**`2026-12-02T21:00:16.561446+00:00`**. It is not twenty-four hours from activation.
The existing policy remains 43,200/14,400 seconds until a distinct passing review
and explicit activation occur. External/session tokens, compute and billing remain
unknown; this change does not add measurement coverage or erase recorded use.

## Implemented admission rules

Legacy proposals without a proposal type retain the historical 43,200/14,400
ceiling. They cannot acquire the larger allowance by running against the new
implementation. A renewed proposal must explicitly carry all of:

- `proposal_type: renewed-owner-continuation-v2`
- `renewed_owner_request_id: repixel-d483-80-agent-continuation`
- `proposal_status: proposed`

Unknown types, an absent or different request marker, a marker without its type,
and draft proposals reject. The new caps are fixed in code; there is no automatic
growth or general caller-selected ceiling. The committed draft template has
`proposal_status: draft` and `expected_revision: null`, so it is not activatable.

All prior activation gates remain: paused campaign, no running/awaiting-review
assignment, no local reservation, exact current revision and prior-policy hash,
unused migration identity, owner authorization, distinct passing reviewer, and
review hashes matching the exact proposal and implementation bytes. The CLI still
requires the implementation, final proposal and review to be committed and
unchanged before it enters the state transaction. Author/reviewer comparison now
normalizes the existing campaign identity aliases, including whitespace, case and
numeric assignment aliases; empty or non-text identities/authorization reject.

Only the two cumulative time allowances may change, and neither may decrease.
API/GPU allowances, concurrency, attempts, task/token/output limits and schema
version remain unchanged. Context limits are outside these changed files and
remain unchanged. The transaction appends a policy record and event, including the
renewed request marker and fixed ceiling. Existing migrations, reports, reviews,
tasks, clock, usage, reservations and breaches are preserved. Normal event logging
updates `updated_at`; it does not change the original clock or `created_at`.

These identities and owner-request fields remain auditable attestations, not
cryptographic proof of a human identity. Independent exact-source review is still
required and has not been claimed here.

## Actual verification

- `python3 -B -S -m unittest discover -s tests -p test_continuation_policy.py -q`:
  **14 tests passed**, 0.513 seconds. Negative cases assert the whole input state
  remains unchanged. Cases cover old/new overshoot, shrinking allowances, stale
  revision/policy, malformed authorization, reviewer aliases, exact review hashes,
  replay, active attempts/reservations, draft refusal and preserved prior history.
- `python3 -B -S -m unittest discover -s .agents/tests -q`:
  **145 tests passed**, 9.057 seconds, against the same final migration
  implementation. The additional draft-template unit test was added afterward
  and is included in the fourteen-test result above.
- `python3 -B -S scripts/validate_repository.py all`: passed, no errors.
- Task-local Ruff check and formatting check for the two changed Python files:
  passed; both files already formatted on the final check.
- The initial thirteen-test run had one assertion failure because the new
  preservation test omitted the existing event logger's `updated_at` update from
  its allowed changes. The test was corrected to require the new timestamp to
  equal the appended event timestamp; the implementation was not changed to hide
  or suppress that event.

No canonical migration command, task allocation, report acceptance, model update,
GPU job, external download, or publication was performed by this worker.

## Source integrity

| Source | SHA256 |
| --- | --- |
| Prior migration implementation at the base commit | `6f2820b6ba3681b225ea5b1924ad0d502ce943e9b4202d320165a8a89cf8a2a0` |
| Proposed migration implementation | `95a48d3a768d82ef1396f8361fa1853637e9f6a5d53e1c2c41b05f9f7bd6a4d6` |
| Final focused test source | `078686d54ecd97831f1b833a5b09799aff720401d668744bf8bf724c9d8a381e` |
| Inactive draft template | `264c30a0b34463fa3c47aa11e50990f6d06942db747a93f3ec40eb1ecf70359c` |
| Unchanged canonical state at this checkout | `fdde5573690d44f45ad543e662a90635a2f8df86e4b29a29d6af3482a50e0daa` |
| Unchanged original continuation proposal | `950efe429a4e4ceaa847f2e9230d707ff130ecc54902aaaa4752a80f4c35beef` |

Historical implementations and receipts remain available at their original Git
sources; this proposal does not rewrite their source bindings or accepted history.

## Coordinator handoff

First finish and accept active assignments, then reconcile remote `main`. Pause
the campaign and pin a separate final proposal to the resulting exact revision.
Change its draft status to `proposed`; retain the specific request marker and
original clock. Commit the final proposal and implementation, obtain an independent
review of those exact bytes and tests, then commit the review. Only then use the
existing explicit `scripts/migrate_continuation_policy.py --proposal ... --review
...` command. File SHA256 values, not canonical report digests, bind this review.

Re-audit state and publish the reviewed checkpoint before resuming allocation.
If activation fails a revision lease, inspect the new state and review a newly
pinned proposal; never overwrite the newer state. Rollback starts by pausing and
preserving evidence. A lower allowance would require a separately reviewed inverse
migration compatible with current use, not restoration of an earlier snapshot.
