# RePixel

RePixel is a Linux research project building vendor-independent neural graphics reconstruction. It currently provides an auditable engineering system and executable data, CPU training and checkpoint-backed inference. Ubuntu 24.04 is the CI target; local host details are recorded with each result.

## Active continuation

**39/100 assignments accepted.** Twenty distinct continuation workers have been dispatched; nineteen are independently accepted. A031–A036 provide both selected CPU spatial models, reconstruction layers, interpolation baselines, explicit PSNR/SSIM and a gated optional perceptual adapter. A037 adds genuine bounded spatial training and exact checkpoint resume. A038 adds verified checkpoint-backed CPU inference with learned receptive-field tiling. A039 records fixed original-image measurements and CPU public-API timings; A040 is auditing the complete spatial workflow. A021–A030 provide the accepted original-data/CPU-training/checkpoint/lineage workflow and independently reproduced frozen P0 results. The complete Wave 3 handoff and next-wave contexts have independent transition approval. Canonical state is authoritative for subsequent progress; registration, dispatch, authored completion and independent acceptance remain different records.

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
| Spatial reconstruction primitives | CPU FP32 residual head and exact shuffle phases, plus NumPy bilinear/Keys-cubic/Lanczos-3 with explicit numerical conventions |
| Checkpoint image inference | Trusted complete identities, strict CPU FP32 weights, native 2x/4x full or halo-tiled output, explicit input provenance and unclipped raw artifacts |
| Spatial metrics | Explicit linear-SDR contracts, unclipped pooled PSNR and named Gaussian-window SSIM; JSON-safe exact reconstruction and unavailable results |
| Optional perceptual evaluation | Explicit LPIPS dependency/provenance and transfer checks; real weights remain unavailable and no perceptual score is claimed |
| Controlled spatial evaluation | Fixed original train/test identities, both models and three baselines at native 2x/4x, measured per-image PSNR/SSIM and raw CPU timings with explicit comparison limits |
| Native SDK foundation | C/C++ CPU buffer-layout validation and explicit capability flags; no native image processing yet |

There is no released trained RePixel model, useful reconstruction-quality result, temporal reconstruction backend, real-time Vulkan inference, renderer, or game integration at this checkpoint. Tiny original-data CPU training establishes numerical behavior, checkpoint compatibility and recovery plumbing. It does not establish image quality or hardware performance.

## Verified checkpoints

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
