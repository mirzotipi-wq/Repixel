# Project status

## Accepted foundation milestone

Wave 1 has passed independent implementation and actual handoff/context review. See the [dated closeout](.agents/reports/handoffs/wave_01_closeout.md) for exact evidence, hashes and limits. Later research execution is recorded in live state; this milestone does not claim later-wave completion.

## Combined foundation and acceptance boundary

RePixel now implements a local engineering foundation, including persistent campaigns, explicit bounded command execution, report/review gates, context/handoff tools, proposal-only improvement, and native CPU buffer validation. It does not implement a neural upscaler, trained checkpoint, temporal reconstruction, Vulkan inference, or renderer.

This refresh starts from `2489308fd91aa8060bf668903b1b1b2c649721cd` and documents the A009 local-adapter source at `5ed21b3e57e6950def941f574ed260e6b8ba0bd5` for integration. Worker evidence must remain tied to its tested revision. The coordinator closeout records the subsequent successful combined validation, A010 audit and actual handoff approval. These establish Wave 1 completion within its narrow scope, not production maturity.

## Authoritative progress records

| Record | Meaning |
| --- | --- |
| `.agents/config/agent_registry.yaml` | Planned identities, scopes, dependencies, and acceptance criteria |
| `.agents/state/project_state.json` | Canonical task history, reports/reviews, pinned policy, and local execution ledger |
| `.agents/reports/agents/NNN.json` and `.md` | Preserved author evidence; inspect matching independent reviews |
| `.agents/reports/audits/` | Findings and accepting reviews tied to actual changes and results |
| `.agents/reports/handoffs/` | Full wave evidence plus a separately reviewed concise context handoff |
| `export-state` output | Reproducible, nonauthoritative task/agent/wave views carrying the source revision and digest |

Use `python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state` for current counters. Registered identities, allocated attempts, observed local commands, submitted independent-worker reports, and accepted assignments are different measures. No static live count is maintained here. State exports do not infer capability or maturity.

## Implemented scope and limits

| Subsystem | Current implementation | Acceptance boundary |
| --- | --- | --- |
| Campaign, scheduling, reports/reviews | Durable snapshots, dependency/wave/scope gates, preserved reports, independent promotion | Local trusted workflow; identities remain attestations |
| Local execution and accounting | [Adapter](.agents/orchestration/execution_adapter.py): `run-local`, pinned policy, locked durable reservations/settlement, cancellation and `recover-local` | Owned local process time only; combined independent acceptance is recorded in the Wave 1 closeout |
| Derived views | [Export implementation](.agents/orchestration/state_views.py): deterministic task, agent, and wave JSON with common source revision/hash | Each file is replaced atomically; consumers must reject mixed-revision bundles |
| Context and handoffs | Bounded repository sources and full prior-handoff inclusion | ADR0002's actual concise handoff and ten contexts passed independent review under unchanged caps |
| Improvement tools | Evidence inspection, deterministic proposals and regression comparison | No activation API, provider dispatch, or modification of model weights |
| Native C/C++ contract | Version/capability queries and image-buffer size/layout validation | No pixel processing, neural inference, or Vulkan execution |
| Python graphics package | Namespace, version, dependency metadata | No model, data loader, training, export, or reconstruction API |
| Neural, temporal, GPU and renderer subsystems | Not implemented — maturity level 0 | No quality, performance, or vendor-support claim |

The capability matrix records narrow evidence-based ratings: tested engineering interfaces can reach level4 while all unimplemented graphics remain level0. A complete assignment campaign would still not establish production readiness.

## Validation and environment

The [A009 branch report](.agents/reports/agents/009.md) records 139 pytest tests with 105 subtests, 126 standard-library tests, and passing Ruff checks. These are branch results, not a final combined test total. The [A006 follow-up](.agents/reports/audits/A006-dependency-audit-followup.md) records nine focused tests for exact advisory coverage and the Pillow 13.0.0 MIT-CMU label. The [A008 security review](.agents/reports/audits/foundation_security.md) and [raw advisory result](.agents/reports/audits/dependency-audit.json) record a complete 22-pin scan with no known advisories at its observation time; this does not certify source security or future dependency safety.

Historical hosted Python/native passes and the governance failure caused by a then-missing SECURITY.md remain tied to the named run/commit in the [coordinator integration record](.agents/reports/audits/coordinator-foundation-integration.md). They do not validate later changes. Optional neural/shader jobs without corresponding source do not establish neural or shader execution.

The [current CPU record](.agents/reports/benchmarks/environment-current-cpu.json) identifies Debian 13, Python 3.12.16, PyTorch `2.15.0+cpu`, `cuda_available=false`, and no exposed GPU device paths. Its tensor/interpolation smoke checks are environment evidence only. Ubuntu 24.04 remains the CI target. No neural model was trained and no GPU benchmark was run for that record.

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

## Recovery and publication

The earlier workspace loss remains documented in the [incident record](.agents/reports/audits/workspace_recovery.md); its cause is unknown. Historical hashes and measurements must not be silently recast as current evidence.

The authorized review branch is `work/repixel-campaign`; `be3c03f8c3ad4ec494dc9358b949445694af3a7e` is a published recovery checkpoint. Main remains unchanged after automatic approval review blocked direct main publication. The coordinator must append final local/published hashes, combined results, accepted review decisions, wave-handoff digests, and the next ready assignment. See [Handoff](HANDOFF.md) and [Next wave](NEXT_WAVE.md).
