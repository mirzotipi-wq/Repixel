# Evidence-based improvement proposals

This standard-library-only workflow inspects assignment reports, suggests focused
instructions, and records proposals for independent review. It does not change
campaign state, activate policy, dispatch workers, enforce campaign budgets, run
commands from reports, contact a model provider, or edit model weights.

## Inspect and propose

Run from the repository root with Python 3.12 or later:

```bash
python3 .agents/improvement/strategy_optimizer.py inspect --audit .agents/reports/audits/workspace_recovery.md
python3 .agents/improvement/strategy_optimizer.py propose --base-commit 3d534f256031f365aa4cae520c73baefc994ae42 --audit .agents/reports/audits/workspace_recovery.md --save
```

The second command is the recorded A004 demonstration against the three recovered
001–003 reports. Use the actual full Git base SHA for a new review. `--root`
selects a repository; `--reports` selects a repository-relative report directory;
repeat `--audit` to include supporting text audits. Omitting `--save` prints the
proposal without writing anything. `inspect` is always read-only.

The demonstration produced proposal
`f25824badd68ebea80e1231d8217df9b5c160af90693960cf63ab46cde332cf2`.
Its second identical save returned `new_history_entry: false`; exactly one entry
was present in `improvement_history.jsonl`. The source assessment is preserved in
`../intelligence/foundation_assessment.json`. It was captured before report 004
was added. Adding or changing reports intentionally creates a different proposal.

## Evidence semantics

- Counts describe report claims. A report is neither an authenticated execution
  record nor independent acceptance. Independent completion remains `null` here;
  the authoritative orchestrator state and a distinct reviewer decide promotion.
- Historical failures are quoted with report JSON pointers or audit paragraph
  references and SHA256 hashes. Repeated mentions are observations, not incident
  counts. A historical failure does not make a later recovery test fail.
- Structured result entries are classified conservatively; unstructured prose is
  unknown. These counts are result-entry counts, not individual test totals.
  Positive failure/error counts override a conflicting zero exit code.
- Optional numeric `execution_metrics.wall_seconds`, `api_cost_usd`, and `tokens`
  are used only when explicitly reported. Missing values stay `null`, explicit
  zero remains zero, and the subtotal covers only known reports. Test-suite
  durations are not inferred to be assignment runtime or recovery cost.
- Keyword rules propose three narrow instruction additions: recoverable reviewed
  checkpoints, bounded timeout readiness, and CLI option-order checks. A reviewer
  must assess the quoted context, including negation and historical applicability.
  No causal inference about the workspace disappearance is made.

## Versions, preservation and bounded persistence

The version-1 proposal ID hashes the complete deterministic payload, including
the base commit, evidence, original template, and protected configuration bytes.
Identical inputs produce identical IDs; no wall-clock timestamp enters the ID.
Quality gates, resource limits, system settings, and the original agent template
are preserved as content plus SHA256. Saving refuses changed protected files or
changed cited evidence. Saved proposals and knowledge files are advisory data.

Inputs are bounded to 100 reports, 1 MiB per file, 8 MiB of report bytes, and ten
audit files. A saved proposal is at most 1 MiB. History is capped at 100 distinct
proposals and 4 MiB when read. Reaching a cap fails and requires an explicit
archival decision; limits never increase automatically. Paths reject traversal
and symlinks, and input files must be regular files. These checks are not a
sandbox against another process concurrently replacing repository directories.

A nonblocking Linux lock serializes saves. Each output uses a temporary file,
fsync and atomic replacement. The proposal is written before its history entry;
an interruption between the two can leave an unindexed proposal, and an
identical retry repairs the history without duplicating it. The pair is not one
transaction. I/O errors are surfaced, and full storage/power-loss behavior is
not simulated. Original policies and templates are never overwritten.

## Manual review and rollback

There is no activation subcommand or approved-policy output. Before adopting an
instruction, a separate scoped change must have independent review evidence from
a distinct identity, passing applicable tests for the exact change, a recorded
Git commit, and the previous policy preserved for rollback. Review the source
hashes, applicability, budgets and quality gates; do not weaken gates or limits.
Saving a proposal itself needs no policy rollback because active files do not
change. If a separately reviewed activation is later reverted, revert only that
activation commit, restore the recorded original template, verify protected
hashes, preserve unrelated changes, and retain the proposal/history audit.

The supplied base SHA is provenance provided by the caller, not Git-object or
review authentication. This workflow cannot certify that review actually took
place. Dispatcher and budget libraries remain separate capabilities; creating a
proposal does not activate them as campaign-wide execution controls.

## Numeric regression comparison

`regression_detector.compare_cases(baseline, candidate)` accepts two lists of up
to 1,000 cases. Each case needs a unique `name`, finite numeric `value`, nonempty
`protocol` and `unit` strings, `direction` (`higher` or `lower`), and explicit
nonnegative `absolute_tolerance` and `relative_tolerance` values. Both sides must
declare the same protocol, unit, direction and tolerances. A protocol identifier
must represent the relevant dataset, hardware, software, sampling and measurement
method; equality cannot itself prove that experiments followed that method.

Allowed deterioration is the maximum of the absolute tolerance and the absolute
baseline value times the relative tolerance. The candidate must lie on the
acceptable side of that directional threshold. Extra or missing cases, missing
metadata, incompatible protocols/definitions, and empty comparisons cannot pass.
NaN, infinity, booleans used as numbers, duplicate case names, negative tolerances,
and nonfinite arithmetic raise errors. Neither inputs nor tolerances are changed.
The tests use synthetic numeric fixtures; no model or hardware benchmark is
claimed by this assignment.

## Verification

```bash
python3 -m unittest discover -s .agents/tests -p test_improvement.py -v
python3 -m ruff check .agents/improvement .agents/tests/test_improvement.py
```

Ruff is a development-only dependency. The implementation and unittest suite need
only the Python standard library. Tests cover evidence classification, actual
recovered-report patterns, immutable gates/templates, stale inputs, deterministic
deduplication, interrupted history recovery, bounds, unsafe paths, incompatible
benchmarks, unknown data, and nonfinite numeric rejection.
