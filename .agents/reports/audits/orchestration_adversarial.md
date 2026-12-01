# A005 orchestration adversarial audit

Date: 2026-12-01. Author: independent worker A005. Base commit:
`54c51e92aafaf593050c54bcc12ec853c185bef8`. Worktree: `work/a005`.

## Outcome and boundaries

Four scoped corrections are implemented and covered by behavioral regressions:
safe regular-file JSON reads, consistent campaign snapshot bounds, scheduler
reviewer alias normalization, and per-job workflow policy checks. The final
standard-library run passed 97 tests. The full Python suite passed 106 tests
and 100 subtests. These results establish local behavior, not hosted CI,
authenticated reviewer identity, a completed 100-worker campaign, graphics
quality, or GPU execution.

Two additional core integration findings remain open for A009/coordinator
review. `orchestrator.py` was explicitly outside A005's write scope. The audit
is complete within its assigned scope; these findings must not be mistaken for
resolved product behavior.

The worker read `AGENTS.md`, the A005 registry scope, the recovery audit, existing
orchestration tests and implementations, and the scope/repository validators.
`PROJECT_STATUS.md`, `HANDOFF.md`, and a prior wave handoff did not exist at this
base. No cause is inferred for the historical workspace disappearance.

## Findings

| ID | Severity | Reproduction / consequence | Disposition |
| --- | --- | --- | --- |
| ADV-001 | High availability | A named pipe at a JSON input or authoritative state path blocks ordinary binary `open()` before the byte limit applies. Invalid negative limits can also invoke an unbounded `read(-1)`. | Fixed in `state_store.py`; named pipes remain intact and are rejected before reading. |
| ADV-002 | Medium availability | StateStore accepts a roughly 5 MiB, 100-report synthetic campaign, but handoff loading rejects it at 4 MiB. | Fixed: authoritative state uses the existing 32 MiB StateStore constant. Other source and context bounds remain independent. |
| ADV-003 | High gate integrity | Reviews by `1`, `A1`, or `0001` can release a task authored by `001`/`A001`, including a later-wave dependent assignment. | Fixed in the scheduler using whitespace, case and numeric alias normalization. |
| ADV-004 | Medium governance | One sibling job's timeout, a step timeout, or text in a script satisfies the previous workflow-wide regex. A comment can supply the cancellation phrase. | Fixed with a documented literal policy subset and per-job checks. Unsupported policy syntax fails closed. |
| ADV-005 | High gate integrity | Core `accepted()` accepts `a001` and ` a0001 ` as distinct reviewers for author `001`; its `identity()` only recognizes uppercase `A`. | Open, outside A005 scope. Sent to the coordinator for A009/core correction. The fixed scheduler and existing wave manager reject these aliases. |
| ADV-006 | Conditional integration risk | The scheduler accepts a structurally plausible review without a report, while core `accepted()` correctly rejects that same task. `orchestrator.ready()` currently forwards state to the structural scheduler. | Open adapter boundary. A009 must decide and verify full acceptance gating for prerequisites. This reproduction requires directly supplied or modified state; it is not evidence of a separate normal CLI report-import bypass. |

### ADV-001: regular-file reads and read bounds

Two tests create FIFOs with no writer. Each invokes the real loader in a child
Python process with `-S` and a three-second `subprocess.run` timeout. The base
implementation exceeded that deadline in both cases; Python killed and reaped
the child. One test uses `load_json`, the other uses `StateStore.read`, so the
campaign lock cannot hide the failure.

The fix opens with `O_NONBLOCK`, `O_NOFOLLOW`, and `O_CLOEXEC`, checks the opened
descriptor with `fstat`, and permits only regular files. It reads at most
`max_bytes + 1` bytes in bounded chunks, retaining the existing strict JSON
decoder. `max_bytes` must be a positive non-boolean integer. Final-component
symlinks now fail closed for all callers of `load_json`, including inputs that
previously followed them. Callers must provide a regular file path.

