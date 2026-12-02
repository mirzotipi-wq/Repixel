# RePixel

RePixel is a Linux research project building vendor-independent neural graphics upscaling. The implemented workflow generates original test data, trains small CPU models, saves and resumes checkpoints, reconstructs images at native 2×/4×, and evaluates their outputs against interpolation baselines.

## Verified milestone

**53/100 assignments accepted.** A001–A053 have completed reports and independent acceptance. The continuation toward 70 is implementing temporal reconstruction and the native inference runtime. The [canonical state](.agents/state/project_state.json), [current status](PROJECT_STATUS.md) and [independent reviews](.agents/reports/audits/) bind each acceptance to actual source and verification.

A fresh checkout of `c660d06` passed **701 tests and 3,396 subtests**, with two explicitly recorded environment/dependency skips. Three independent workers reviewed acceptance integrity, reproduced the image pipeline and architecture comparison, and verified native/package installation. The existing public source passed all three [Ubuntu 24.04 Python CI jobs](https://github.com/mirzotipi-wq/Repixel/actions/runs/46812099584). Every result remains bound to its tested source; subsequent checks are recorded separately.

The [Wave 5 transition review](.agents/reports/waves/05_audit.json) is approved. A051–A053 add owned history/accumulation, strict motion reprojection and optional bounded translation flow. A054/A055/A058 are in progress; the remaining temporal composition and runtime assignments are unaccepted. Historical requests and actual worker counts remain in the [dispatch records](.agents/reports/dispatch/); planned workers are never counted as executed work.

`main` is the only repository branch. Implementation changes use scoped detached worktrees, independent review, and testing before publication.

## What works now

| Subsystem | Verified scope |
| --- | --- |
| Campaign governance | Persistent attempts and report snapshots, independent acceptance, dependency/scope gates, bounded execution and reviewed handoffs |
| Data and provenance | Original synthetic images/sequences, source/license/content identity, split-leakage rejection, exact 2×/4× box-mean degradation and aligned augmentation |
| CPU training and recovery | Real FP32 updates, accumulation, bounded execution, immutable history, and pickle-free checkpoints restoring model, optimizer, RNG and data cursor |
| Selected spatial models | Plain24-R and Res16x3-R at native 2×/4×, including nonzero learned-path tests and exact same-environment resume |
| Experimental architectures | Residual-dense, channel-attention, window-transformer and multiscale models with explicit configurations and ablations |
| Image inference | Checkpoint-backed full-frame or halo-tiled reconstruction with input and checkpoint identity checks |
| Evaluation | Bilinear, Keys bicubic and Lanczos-3 controls; unclipped linear-SDR PSNR/SSIM; edge/artifact diagnostics and bounded architecture comparisons |
| Installable Python core | Source distribution and wheel, the reusable modules, and installed-core functional checks outside the checkout |
| Temporal components | Owned state/reset contracts, bounded accumulation, strict backward-UV history sampling and optional no-download global translation estimation; full sequence integration remains in progress |
| Native SDK | C/C++ buffer-layout validation, capability flags, and an installed CMake package verified with separate C and C++ consumers |

The [milestone report](docs/MILESTONE_50.md) links the executable checks and retained evidence. The [capability assessment](.agents/state/capability_matrix.json) rates each narrow subsystem separately.

## Run the complete CPU example

Use Python 3.12+ on Linux. Ubuntu 24.04 is the CI target. From the repository root, install the pinned CPU profiles:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements/dev.txt -r requirements/torch-support.txt
python -m pip install --no-deps -r requirements/torch-cpu.txt
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
```

Run the bounded original-data example with a new output directory:

```bash
PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python benchmarks/spatial.py \
  --output-dir outputs/spatial-demo-001 \
  --expected-protocol-hash cdfc1645decd0ba8990179440fa9ff82feef721849dd5756f51d2bebece620b9
```

This generates original fixtures, performs **eight real optimizer updates** across two models and two scales, loads the resulting checkpoints, and writes **20 per-image evaluation records** plus raw outputs, source manifests, configurations and training histories. It preserves artifacts and refuses to overwrite an existing result directory. See [Benchmarks](BENCHMARKS.md) for the fixed protocol and measurement limits, [Training](TRAINING.md) for custom manifests and resume, and [the inference CLI](inference/spatial.py) for checkpoint-backed image reconstruction.

The training, inference and benchmark command-line programs are checkout tools. The wheel contains the reusable `repixel` core; it does not bundle the repository campaign or research command-line programs.

To check the implementation and acceptance records:

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m pytest -q -ra
python -S scripts/validate_repository.py all
python .agents/orchestration/orchestrator.py status --state-dir .agents/state
python .agents/orchestration/orchestrator.py audit --state-dir .agents/state
```

## What this milestone establishes

The existing numerical and recovery paths execute end to end on bounded original CPU fixtures. **There is no released useful-quality trained model, temporal reconstruction backend, real-time Vulkan inference, renderer, or game integration.** The native SDK currently validates buffers; it does not process image pixels. Historical software-Vulkan device enumeration establishes environment preparation only.

The repeated architecture comparison still supports **no model promotion**: every trained 2× candidate worsened held-out distortion relative to bilinear in this tiny experiment, and 4× differences stayed below 0.001 dB. Two optimizer updates and two analytic test-image families cannot establish general reconstruction quality, deployment performance, or superiority over another upscaler. Learned perceptual scores remain unavailable without approved dependencies and weights.

## Continue the project

Read [AGENTS.md](AGENTS.md), [Project status](PROJECT_STATUS.md), [Handoff](HANDOFF.md), and [Next wave](NEXT_WAVE.md) before new work. Preserve accepted evidence and the current campaign; do not initialize replacement state. The [roadmap](ROADMAP.md) describes the remaining temporal, runtime, integration, robustness and final-audit work.

| Need | Source |
| --- | --- |
| Verify the 50-assignment milestone | [Milestone evidence](docs/MILESTONE_50.md) |
| Build, test and install | [Development](DEVELOPMENT.md) |
| Numerical conventions and provenance | [Implementation contract](research/implementation_spec.md), [license register](research/license_register.json) |
| Training and evaluation | [Training](TRAINING.md), [Benchmarks](BENCHMARKS.md), [experiment history](experiments/README.md) |
| Limitations and follow-up work | [Known issues](KNOWN_ISSUES.md), [Technical debt](TECHNICAL_DEBT.md), [Roadmap](ROADMAP.md) |
| Historical acceptance and verification | [Worker reports](.agents/reports/agents/), [independent audits](.agents/reports/audits/), [wave handoffs](.agents/reports/handoffs/) |

## License

Original project code and original generated fixtures are [Apache-2.0](LICENSE). External papers, dependencies, datasets and weights retain their own terms. Consult the [third-party policy](third_party/README.md) and [license inventory](third_party/licenses.json) before acquisition or redistribution. No external dataset or pretrained model is bundled.
