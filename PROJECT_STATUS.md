# Project status

## Continuation in progress — 2026-12-01

**28/100 assignments accepted.** Nine of the requested eighty distinct workers have been dispatched. A021–A028 are independently accepted: source and split validation, exact paired degradation, original synthetic fixtures, aligned loading/augmentation, real bounded CPU training, atomic exact-resume checkpoints, and immutable local experiment history. Seed controls and resource presets are in progress, followed by a clean-checkout integration audit. The reviewed continuation preserves the original campaign history. See [continuation method and evidence](docs/CONTINUATION_80.md) and canonical state for live progress. The dated checkpoints below are historical.


## Final session checkpoint — 2026-12-01

**20/100 assignments accepted; campaign paused for the pinned wall-budget boundary.** A019 integrated specification is accepted. A020 independent research audit is accepted. Wave2 handoff transition is **approved; dispatch remains blocked by resources**. No Wave3 task started. Read the [session closeout](.agents/reports/handoffs/wave_02_closeout.md) for actual counts, evidence and continuation gates. Earlier dated18-assignment paragraphs below describe their historical checkpoint and are superseded by this notice. [PR #1](https://github.com/mirzotipi-wq/Repixel/pull/1) is merged into `main`, the only repository branch. The reviewed work and its commit history are preserved. See the [main integration record](docs/MAIN_INTEGRATION.md).

## Dated checkpoint — 2026-12-01

This documentation checkpoint uses source `c3655bdf38b5228547e72258d1b494facad8ef0a` and canonical state revision 39. That snapshot has accepted A001–A018: the independently audited foundation, seven topic studies, and their research-license review. A019's experiment integration and A020's independent research audit are not accepted in that snapshot. This is not a Wave 2 completion claim. Later results must be read from canonical state and the corresponding closeout evidence.

The [accepted Wave 1 closeout](.agents/reports/handoffs/wave_01_closeout.md) records the combined implementation checks, independent audit, full archive, concise handoff, source revision, and verified context hashes. Earlier pending-foundation wording in historical worker reports remains historical. [Research](RESEARCH.md) indexes the accepted topic notes and license register.

## Implemented capability

The foundation provides persistent campaign state, dependency/scope scheduling, report/review gates, pinned policy, explicit trusted local command execution, durable reservations/settlement, cancellation, conservative orphan recovery, reproducible state views, bounded context, and proposal-only workflow improvement. Its native C/C++ API validates CPU buffer layouts; it does not process pixels or run a model.

Research now supplies sampling, CNN/residual, upsampling, attention, temporal, flow/antialiasing, depth/HDR, and provenance specifications. These are research outputs. Tiny CPU PixelShuffle/indexing checks support their worked examples only.

At the historical checkpoint below there was no dataset or training pipeline. The current continuation has accepted the A021–A026 data pipeline and bounded CPU training engine. No complete trainable RePixel model, accepted resumable checkpoint workflow, temporal reconstruction implementation, Vulkan inference, renderer, or graphics quality/performance result is yet accepted. This refresh does not change the capability matrix or any maturity rating. The [CPU environment record](.agents/reports/benchmarks/environment-current-cpu.json) describes Debian 13, Python 3.12.16 and PyTorch 2.15.0+cpu, with no available CUDA/device paths; Ubuntu 24.04 remains the CI target.

## Sources of current progress

| Record | Meaning |
| --- | --- |
| `.agents/state/project_state.json` | Canonical attempts, reports/reviews, policy, clock and local execution ledger |
| `.agents/config/agent_registry.yaml` | Planned scopes, dependencies and acceptance criteria; registration is not execution |
| `.agents/reports/agents/` and `.agents/reports/audits/` | Actual author evidence and independent decisions for named revisions |
| `.agents/reports/handoffs/` | Accepted full archives, concise contexts, source snapshots and closeouts |
| `export-state` output | Derived task/agent/wave views carrying canonical revision and digest |

```bash
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
```

Do not treat local-command counts, planned identities, submitted execution reports, and accepted assignments as interchangeable. External/session token usage, worker compute and provider billing remain unknown; zero owned-local ledger charges do not establish zero external usage.

## Immediate gate and budget

A019 must reconcile the accepted studies into falsifiable experiments and implementation prerequisites. A020 must independently review that integrated specification. Only then may the coordinator accept the full Wave 2 archive and reviewed concise context, verify source/hash bindings under unchanged limits, and consider A021–A030 within the available budget.

The pinned 3,600-second wall clock started at 2026-12-01 21:00:16 UTC. Its nominal limit is approximately 22:00:16 UTC; inspect live state before dispatch. Pausing, resuming, restarting, or creating another campaign is not authorization to reset this work's allowance. Exhaustion requires user-authorized, separately reviewed policy migration with history preserved, not ordinary resume. See [Handoff](HANDOFF.md).

## Maturity definitions

The user mandate names ten levels. The following evidence interpretation governs promotions:

| Level | Name | Minimum interpretation |
| --- | --- | --- |
| 0 | Not implemented | No accepted implementation for the stated subsystem |
| 1 | Research completed | Primary-source investigation and an independently accepted actionable specification |
| 2 | Experimental implementation | Executable experiment with explicit assumptions and limited evidence |
| 3 | Functional prototype | The stated workflow runs end to end within a documented scope |
| 4 | Tested prototype | Relevant positive, negative, recovery, and integration tests pass under the declared conditions |
| 5 | Pre-alpha | Repeatable installation and use, documented limits, and a maintained regression baseline |
| 6 | Alpha | External use within a defined support scope, defect tracking, and stable core workflows |
| 7 | Beta | Representative workloads and compatibility evidence with remaining release risks identified |
| 8 | Release candidate | Release criteria passed, no unresolved release blockers, and independently reviewed packaging/recovery |
| 9 | Production-ready | Sustained operational evidence, supported compatibility, security/maintenance process, and validated product claims |

These are evidence requirements for RePixel, not assertions that the current code satisfies them.

## Publication and historical evidence

[PR #1](https://github.com/mirzotipi-wq/Repixel/pull/1) was merged after explicit owner authorization. Main is the only branch; the merged review branch was deleted after ancestry and exact-tree checks. The [main integration record](docs/MAIN_INTEGRATION.md) preserves the merge and CI references. This publication step leaves the campaign at 20 accepted assignments and does not promote product maturity.

The [workspace incident](.agents/reports/audits/workspace_recovery.md), [hosted checkpoints](.agents/reports/audits/hosted-ci-checkpoints.json), and Wave 1 closeout preserve earlier results at their actual revisions. The coordinator must record subsequent integration/closeout hashes rather than reattribute old passes to new source.
