# RePixel

RePixel is a Linux research project building vendor-independent neural graphics reconstruction. It currently provides an auditable engineering system and executable data, CPU training and checkpoint-backed inference. Ubuntu 24.04 is the CI target; local host details are recorded with each result.

## Active continuation

**48/100 assignments accepted.** A001–A048 have independent report-bound acceptance. Wave5 now includes four experimental model families, corrected fixed-feature loss diagnostics, signed edge objectives, reference-aware artifact screens and bounded architecture search. A049 is implementing the matched comparison; A050 awaits that dependency. The [Wave 4 transition](.agents/reports/waves/04_audit.json) remains approved. Canonical state distinguishes dispatch, authored completion and acceptance.

The renewed eighty-agent request starts from forty accepted assignments: sixty new assignment workers and twenty independent review/support workers are planned. Nine assignment workers and seven review/support workers have actually been spawned at this checkpoint. Eight new assignments are accepted; A049 is active. The [session dispatch record](.agents/reports/dispatch/session_20261202_80.json) records actual execution separately from planned totals.

`main` is the only repository branch. Each worker uses a scoped detached checkout; tested changes receive an independent report-bound review before integration. The original twenty-assignment pause and previous research/foundation evidence remain preserved in the [wave closeouts](.agents/reports/handoffs/).

## Implemented capabilities

| Subsystem | Executable scope |
| --- | --- |
| Campaign governance | Persistent state, dependency/scope scheduling, independent report acceptance, bounded context and reviewed wave handoffs |
| Trusted local execution | Pinned resources, durable reservations/settlement, cancellation and explicit recovery; external/session usage remains unmeasured |
| Data identity and acquisition | Approved original-local acquisition checks, exact content hashes, source/license/attribution validation and split-leakage rejection |
| Synthetic data | Original bounded spatial patterns and analytic translating scenes with known motion, depth and visibility |
| Paired loading | Exact native 2x/4x box-mean degradation, aligned augmentation, optional CPU Torch datasets, batching and reproducible workers |
| CPU training | Real FP32 optimizer updates, weighted gradient accumulation, cooperative cancellation/deadlines and accurate failure counts |
| Checkpoint recovery | Bounded pickle-free atomic files with model/optimizer/scheduler/RNG/cursor and source/config/manifest identities; exact CPU resume tests |
| Experiment history | Immutable planned/running/terminal records, measured clock domains, actual steps and parent checkpoint lineage |
| Selected spatial models | Native 2x/4x Plain24-R and Res16x3-R with complete configurations, exact parameter counts, original numeric references and real tiny optimizer updates |
| Advanced spatial candidates | Residual-dense with connectivity ablation, channel attention with matched common weights, bounded 4x4 window attention, and aligned fine/half/quarter multiscale fusion; strict native2x/4x configs and original CPU verification |
| Spatial reconstruction primitives | CPU FP32 residual head and exact shuffle phases, plus NumPy bilinear/Keys-cubic/Lanczos-3 with explicit numerical conventions |
| Checkpoint image inference | Trusted complete identities, strict CPU FP32 weights, native 2x/4x full or halo-tiled output, explicit input provenance and unclipped raw artifacts |
| Spatial metrics | Explicit linear-SDR contracts, unclipped pooled PSNR and named Gaussian-window SSIM; JSON-safe exact reconstruction and unavailable results |
| Optional perceptual evaluation | Explicit LPIPS dependency/provenance and transfer checks; real weights remain unavailable and no perceptual score is claimed |
| Controlled spatial evaluation | Fixed original train/test identities, both models and three baselines at native 2x/4x, measured per-image PSNR/SSIM and raw CPU timings with explicit comparison limits |
| CPU software Vulkan preparation | A private Mesa lavapipe driver enumerated one CPU software device and a compute-capable queue family; logical-device creation and shader dispatch remain untested |
| Native SDK foundation | C/C++ CPU buffer-layout validation and explicit capability flags; no native image processing yet |

The [fresh private native preparation receipt](.agents/reports/benchmarks/environment-native-refresh.json) records authenticated compiler/validator/header/loader setup and CPU-driver enumeration only. It provides no physical-GPU, shader-correctness or acceleration evidence.

There is no released trained RePixel model, useful reconstruction-quality result, temporal reconstruction backend, real-time Vulkan inference, renderer, or game integration at this checkpoint. Tiny original-data CPU training establishes numerical behavior, checkpoint compatibility and recovery plumbing. It does not establish image quality or hardware performance.