The regression checks that a valid ordinary JSON file remains readable and
that rejection does not remove or replace the FIFO or its target. These checks
do not create a general hostile-filesystem sandbox: ancestor directories are
trusted, regular-file I/O can still depend on kernel/filesystem availability,
and this does not impose a wall-clock deadline on every possible filesystem.

### ADV-002: source size and context size are separate limits

The regression constructs 100 explicitly synthetic completed reports, each
containing 48 KiB of research notes. It initializes and reads the snapshot
through StateStore, verifies that its on-disk size is greater than 4 MiB and
less than 32 MiB, and creates the first wave's ten-task handoff. The source
snapshot is byte-for-byte unchanged. A sparse input above 32 MiB is still
rejected. A next-wave context with a 2,048-byte / 512-estimated-token budget
still rejects an oversized complete handoff.

Only `.agents/state/project_state.json` receives the 32 MiB source bound.
Per-report/config reads retain 4 MiB, and `context_builder` retains its existing
package, file and handoff limits. The fixture is not a measurement of actual
campaign report volume or evidence that 100 assignments executed.

### ADV-003 and remaining review boundaries

The scheduler regression checks seven aliases against a same-wave dependency
and a later-wave dependency. It requires no selection for any author alias.
Separate checks ensure that malformed reviewer evidence cannot release work.

The scheduler's documented contract remains structural. It does not authenticate
identities, verify test execution, or validate complete report contents. The
core adapter's lowercase bug and its prerequisite acceptance boundary were
reported promptly rather than hidden by changing out-of-scope code. Reproduce
the remaining observations after applying A005 with:

```bash
PYTHONPATH=.agents/orchestration:.agents/tests /workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S - <<'PY'
import json
import orchestrator
from scheduler import independently_approved, ready_tasks
from test_adversarial import assignment
observations = []
for reviewer in ('A001', '0001', 'a001', ' a0001 '):
    task = assignment(completed=True)
    task['review']['reviewer'] = reviewer
    observations.append({'reviewer': reviewer, 'core_accepted': orchestrator.accepted(task), 'scheduler_approved': independently_approved(task)})
first, second = assignment(completed=True), assignment(2)
del first['report']
second['dependencies'] = ['A001']
observations.append({'reportless_core_accepted': orchestrator.accepted(first), 'reportless_scheduler_selected': [task['id'] for task in ready_tasks([first, second])]})
print(json.dumps(observations, indent=2))
PY
```

Observed: core acceptance was false for `A001` and `0001`, true for the two
lowercase variants. Scheduler approval was false for all four. The reportless
task was rejected by core acceptance, but the structural scheduler selected
`A002`. Fixing numeric aliases alone must not be presented as authenticated
independent review.

### ADV-004: supported workflow policy syntax

The policy check intentionally supports a small dependency-free subset:

- Root keys and job IDs are unquoted plain mapping keys. Jobs use two-space
  indentation; direct job fields use four spaces. `jobs` and root `concurrency`
  are block mappings.
- Each literal job needs its own `runs-on: ubuntu-24.04` (optionally quoted)
  and a positive decimal integer `timeout-minutes`. Comments after literals
  are permitted. A timeout on a step or another job is insufficient.
- Root concurrency needs a nonempty group and literal `cancel-in-progress: true`.
- Duplicate root/job/policy keys, aliases or merges that define policy mappings,
  flow job maps, dynamic runner/timeout expressions, runner arrays, unsupported
  key indentation and multiple YAML documents are rejected.
- Nested steps and data are not treated as job fields. Literal/folded script
  bodies are skipped. The existing conservative rejection of privileged or
  recursive trigger text is retained.

This is not a complete YAML syntax validator or a general GitHub Actions schema
checker. It does not validate arbitrary nested action inputs, action commit
provenance, permission scopes, or hosted execution, and it does not replace
GitHub's own timeout range validation. General YAML aliases, job matrices,
reusable workflow jobs, or different policy layouts require a separately
reviewed extension rather than silent acceptance. All four checked-in workflow
files pass, and a subprocess runs the fixture policy validator with `python -S`.

