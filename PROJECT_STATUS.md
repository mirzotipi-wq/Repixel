# Project status

## Active continuation

**40/100 assignments accepted.** Twenty distinct continuation workers have been dispatched, and all twenty are independently accepted. A021–A030 provide the original-data/CPU-training/checkpoint/lineage workflow and independently reproduced frozen P0 results. All ten Wave 4 assignments, A031–A040, are accepted: both selected spatial models, reconstruction layers, interpolation baselines, metrics, bounded training, verified checkpoint inference and controlled original-image evaluation. A040 independently validated their bounded end-to-end composition. The full Wave 4 handoff is being prepared; **Wave 5 remains pending an independently approved transition**. The future approval must be recorded in `.agents/reports/waves/04_audit.json`. Canonical state is authoritative for subsequent progress; registration, dispatch, authored completion, assignment acceptance and transition approval remain distinct.

| Wave | State at this checkpoint | Scope |
| --- | --- | --- |
| 1: A001–A010 | Accepted, transition reviewed | Engineering foundation and governance |
| 2: A011–A020 | Accepted, transition reviewed | Numerical, architecture, temporal and provenance research |
| 3: A021–A030 | Ten accepted; transition independently approved | Data, CPU training, recovery and evidence |
| 4: A031–A040 | Ten accepted; transition review pending | Spatial models, interpolation and evaluation |
| 5: A041–A050 | Pending Wave 4 transition approval | Advanced spatial candidates, objectives and evidence audit |
| 6–10: A051–A100 | Pending | Temporal models, runtime, renderer/SDK, robustness and final audits |

## Current capability

The data toolkit validates full source/license/attribution/content/split records, generates original spatial and analytic temporal fixtures, builds exact native 2x/4x LR/HR pairs, and loads/augments aligned tensors. Source identity and runtime-transformed samples remain distinct. External acquisitions remain blocked under the current approved data scope.

The training engine performs real CPU FP32 MSE updates with accumulation, cooperative cancellation and accurate actual-step accounting. Atomic pickle-free checkpoints include model/optimizer/scheduler/RNG, a mid-input-batch cursor, and embedded config/manifest/source identities. Deterministic uninterrupted, repeated and resumed scalar runs agree exactly in the tested environment. Immutable run records preserve terminal state, parent checkpoint lineage, prior measurements, UTC/monotonic timing and explicit unknown usage.

The spatial primitives now implement the frozen zero-initialized reconstruction head, exact pixel-shuffle channel phases, three classical interpolation modes and explicit PSNR/SSIM contracts. Independent focused runs passed 20 helper tests / 132 subtests, 18 baseline tests / 199 subtests and 30 metric tests / 94 subtests. Reports and source-bound coordinator reviews preserve each actual command and numerical limitation; these component results remain separate from the integrated Wave 4 validation below.

Checkpoint-backed inference validates the exact body snapshot, full model/run configuration, training manifest and current input identities. Full-frame and receptive-field-tiled predictions agree in nonzero learned-path tests at both native scales. Independent training-to-inference tests also produce verifiable outputs from actual tiny optimizer updates. These are experimental CPU data, training and inference capabilities. The two fixed model architectures are accepted, while a useful-quality trained model, temporal reconstruction backend, Vulkan inference engine, renderer, and game integration remain unestablished. Analytic motion fixtures are not a temporal reconstruction implementation. Existing C/C++ code still validates buffer layouts rather than processing pixels.

A separate [private software Vulkan preparation](.agents/reports/benchmarks/environment-software-vulkan.json) successfully enumerated the Mesa lavapipe CPU device, reported as llvmpipe with LLVM 19.1.7, and a compute-capable queue family. No logical device, shader dispatch, model execution or physical GPU was tested. This is environment readiness for later bounded software-driver checks, with no GPU correctness or performance claim.

## Verification and evidence

The integrated local source `278e4f80fd981b723a2739fa2da565ff194345c4` passed **538 tests and 2,081 subtests**, with one explicit AF_UNIX tensor-transport skip because the sandbox denies the required Unix sockets. The same source passed **145 standard-library governance tests**, repository gates and Ruff checks, including formatting checks across **145 files**. The [40-assignment checks](.agents/reports/audits/continuation-40-checks.json) bind the exact commands, source and Debian 13 environment.

The [A040 end-to-end receipt](.agents/reports/audits/a040-root-end-to-end.json) preserves its nine tests and 258 subtests within that integrated run: four training invocations with **eight actual optimizer updates**, eight successful full-frame/tiled inference CLI calls, two real CLI rejection cases and 20 independently checked metric rows. Full-frame and tiled outputs agree exactly on the tested fixtures. The eight-update count belongs to this A040 segment; other training invocations in the full suite remain separate.