## Verified checkpoints

Independent reviews now cover [edge evidence](.agents/reports/audits/review06-loss-evidence.json), [artifact images](.agents/reports/audits/reproduction-A047-integrity.json) and [bounded search](.agents/reports/audits/reproduction-A048-integrity.json). Root passed28artifact tests/126subtests and19search tests/41subtests; the distinct edge reviewer passed20tests/32subtests. All30artifact images,20rational MSEs and10pixelwise mitigation transforms were independently verified. Both8-trial search receipts and historical sources reconstruct exactly, and their datasets remain separate. No candidate was promoted. The preceding45-assignment checkpoint passed [Ubuntu CI run46802598535](https://github.com/mirzotipi-wq/Repixel/actions/runs/46802598535); its result is source-bound and does not cover these subsequent modules.

A044 multiscale fusion is independently approved with ten focused tests,294 subtests and460 additional cross-model probes across18 configurations. A045 corrected acquisition and measurement precision after review: an independent144-update reproduction matches every non-timing field of the worker receipt, including final states. All tested4x trained loss variants still worsen held-out distortion versus their initial bilinear output. These tiny diagnostic results support no quality promotion. See [model crosschecks](.agents/reports/audits/wave05-model-crosschecks.json), [A045 review](.agents/reports/audits/review-A045-continuation.json) and [corrected reproduction](.agents/reports/audits/reproduction-A045-corrected.json).

The public43-assignment checkpoint also passed [Ubuntu CI run46800382294](https://github.com/mirzotipi-wq/Repixel/actions/runs/46800382294): all three jobs completed, including actual CPU PyTorch testing. The [source-bound receipt](.agents/reports/audits/continuation-hosted-43.json) records job/step outcomes without inferring unseen per-test counts.

The [43-assignment integrated checks](.agents/reports/audits/continuation-43-checks.json) passed **584 tests and 2,515 subtests** at local executable source `bb9d528`, with one explicit AF_UNIX tensor-sharing capability skip and one external dependency deprecation warning. Ruff lint, formatting across **155 files**, and standard-library repository gates passed. These results include independent nonzero-path arithmetic, checkpoint/gradient checks, ablation isolation and attention-padding tests; they do not establish useful trained quality or GPU performance.

The refreshed public forty-assignment source `b0f0ea6` also passed a fresh [local CPU reproduction](.agents/reports/audits/continuation-refresh-40-checks.json) and [Ubuntu CI run46795756735](https://github.com/mirzotipi-wq/Repixel/actions/runs/46795756735). Its earlier538-test/2081-subtest evidence remains separately source-bound.

The integrated local source `278e4f80fd981b723a2739fa2da565ff194345c4` passed **538 tests and 2,081 subtests**, with one explicit AF_UNIX tensor-transport skip because the sandbox denies the required Unix sockets. The same source passed **145 standard-library governance tests**, repository gates and Ruff checks, including formatting checks across **145 files**. The [40-assignment checks](.agents/reports/audits/continuation-40-checks.json) bind the exact commands, source and Debian 13 environment.

The [A040 end-to-end receipt](.agents/reports/audits/a040-root-end-to-end.json) preserves its nine tests and 258 subtests within that integrated run: four training invocations with **eight actual optimizer updates**, eight successful full-frame/tiled inference CLI calls, two real CLI rejection cases and 20 independently checked metric rows. Full-frame and tiled outputs agree exactly on the tested fixtures. The eight-update count belongs to this A040 segment; other training invocations in the full suite remain separate.

The earlier [hosted A039 checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/b12f7095064f7dbd2e160a7943e19ea91bb9941e) passed [Ubuntu 24.04 CI run 46793039268](https://github.com/mirzotipi-wq/Repixel/actions/runs/46793039268): **529 CPU-neural tests and 1,823 subtests**, with only optional JSON Schema validation skipped; 145 governance tests and lint/format checks passed. That hosted receipt covers the A039 source. The newer A040 results above are separately recorded local evidence.

The [38-assignment checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/90c79f163a0682fa865ab814d9e84f26b18cb760) passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46790389747): **510 CPU-neural tests and 1,779 subtests**, with only optional JSON Schema validation skipped; 145 governance tests and lint/format checks passed. This source includes accepted training, inference and the reviewed CNN scale correction. A039 benchmark results are separately source-bound in its independent review and final-run receipt.

The [twenty-nine-assignment source checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/06b18bb74f34e37afa4b2b43c3b3caf342d097b4) passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46775810546): standard-library governance, lightweight references, and actual CPU PyTorch tests. The CPU-neural job passed **339 tests and 753 subtests**, with only the optional JSON Schema validator skipped. Actual multiprocess tensor loading ran on that hosted runner. Source-bound results live in [CI evidence](.agents/reports/audits/continuation-hosted-ci.json).

The new thirty-assignment integrated local source passed **340 tests and 753 subtests**, with one explicit AF_UNIX tensor-transport skip caused by the sandbox. Standard-library governance passed 145 tests. Independent P0 reproduction performed exactly twelve scalar updates, matched uninterrupted/repeated/resumed state and predictions, preserved parent history, and verified cleanup. It measured 4.035 seconds supervisor wall and 338,976,768 bytes child peak RSS. These are CPU plumbing checks. [Continuation checks](.agents/reports/audits/continuation-30-checks.json) retain the exact source, commands, environment and limits. That published runtime source subsequently passed Ubuntu CI run 46779794269: 340 CPU-neural tests and 753 subtests, with only optional JSON Schema validation skipped. A subsequent report-format correction and stricter standard-library array validation preserve all runtime source hashes; their five focused tests and governance checks are separately recorded.

The [corrected thirty-assignment checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/b90ca21ae39b00c341839b1c46205a81fe073663) also passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46782098513): **345 CPU-neural tests and 783 subtests**, with only the optional JSON Schema validator skipped; 145 standard-library governance tests and all lint/format checks passed. This includes the five report-correction regressions. The source-bound receipt distinguishes this result from earlier checkpoints.

The [spatial-primitives checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/d9ef60a009662b04d99e454f8704181327698265) passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46785808741): **413 CPU-neural tests and 1,208 subtests**, with only optional JSON Schema validation skipped; 145 governance tests and all lint/format checks passed. That source includes A033–A035, before the subsequently accepted model/perceptual components. Their focused independent results remain separately bound in the coordinator reviews.