## Recovery, budgeting and Git scope controls exercised

The stale-lock test starts a real child that confirms lock acquisition before
the parent attempts a bounded competing read. The parent observes a lock
timeout, kills and reaps the holder, then successfully reads with the same
retained lock inode. It never deletes the lock to recover. This verifies Linux
advisory-lock release on process death; it is not power-loss testing.

The budget test attempts settlement with valid token usage but `NaN` API usage.
The invalid settlement preserves reservations, attempts and spent counters;
another reservation cannot consume the still-reserved tokens. A subsequent
valid settlement succeeds. BudgetManager is still an in-process accounting
helper, not a durable cross-process or provider billing enforcement mechanism.

The scope test creates and commits a fresh owned Git repository, then renames
an out-of-scope file into an allowed directory. `validate_scope.inspect` reports
both paths and rejects the old out-of-scope deletion. Its `git diff --no-renames
--name-only -z` strategy does not trust worker-declared changed-file lists and
does not conceal the deletion behind rename detection. The caller must still
select trustworthy base/head commits and a coordinator-controlled registry;
scope validation is a path gate, not a code-content or symlink-target sandbox.
No change was made to `scripts/validate_scope.py`.

All new filesystem fixtures live in fresh `TemporaryDirectory` children of
`.agents/runs/adversarial-fixtures` inside this worktree. Cleanup targets only
those allocated directories. FIFO and subprocess probes use strict watchdogs;
Git fixture commands each use five-second timeouts. No unknown path was removed.

## Exact execution evidence

Commands ran from `/workspace/scratch/6f1f22639403/worktrees/a005` unless noted.
The initial adversarial run preceded the fixes:

```bash
set -o pipefail
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m pytest -q .agents/tests/test_adversarial.py --tb=short | tee .agents/runs/a005-before.txt
```

Pytest reported **31 failed, 10 passed, 12 subtests passed** in 6.69 seconds;
the failure total includes failing subtests. Both FIFO children hit the
three-second watchdog. The first log capture also failed because `.agents/runs`
did not yet exist when `tee` started; the complete result remained in tool
output. It is not claimed that `a005-before.txt` was saved. This run also exposed
the out-of-scope lowercase core identity issue. Final alias assertions target
the owned scheduler; the unresolved core behavior is reproduced above.

After the fixes, before the additional Git-scope regression, the same targeted
suite passed **17 tests and 36 subtests** in 0.77 seconds. Final validation:

```bash
set -o pipefail
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S -m unittest discover -s .agents/tests -v 2>&1 | tee .agents/runs/a005-stdlib.txt
```

Exit 0: **97 tests**, 1.837 seconds, no failures or skips.

```bash
set -o pipefail
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m pytest -q --tb=short | tee .agents/runs/a005-full-pytest.txt
```

Exit 0: **106 passed, 100 subtests passed**, 3.57 seconds. One warning came from
the installed AnyIO pytest plugin's deprecated `CallSpec2` import.

```bash
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m ruff check .agents/tests/test_adversarial.py .agents/orchestration/state_store.py .agents/orchestration/wave_manager.py .agents/orchestration/scheduler.py scripts/validate_repository.py
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m ruff format --check .agents/tests/test_adversarial.py .agents/orchestration/state_store.py .agents/orchestration/wave_manager.py .agents/orchestration/scheduler.py scripts/validate_repository.py
git diff --check
```

All exited 0 after correcting initial import-position lint markers and a
formatting issue in the newly added test file. Full repository document
readiness was not claimed at this base. Independent coordinator review,
post-integration tests and durable publication remain coordinator actions.

Report and workflow sections were also checked with the standard library:

```bash
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S scripts/report_assignment.py .agents/reports/agents/005.json
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S scripts/validate_repository.py reports
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S scripts/validate_repository.py workflows
```

All exited 0. Direct assertions also verified exactly 30 report fields, list
types for all four evidence fields, exact Markdown renderer equality, and
equality between the eight reported changed paths and the authorized A005 scope.
