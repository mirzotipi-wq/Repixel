# RePixel

## Continuation in progress — 2026-12-01

**28/100 assignments accepted.** Nine of the requested eighty distinct workers have been dispatched. A021–A028 are independently accepted: source and split validation, exact paired degradation, original synthetic fixtures, aligned loading/augmentation, real bounded CPU training, atomic exact-resume checkpoints, and immutable local experiment history. Seed controls and resource presets are in progress, followed by a clean-checkout integration audit. The reviewed continuation preserves the original campaign history. See [continuation method and evidence](docs/CONTINUATION_80.md) and canonical state for live progress. The dated checkpoints below are historical.


## Final session checkpoint — 2026-12-01

**20/100 assignments accepted; campaign paused for the pinned wall-budget boundary.** A019 integrated specification is accepted. A020 independent research audit is accepted. Wave2 handoff transition is **approved; dispatch remains blocked by resources**. No Wave3 task started. Read the [session closeout](.agents/reports/handoffs/wave_02_closeout.md) for actual counts, evidence and continuation gates. Earlier dated18-assignment paragraphs below describe their historical checkpoint and are superseded by this notice. [PR #1](https://github.com/mirzotipi-wq/Repixel/pull/1) is merged into `main`, the only repository branch. The reviewed work and its commit history are preserved. See the [main integration record](docs/MAIN_INTEGRATION.md).

RePixel is a Linux research project working toward vendor-independent neural graphics reconstruction. The current implementation is an auditable engineering foundation: persistent campaigns, dependency-aware scheduling, bounded local command execution, review gates, context/handoff tools, and a small native image-buffer contract.

**There is no released trained model, validated reconstruction-quality result, temporal reconstruction implementation, real-time Vulkan inference engine, or renderer.** The current Python data and CPU training APIs are experimental implementations; complete model training and inference remain pending. See [Project status](PROJECT_STATUS.md) for the implemented scope and [Roadmap](ROADMAP.md) for evidence required to advance it.

## What is implemented

- A registry of 100 planned assignments across ten waves, with allocations, actual execution evidence, and independently accepted work recorded separately.
- Durable canonical campaign state, dependency/scope scheduling, report snapshots, review promotion, interruption, and resumption.
- Explicit `run-local` execution of one trusted argument-vector command with a pinned resource policy, durable reservations, bounded output, cancellation, settlement, and conservative orphan recovery.
- Reproducible task, agent, and wave exports derived from a named canonical revision and hash.
- Bounded repository context, evidence-based handoff helpers, and workflow-improvement proposals that require separate review before activation.
- Original synthetic image and temporal fixtures, exact paired downsampling, source/content hashes, split-leakage checks, and aligned tensor loading/augmentation.
- A bounded CPU training engine with genuine optimizer updates, weighted gradient accumulation, cooperative cancellation/deadlines, and explicit failed-update accounting.
- C/C++ CPU buffer-layout validation and Ubuntu 24.04 CI configuration. The native API does not process images or execute a neural model.

The foundation passed independent implementation and handoff/context review; the [Wave 1 closeout](.agents/reports/handoffs/wave_01_closeout.md) preserves its exact evidence. Seven topic studies and their license review are also accepted and indexed in [Research](RESEARCH.md). A019's integrated experiment specification and A020's independent audit still gate Wave 2 completion; consult live state for subsequent acceptance.

There is **no configured external LLM provider and no automatic recurring execution**. Starting a campaign or claiming a task does not launch an agent. `run-local` observes owned local process time; manual/external worker usage remains unmeasured. Trusted child programs retain their ordinary account permissions: this is not a filesystem, network, GPU, or provider-billing sandbox. [Architecture](ARCHITECTURE.md), [Development](DEVELOPMENT.md), and [Security](SECURITY.md) define these boundaries.

## First checks

Use Python 3.12 or newer on Linux. Ubuntu 24.04 LTS is the required development and CI target; record the actual host separately.

```bash
python3 --version
python3 .agents/orchestration/orchestrator.py --help
python3 -m unittest discover -s .agents/tests -p 'test_*.py' -v
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
```

A missing state directory requires investigation before initialization. [Handoff](HANDOFF.md) supplies continuation commands, and [Development](DEVELOPMENT.md) covers installation, native builds, local execution, and recovery.

## Project memory

| Need | Source |
| --- | --- |
| Actual capability and acceptance | [Project status](PROJECT_STATUS.md), canonical state, reports and reviews |
| Resume or prepare the next wave | [Handoff](HANDOFF.md), [Next wave](NEXT_WAVE.md) |
| Plan research and experiments | [Research](RESEARCH.md), [Training](TRAINING.md), [Benchmarks](BENCHMARKS.md) |
| Inspect limits and decisions | [Known issues](KNOWN_ISSUES.md), [Technical debt](TECHNICAL_DEBT.md), [Lessons](LESSONS_LEARNED.md) |
| Make a scoped contribution | [Contributing](CONTRIBUTING.md), [AGENTS](AGENTS.md), [Campaign requirements](docs/CAMPAIGN_REQUIREMENTS.md) |

The owner authorized [PR #1](https://github.com/mirzotipi-wq/Repixel/pull/1), which is now merged into `main`. The merged review branch was deleted after verifying that its entire history and identical file tree were preserved. Main is the only branch and the destination for future reviewed work. [Handoff](HANDOFF.md) records continuation and the pinned campaign wall-budget boundary; pause/resume or a new campaign must not reset that allowance.

## License

Original project code is [Apache-2.0](LICENSE). Datasets, pretrained weights, papers, dependencies, and other external material retain their own terms. Consult the [third-party policy](third_party/README.md) and [license inventory](third_party/licenses.json) before acquisition or redistribution. No dataset or pretrained model is bundled by this foundation.