The [36-assignment checkpoint](https://github.com/mirzotipi-wq/Repixel/commit/8913a9eb99b71981f4a3dee32cffcfaa61a4e119) passed [Ubuntu CI](https://github.com/mirzotipi-wq/Repixel/actions/runs/46787103626): **472 CPU-neural tests and 1,623 subtests**, with only optional JSON Schema validation skipped; 145 governance tests and lint/format checks passed. That source precedes the separately reviewed CNN enum-scale correction and A037 training integration.

## Work with the repository

Use Python 3.12 or newer and the pinned dependency profiles in [Development](DEVELOPMENT.md). NumPy/Pillow support lightweight references; PyTorch is optional for neural/training execution. No external dataset or pretrained weight is acquired implicitly.

```bash
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
python3 -m unittest discover -s .agents/tests -p 'test_*.py' -v
```

For implementation work, read [AGENTS.md](AGENTS.md), [Handoff](HANDOFF.md), and the exact registry assignment. Do not initialize replacement state when an existing campaign is present. See [Training](TRAINING.md), [experiment tracking](experiments/README.md), and [synthetic data](datasets/synthetic/README.md) for API contracts and limitations.

## Project memory

| Need | Source |
| --- | --- |
| Actual acceptance and capability | [Project status](PROJECT_STATUS.md), canonical state, worker reports and independent reviews |
| Continue the current work | [Handoff](HANDOFF.md), [Next wave](NEXT_WAVE.md), [continuation record](docs/CONTINUATION_80.md) |
| Numerical and provenance specifications | [Research](RESEARCH.md), [implementation contract](research/implementation_spec.md), [license register](research/license_register.json) |
| Experiments and evaluation | [Training](TRAINING.md), [Benchmarks](BENCHMARKS.md), [experiment history](experiments/README.md) |
| Boundaries and remaining work | [Security](SECURITY.md), [Known issues](KNOWN_ISSUES.md), [Technical debt](TECHNICAL_DEBT.md), [Roadmap](ROADMAP.md) |

There is no configured external LLM provider or recurring execution service. Current independent workers are explicitly launched by the coordinator in this session. Trusted child programs retain their normal account permissions; the repository orchestrator is not a filesystem, network, GPU or billing sandbox.

## License

Original project code and original generated fixtures are [Apache-2.0](LICENSE). External papers, dependencies, datasets and weights retain their own terms. Consult the [third-party policy](third_party/README.md) and [license inventory](third_party/licenses.json) before acquisition or redistribution. No external dataset or pretrained model is bundled.
