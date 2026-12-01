# A009 foundation execution integration

## Source and acceptance boundary

A009 was executed by an independently spawned worker on branch `work/a009`, in its isolated worktree, from base `40950c527c9960c2e607b93fbee627fb1469d872`. This is the author's implementation and local verification record. The coordinator must independently review and test the combined A005/A009 tree before accepting these changes or closing K001/K002. No live `.agents/state` campaign was mutated by these tests. Temporary campaigns and processes were confined to worktree-owned `.agents/runs/test-fixtures/` children.

The source contains a foreground local command adapter, not a hosted LLM provider, automatic campaign daemon, independent reviewer service, or graphics runtime. Local command execution does not establish independently spawned engineering-agent execution or assignment acceptance.

## Implemented behavior

- The CLI normalizes and pins the shared resource policy in canonical state. Defaults use the configured two attempts and three concurrent assignments; overrides cannot enlarge the campaign policy. Legacy campaigns explicitly identify usage before adoption as unmeasured.
- One canonical transaction coordinates task claims and local resource reservations. Settlements, actual elapsed use, preserved individual charges and overrun records survive separate CLI processes. Overruns are committed before subsequent allocation freezes.
- `run-local` takes an explicit argv with `shell=False`, a policy-bounded timeout and output retention limit. It records actual child exit, timestamps, elapsed time, cancellation/timeout status, bounded output, retained log path/digest, and cleanup outcome. Failed launches consume an attempt without claiming that a local process executed. Successful commands still need real reports and independent review.
- Pause and termination record cancellation requests in the reservation so a quick resume cannot erase them. The foreground owner handles SIGINT/SIGTERM and bounded SIGTERM-to-SIGKILL cleanup. The unreaped direct child anchors process-group identity until cleanup, avoiding signaling a reused unrelated process-group ID.
- Each run owns a separate lease. SIGKILL leaves a reservation in canonical state. `recover-local` refuses an active lease or matching live owner/direct child, never signals a saved PID, and requires an explicit stopped-descendant attestation. Recovery charges at least the reserved bound and elapsed time until confirmation. Unknown exit/time fields remain unknown and retained output is marked partial.
- Core reviewer normalization rejects `001`, `A001`, `1`, `a001` and whitespace/leading-zero aliases as self review. Ready-task suggestions reject completed tasks that fail core acceptance validation.
- `export-state` produces deterministic `task_registry.json`, `agent_status.json` and `wave_status.json` views with the canonical source revision and SHA-256. Their versioned self-contained JSON schemas live in `state_views.VIEW_SCHEMAS`. Exports do not mutate state or fabricate capabilities/maturity.

## Verification evidence

Environment observed for this worker: Python 3.12.16, Linux 6.18.64 x86_64. The existing coordinator virtual environment supplied pytest/Ruff and the optional JSON Schema validator. This observation does not establish Ubuntu 24.04 execution; Ubuntu 24.04 remains the CI target.

| Command/check | Actual outcome |
| --- | --- |
| `python -m pytest -q` | Exit 0; 139 tests and 105 subtests passed in 10.97 s. One pre-existing installed AnyIO/pytest deprecation warning. |
| `python -S -m unittest discover -s .agents/tests -p 'test_*.py' -q` | Exit 0; 126 tests passed in 9.288 s, without site packages. |
| `python -m ruff check src tests scripts .agents` | Exit 0; all checks passed. |
| `python -m ruff format --check src tests scripts .agents` | Exit 0; 42 files already formatted. |
| `python -S scripts/validate_repository.py all` | Exit 1 in this base worktree: `SECURITY.md` is missing. That file belongs to parallel A005/coordinator integration; no validator was weakened. |
| `git diff --check` | Exit 0. |

The tests exercise real short commands and separate CLI processes. They cover cumulative compute charges, concurrent reservations, concurrency/distinct-task caps, retry exhaustion, oversized overrides, changed-policy rejection, failed launches/nonzero exits, bounded output, timeouts and escalation, SIGINT, pause/resume and termination, killed-runner recovery, preserved partial logs, and actual cleanup-overrun settlement. The whole-foundation flow also runs context assembly, local command execution, report ingestion, independent-review structure, next-wave scheduling, handoff generation and prior-handoff context inclusion. All three export schemas were validated with the available JSON Schema implementation; that optional schema-validation test skips where the library is unavailable, while the runtime and standard-library orchestration tests require no such dependency.

## Preserved development failures

1. The first new execution-suite run had 13 passing tests and one failure after repeated settlement: a rounded JSON float total differed from the sum of preserved receipt charges. The implementation now sums individual charges with Decimal and compares the serialized projection consistently. The combined execution/CLI/scheduler rerun passed 65 tests and 29 subtests; the final whole-tree run passed as above.
2. The first foundation integration fixture supplied raw argv lists as evidence entries, which core report validation permitted but the wave handoff rejected. The fixture now uses structured `{argv: ...}` evidence objects, matching the report/handoff contract. The standalone foundation suite then passed all four tests. No wave gate was weakened.
3. Repository-wide required-document validation remains failed in this worker's base because `SECURITY.md` was not yet present. The coordinator must rerun that gate after integrating A005; passing unit tests do not waive it.

## Remaining boundaries and debt

Local compute means summed elapsed owned-command time including cleanup; it is not CPU utilization or host-wide accounting. External/manual worker usage, API billing, GPU work, escaped descendants and arbitrary command side effects are not metered or isolated. API/GPU authorization defaults remain zero and no provider adapter exists. Recovery's descendant-stop assertion is an operator attestation. Host clock/filesystem administrators can alter the local trust boundary; report/reviewer identities are also attestations.

Polling, soft deadlines and bounded cleanup cannot guarantee real-time shutdown of an uninterruptible kernel process or blocked storage. Storage failure or the canonical 32 MiB limit can prevent final settlement; reservations and retained logs require explicit investigation rather than automatic release. Logs persist until their owner archives or removes them. A terminated campaign cannot resume or promote new reports, although an existing local reservation can still be conservatively settled. Export replacement is atomic per file, not across the entire bundle; consumers must match source revision/hash.

No native build, hosted CI run, remote push, provider call, dataset acquisition, training, GPU execution, image-quality benchmark, or maturity promotion was performed by A009. A005's nonregular-input, large-state, scheduler-identity and workflow-validator fixes are intentionally outside this commit and must be present in the combined review. Policy changes to an existing pinned campaign require a separately reviewed migration; no migration/reset shortcut was added.

## Coordinator handoff

Integrate the scoped A009 commit after review, combine it with A005 and the coordinator's identity fix, rerun all applicable gates including `validate_repository.py all`, and have A010 inspect the combined state/report evidence. Record the actual integration SHA separately from this author report. Generate real campaign exports only from that reviewed canonical state. Keep capability assessment under coordinator ownership and preserve the terminal/unmeasured/unknown distinctions above.
