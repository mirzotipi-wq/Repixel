# Project status

## Current continuation

**53/100 assignments accepted.** Exactly A001–A053 have report-bound independent acceptance. This continues the verified [50-assignment baseline](docs/MILESTONE_50.md) toward the owner-requested 70 assignments. Registration and active work do not count as acceptance.

| Wave | Acceptance | Current gate |
| --- | --- | --- |
| 1–4 | 40 accepted; transitions approved | Foundation, research, data/training and spatial reconstruction |
| 5 | 10 accepted; transition approved | Advanced spatial experiments; no model promotion |
| 6 | A051–A053 accepted | A054/A055/A058 active; remaining temporal composition, training and audit pending |
| 7–10 | 40 pending | Runtime, renderer/SDK, robustness and final audits |

The [Wave 5 transition](.agents/reports/waves/05_audit.json) independently verifies all fifty prior reports and all ten complete temporal contexts. The [current dispatch record](.agents/reports/dispatch/milestone70_20261202.json) distinguishes actual assignment authors from supporting review/setup workers. Main is the only branch.

## Newly accepted components

A051 provides owned immutable history, explicit reset compatibility, current-frame validation and bounded accumulation. A052 implements current reconstruction, owner-aligned auxiliary selection and strict backward-UV reprojection retaining all contributing geometry taps. A053 provides an opt-in original CPU global-translation estimator, measured confidence rejection and explicit unavailable states, with engine-vector precedence and no asset downloads.

These components have independent source-bound reviews. Full depth-aware sequence reconstruction, temporal neural training, checkpoint continuation and native runtime execution remain in progress. No trained model or weights are promoted by this continuation.

## Environment and baseline

A clean checkout of initial public source `9e32a8106ae47b3f56bf4992156872504aeeffda` passed 709 tests and 3,414 subtests, with two explicit capability/dependency skips. The [baseline receipt](.agents/reports/audits/milestone70_baseline.json) and [environment inventory](.agents/reports/benchmarks/milestone70_environment.json) preserve the actual source and Debian host. The same initial source passed [Ubuntu Python CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46861061026).

CPU PyTorch and optional ONNX tools are available. Software Vulkan currently establishes CPU-device enumeration only; shader execution and runtime parity still require their own evidence. Physical-GPU performance, useful image quality, real-time behavior and game integration are unestablished.

## Resources and evidence

The canonical state retains the original campaign clock and reviewed policy: 86,400 total wall seconds, ending 2026-12-02 21:00:16.561446 UTC, 28,800 cumulative owned-local command seconds, and three concurrent assignments. No policy renewal, paid API work, GPU training or external dataset/weight acquisition is part of this update. External/manual worker usage is not measured by the owned-command ledger; reported zero counters are not a zero-cost claim.

Read [HANDOFF.md](HANDOFF.md) and [NEXT_WAVE.md](NEXT_WAVE.md) before allocation. Accepted reports/reviews and frozen historical handoffs remain immutable. Each subsequent wave requires a distinct transition review.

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

## Historical checkpoints

The original twenty-assignment pause, accepted research handoff and earlier foundation results remain in the [Wave 2 closeout](.agents/reports/handoffs/wave_02_closeout.md), [Wave 1 closeout](.agents/reports/handoffs/wave_01_closeout.md) and [main integration record](docs/MAIN_INTEGRATION.md). They retain their original source/time/resource boundaries. The owner subsequently authorized this continuation; the reviewed migration and ongoing source-bound records document that change without rewriting history.