The earlier [hosted A039 checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/b12f7095064f7dbd2e160a7943e19ea91bb9941e) passed [Ubuntu 24.04 CI run 46793039268](https://github.com/mirzotipi-wq/Repixel/actions/runs/46793039268): **529 CPU-neural tests and 1,823 subtests**, with only optional JSON Schema validation skipped; 145 governance tests and lint/format checks passed. That hosted receipt covers the A039 source. The newer A040 results above are separately recorded local evidence.

The [38-assignment checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/90c79f163a0682fa865ab814d9e84f26b18cb760) passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46790389747): **510 CPU-neural tests and 1,779 subtests**, with only optional JSON Schema validation skipped; 145 governance tests and lint/format checks passed. This source includes accepted training, inference and the reviewed CNN scale correction. A039 benchmark results are separately source-bound in its independent review and final-run receipt.

The [published twenty-nine-assignment checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/06b18bb74f34e37afa4b2b43c3b3caf342d097b4) passed [Ubuntu 24.04 CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46775810546). Its actual CPU PyTorch job passed 339 tests and 753 subtests with only optional JSON Schema validation skipped; hosted tensor multiprocessing ran successfully. Governance passed 145 standard-library tests.

The thirty-assignment local integrated source passed 340 tests and 753 subtests, with one explicit sandbox AF_UNIX tensor-transport skip. Its independent frozen P0 reproduction performed twelve real scalar updates, reproduced final state/predictions exactly, verified immutable parent records, and removed all private artifacts. Supervisor wall was 4.035 seconds and child peak RSS 338,976,768 bytes. The execution host is Debian 13, Python 3.12.16 and CPU Torch 2.15.0+cpu. This does not establish useful image quality, GPU performance or cross-environment reproducibility. [Hosted CI records](.agents/reports/audits/continuation-hosted-ci.json) and [local checks](.agents/reports/audits/continuation-30-checks.json) preserve source boundaries; The published A030 runtime source subsequently passed Ubuntu CI run 46779794269 with 340 CPU-neural tests and 753 subtests; only optional JSON Schema validation was skipped. A separately reviewed A029 metadata correction preserves old snapshots and changes no runtime evidence.

| Record | Meaning |
| --- | --- |
| `.agents/state/project_state.json` | Canonical attempts, report snapshots/reviews, policy, original clock and local accounting |
| `.agents/config/agent_registry.yaml` | Planned scopes, dependencies and acceptance criteria |
| `.agents/reports/dispatch/continuation_80.json` | Genuinely spawned continuation workers; dispatch alone is not acceptance |
| `.agents/reports/agents/` and `.agents/reports/audits/` | Actual author evidence and independent source-bound decisions |
| `.agents/reports/handoffs/` | Full wave archives, concise contexts, source snapshots and closeouts |
| `.agents/reports/audits/continuation-publications.json` | Exact worker-file mappings to accessible GitHub source checkpoints |

The [corrected thirty-assignment checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/b90ca21ae39b00c341839b1c46205a81fe073663) also passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46782098513): **345 CPU-neural tests and 783 subtests**, with only the optional JSON Schema validator skipped; 145 standard-library governance tests and all lint/format checks passed. This includes the five report-correction regressions. The source-bound receipt distinguishes this result from earlier checkpoints.

The [spatial-primitives checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/d9ef60a009662b04d99e454f8704181327698265) passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46785808741): **413 CPU-neural tests and 1,208 subtests**, with only optional JSON Schema validation skipped; 145 governance tests and all lint/format checks passed. That source includes A033–A035, before the subsequently accepted model/perceptual components. Their focused independent results remain separately bound in the coordinator reviews.

The [36-assignment checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/8913a9eb99b71981f4a3dee32cffcfaa61a4e119) passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46787103626): **472 CPU-neural tests and 1,623 subtests**, with only optional JSON Schema validation skipped; 145 governance tests and lint/format checks passed. That source precedes the separately reviewed CNN enum-scale correction and A037 training integration.

## Current gate and limits

All ten Wave 4 assignments are independently accepted. The full Wave 4 archive, source-state snapshot, concise handoff and A041–A050 contexts are being prepared for independent transition review. **Wave 5 is pending** until the future `.agents/reports/waves/04_audit.json` records approval bound to that evidence. Assignment acceptance and the integrated checks do not themselves open the next wave. The previously approved Wave 3 transition remains historical evidence.

The [continuation migration](.agents/config/continuation_20261201.json) preserves the original campaign clock and its 43,200 total wall-second and 14,400 owned-local command-second allowances. Context caps and three-worker concurrency remain unchanged; API/GPU allowances remain zero. [Handoff](HANDOFF.md) gives the active clock and continuation procedure.

External/session token usage, worker compute and billing remain unknown. A zero owned-local ledger charge does not mean zero session resource use. Current acceptance is not a production-readiness claim. The versioned capability matrix is a dated earlier assessment; A097 will reassess all subsystems against the final implementation evidence.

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
