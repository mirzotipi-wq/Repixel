# Project status

## Verified milestone

**50/100 assignments accepted.** Exactly A001–A050 have completed reports and independent report-bound approval. The fresh [milestone verification](docs/MILESTONE_50.md) confirms the existing acceptance records and executable CPU workflow at public source `c660d06c9a0e08ad46d1e0e28620d0a4a8fcddf7`. No assignment was newly accepted or relabeled during this verification.

| Wave | Acceptance | Scope and next gate |
| --- | --- | --- |
| 1: A001–A010 | 10 accepted; transition approved | Engineering foundation and governance |
| 2: A011–A020 | 10 accepted; transition approved | Numerical, architecture, temporal and provenance research |
| 3: A021–A030 | 10 accepted; transition approved | Data, CPU training, recovery and evidence |
| 4: A031–A040 | 10 accepted; transition approved | Spatial models, interpolation and evaluation |
| 5: A041–A050 | 10 accepted; handoff ready for review | Advanced spatial candidates, objectives and evidence audit; transition approval is still pending |
| 6–10: A051–A100 | 50 pending | Temporal models, runtime, renderer/SDK, robustness and final audits |

Canonical state is revision 126 with campaign status `running` and zero active assignments. This status does not imply a worker or unattended service is running. Three actual independent review/reproduction workers were launched for this milestone verification; historical eighty-worker plans and dispatch counts remain in their original [dispatch records](.agents/reports/dispatch/).

## Current capability

The data toolkit validates complete source/license/attribution/content/split records, generates original spatial and analytic temporal fixtures, builds exact native 2×/4× pairs, and loads aligned CPU tensors. The training engine performs real FP32 updates and supports accumulation, cancellation, immutable histories and atomic pickle-free checkpoints. Tested resume restores model and optimizer state, RNG and the committed sample cursor exactly within the recorded CPU environment.

Plain24-R and Res16x3-R are selected experimental spatial architectures. Checkpoint-backed full-frame and halo-tiled inference validates complete model/run/manifest/input identities, and tested learned paths agree at both native scales. Four additional architecture families, fixed-feature/edge losses, artifact diagnostics and bounded comparisons are accepted as experimental implementations and diagnostics. The independent A050 audit supports no model promotion. Analytic temporal fixtures are available; temporal reconstruction itself remains pending.

The installable Python core and the native buffer SDK are separately verified. The SDK validates C/C++ image-buffer layouts and advertises only implemented capabilities. It does not process pixels or run neural inference. Historical CPU software-Vulkan enumeration establishes preparation, without shader dispatch, physical-GPU correctness or acceleration evidence.

There is no accepted useful-quality trained model, temporal backend, real-time runtime, renderer, game integration or supported GPU matrix. Implementation acceptance and model quality remain distinct.

## Fresh verification

The [complete CPU regression receipt](.agents/reports/audits/milestone50_integrated.json) records **701 passing tests and 3,396 passing subtests** in 75.91 seconds, Ruff checks and repository validation. Two skips are explicit: this host denies Unix sockets required for Torch tensor file-descriptor sharing, and the optional JSON Schema validator is absent from the isolated pinned environment. The [existing Ubuntu CI run](https://github.com/mirzotipi-wq/Repixel/actions/runs/46812099584) passed all three Python jobs on the same public source; local Debian results are not described as Ubuntu execution.

Independent milestone reviews verify acceptance bindings, the actual data-to-image workflow, architecture evidence, and native/package installation. The [milestone report](docs/MILESTONE_50.md) records their exact tests, original-data optimizer updates, immutable result identities, source versions and limits. Checkpoint recovery and failure behavior remain part of the complete regression suite. All prior source-bound results remain in the audit and handoff archives.

## Current gate and resources

The [Wave 5 handoff](.agents/reports/handoffs/wave_05_context.md) includes A041–A050 and a complete frozen revision-126 archive. It is `ready_for_review`; no `.agents/reports/waves/05_audit.json` exists. Starting Wave 6 requires a distinct review of this handoff, its source/context bindings and next-wave inputs. This milestone verification neither starts pending assignments nor grants transition approval.

The reviewed continuation retains the original campaign clock, **86,400 total wall seconds**, **28,800 cumulative owned-local command seconds**, three-worker assignment concurrency, and unchanged context caps. The [renewal review](.agents/reports/audits/session_d483_continuation_final_review.json) and canonical migration records preserve the prior policy and usage. API/GPU allowances remain zero. External/session usage is unknown; local ledger totals do not measure that usage. Inspect remaining budget at any future allocation; verification, pauses and acceptance do not reset it.

| Record | Meaning |
| --- | --- |
| `.agents/state/project_state.json` | Authoritative attempts, report snapshots/reviews, policy, original clock and local accounting |
| `.agents/config/agent_registry.yaml` | Planned scopes, dependencies and acceptance criteria |
| `.agents/state/capability_matrix.json` | Source-bound assessment of narrow implemented capabilities, distinct from task acceptance |
| `.agents/reports/agents/` and `.agents/reports/audits/` | Actual author evidence and independent decisions |
| `.agents/reports/handoffs/` | Preserved wave archives, contexts and closeouts |
| `.agents/reports/dispatch/` | Actual worker dispatch separately from planned workers and accepted assignments |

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
