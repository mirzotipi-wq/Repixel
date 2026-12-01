# Session handoff

## Start here

RePixel is a Linux research project with an implemented campaign foundation and unimplemented neural graphics subsystems. Read [Project status](PROJECT_STATUS.md), [Architecture](ARCHITECTURE.md), and the most recent accepted handoff under `.agents/reports/handoffs/`. This document is a navigation and recovery guide; the coordinator must append or link the final session-specific integration evidence before ending work.

The documentation baseline is recovered checkpoint `0de0b25`. The initial task checkout and worktrees were lost during a command-server failure; the cause is unknown. The [workspace recovery incident](.agents/reports/audits/workspace_recovery.md) preserves the event and historical outcomes. The durable recovered review branch is `work/repixel-campaign`. Verify its actual commit before continuing and do not infer that `main` has been updated.

## What is present at this baseline

The recovered source includes the state store and campaign CLI, dependency/scope scheduler, bounded local subprocess helper, in-process budget manager, focused tests, report renderer, Python package metadata, and the initial `repixel` namespace. The [A001](.agents/reports/agents/001.md) and [A002](.agents/reports/agents/002.md) reports preserve their scopes and limitations.

The A003 integration at `d7b4db0` adds the registry/configuration and bounded context/handoff helpers; their source was inspected for this documentation. Further foundation assignments integrate improvement proposals, native buffer contracts, CI, security review, and whole-foundation validation. Consult their actual commits and accepting reports rather than assuming they were completed from this list. The native target, when present, validates CPU buffer contracts; it is not a neural/Vulkan runtime.

No trained model, approved dataset, held-out quality result, temporal implementation, real-time GPU runtime, or rendering demonstration is established by the baseline. The historical CPU-only environment is not GPU evidence and must not be reused as the recovered host inventory.

## Exact continuation procedure

1. Inspect `git status`, the current commit, authorized remote branch, and any uncommitted user work. Preserve it. Confirm that the checkout contains the latest reviewed recovery checkpoint.
2. Read AGENTS, current status, the previous accepted handoff, registry assignment, and the related reports/reviews. Keep the same agent identity when resuming a recovery attempt.
3. Run the available standard-library checks and inspect state:

```bash
python3 -m unittest discover -s .agents/tests -p 'test_*.py' -v
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
```

4. If state is missing, investigate which reviewed checkpoint should restore it. Initialize only a genuinely new campaign. If it is paused, use `resume`; if it is terminated, do not try to resume it.
5. Pick the next dependency-ready task from actual state, coordinate its scope, and create an isolated worktree from the approved base. Use explicit `--max-parallel 3 --max-attempts 2` until policy wiring is resolved and accepted.
6. Execute real work, record actual results and failures, render both report formats, commit locally, and send the coordinator the SHA. The coordinator reviews, tests, imports/promotes evidence as appropriate, and checkpoints the integrated work.

See [Development](DEVELOPMENT.md) for command meanings and [Next wave](NEXT_WAVE.md) for priorities.

## Unresolved work to preserve

The baseline separates policy configuration, persistent CLI state, local command execution, and in-process budgets. Their integrated enforcement is not established; K001/K002 require public-interface and recovery tests. Execution and reviewer identities remain attestations. Pause/terminate do not stop external workers. Security and whole-foundation acceptance must be assessed from their own reports. See [Known issues](KNOWN_ISSUES.md).

The previous 50 ms shutdown test failure is historical and must remain visible even after the synchronized test is repaired. Do not claim it caused workspace loss. Recovered results must identify their new source revision and environment.

## Required coordinator closeout record

Before pausing the campaign or ending the session, preserve the final local and published commit, exact branch, actual campaign status/revision, reported/accepted task counts from state, independent-worker evidence, applicable test/build outcomes, skipped or unavailable checks, unresolved defects, resource usage when measured, and the first next assignment. Include the path and digest of any accepted wave handoff.

Do not state that all 100 agents executed, that all waves finished, or that the product is production-ready unless separate evidence actually supports each claim. A partial campaign with precise continuation instructions is a valid factual handoff.
