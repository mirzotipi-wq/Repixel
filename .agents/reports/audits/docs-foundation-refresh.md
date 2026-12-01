# A007 follow-up: combined foundation documentation refresh

Date: 2026-12-01. This continues the existing independent A007 assignment; it is
not another worker execution. The accepted `.agents/reports/agents/007.json`
and `.md` remain byte-for-byte unchanged.

## Scope and inspected revisions

The coordinator explicitly authorized only README, PROJECT_STATUS, HANDOFF,
NEXT_WAVE, TECHNICAL_DEBT, LESSONS_LEARNED, CHANGELOG, and this audit note.
Worktree: `/workspace/scratch/6f1f22639403/worktrees/a007-refresh`; branch:
`work/a007-refresh`. Exact base:
`2489308fd91aa8060bf668903b1b1b2c649721cd`.

Inspected A009 implementation commit:
`5ed21b3e57e6950def941f574ed260e6b8ba0bd5`.
Also read the actual A006 audit-coverage follow-up, A008 security/license/raw
advisory artifacts, current CPU environment record, improvement-tool README,
and proposed ADR0002. ARCHITECTURE, DEVELOPMENT, and KNOWN_ISSUES are owned by
A009 and were not edited.

## Changes

Replaced stale initial-bootstrap status with the combined foundation's actual
interfaces and pending acceptance boundary. Documented explicit trusted argv,
pinned policy, durable local reservations/settlement, cancellation, conservative
orphan recovery, and reproducible state views. Manual/external usage remains
unmeasured; no provider billing, identity authentication, or OS sandbox is claimed.

Updated native buffer, CPU PyTorch, proposal-only improvement, dependency coverage,
and concise-handoff context descriptions. No neural, temporal, GPU, renderer,
model-quality, wave-completion, or production-readiness claim was introduced.

Continuation now directs the coordinator to combine source/evidence, rerun the
applicable gates, obtain A010's independent audit, review ADR0002 and the concise
handoff under unchanged caps, and append exact final state/review/publication
bindings. The next research task mapping remains aligned with the registry.

## Actual documentation verification

The exact HANDOFF.md shell block beginning `repixel_demo_state=` was extracted
and executed using `bash -e -c` from A009's committed worktree, with an isolated
temporary parent for all demonstration state. Its six CLI calls were init,
start, run-local, status, audit, and export-state. The harmless child printed
`Bounded local command observed`. No live campaign state was changed.

Additional actual calls were:

```bash
python3 .agents/orchestration/orchestrator.py run-local --help
python3 .agents/orchestration/orchestrator.py recover-local --help
python3 .agents/orchestration/orchestrator.py export-state --help
python3 .agents/orchestration/orchestrator.py export-state --state-dir "$repixel_demo_state" --output-dir "$repixel_demo_state/views"
```

The last command repeated the demonstration export. Assertions checked equal
file bytes/hashes across all three exports, common source revision/digest,
`authoritative: false`, and unchanged canonical state. The temporary harness
removed only its owned fixture directory after checking the results.

Actual result, exit 0:

```json
{
  "documented_demo_exit": 0,
  "demo_cli_commands": 6,
  "help_checks": 3,
  "observed_local_commands": 1,
  "reported_executions": 0,
  "accepted_assignments": 0,
  "audit_ok": true,
  "reproducible_exports": 3,
  "canonical_state_unchanged_by_exports": true,
  "inspected_adapter_commit": "5ed21b3e57e6950def941f574ed260e6b8ba0bd5"
}
```

A separate Python check verified content, balanced fences, local links against
the intended integration artifacts, and `bash -n` syntax for each shell block
in the seven refreshed documents. It compared accepted A007 report bytes with
`git show 2489308fd91aa8060bf668903b1b1b2c649721cd:<report-path>`.

Actual result, exit 0:

```json
{
  "documents": 7,
  "local_links": 52,
  "shell_blocks_parsed": 4,
  "integration_only_targets": [
    ".agents/orchestration/execution_adapter.py",
    ".agents/orchestration/state_views.py",
    ".agents/reports/agents/009.md",
    ".agents/reports/audits/dependency-audit.json",
    ".agents/reports/audits/foundation_security.md",
    "SECURITY.md",
    "third_party/README.md",
    "third_party/licenses.json"
  ],
  "accepted_007_reports_unchanged": {
    ".agents/reports/agents/007.json": "0f1d3a4746bcb94dfd83d5a00b48a10fa4851785be2eea79d04dbc1dabbc1861",
    ".agents/reports/agents/007.md": "4c044f34532875ac0b6555691c297654ba2c54307ce25d58de13ba7bcadcbd52"
  },
  "errors": []
}
```

`git diff --check` passed. Final staging is restricted to the eight authorized
paths. This note's final commit is recorded by the coordinator separately.

## Evidence attribution and limits

A009's reported 139 pytest tests/105 subtests, 126 stdlib tests, and Ruff success
are its branch evidence; A007 did not rerun or relabel them as combined results.
A006's nine focused checks and A008's complete 22-pin dated advisory scan retain
their original provenance. This follow-up made no network call and ran no
native build, hosted CI, dependency scan, full suite, training, or GPU benchmark.

The persisted coordinator integration record attributes hosted Python/native
passes and the earlier missing-SECURITY governance failure to its named
`b660321` runs. The coordinator identified
`be3c03f8c3ad4ec494dc9358b949445694af3a7e` as the later published checkpoint.
The refresh keeps published-checkpoint identity separate from historical CI
run bindings and does not claim those passes validate the combined head.

ADR0002 remains proposed until independent review. A complete archive plus a
concise file is not permission to omit blockers, truncate the chosen handoff,
raise context caps, or dispatch an unaccepted next wave.

## Integration handoff

Integrate A008/A009 artifacts before this documentation so every linked source
exists. Preserve the accepted A007 report hashes above. Independently review the
combined tree, run its required gates, and append final audit/handoff hashes and
current state counts. Update status only from that evidence.

No worker branch was pushed. The authorized review branch remains
`work/repixel-campaign`; main remains unchanged after automatic approval review
blocked direct main publication. This follow-up does not seek or imply a
different approval outcome.
