# RePixel

RePixel is a Linux research project working toward vendor-independent neural graphics reconstruction. Its current foundation is an auditable engineering campaign system: persistent state, dependency-aware task selection, bounded local command utilities, and evidence-based review. The Python graphics package is an initial package boundary; it is not yet a trained upscaler.

**There is no released trained model, validated image-quality result, real-time Vulkan inference engine, or demonstrated comparison with DLSS, FSR, or XeSS.** These are research and engineering objectives. See [Project status](PROJECT_STATUS.md) for the evidence boundary and [Roadmap](ROADMAP.md) for promotion criteria.

## What the foundation does

- Initializes a registry of 100 planned assignments in ten waves without counting registration as execution.
- Stores a canonical campaign snapshot and records allocations, reports, reviews, interruptions, and resumptions.
- Selects dependency-ready assignments with nonoverlapping declared write scopes; accepted work requires a distinct reviewer and supporting evidence.
- Provides a local subprocess utility with explicit timeout and output bounds, and a separate resource-reservation utility.
- Keeps human-readable reports paired with structured JSON so later sessions can inspect decisions and continue work.

The campaign CLI has **no configured external LLM provider and no automatic recurring execution**. Starting a campaign changes its state; claiming a task reserves an assignment. The coordinator must actually start workers through an available execution environment and preserve their evidence. The subprocess and budget utilities are separate interfaces; their existence does not establish a fully integrated autonomous service. [Architecture](ARCHITECTURE.md) explains these boundaries.

## First checks

Use Python 3.12 or newer on Linux. Ubuntu 24.04 LTS is the required development and CI target. The development host must be identified separately from that target.

```bash
python3 --version
python3 .agents/orchestration/orchestrator.py --help
python3 -m unittest discover -s .agents/tests -p 'test_*.py' -v
```

These orchestration commands use the standard library. Package installation, optional machine-learning dependencies, native build commands, and a disposable campaign walkthrough are in [Development](DEVELOPMENT.md).

For an existing campaign, inspect its state before changing it:

```bash
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
```

A missing state directory means there is no initialized local campaign at that path. Follow the initialization instructions in Development; do not replace an existing checkpoint with an empty campaign.

## Where to continue

| Need | Start here |
| --- | --- |
| Understand implemented interfaces and trust boundaries | [Architecture](ARCHITECTURE.md) |
| Set up, test, or build on Ubuntu 24.04 | [Development](DEVELOPMENT.md) |
| Pick up the latest session | [Handoff](HANDOFF.md), then [Next wave](NEXT_WAVE.md) |
| Assess implemented capability | [Project status](PROJECT_STATUS.md) and actual campaign state |
| Plan an experiment | [Research](RESEARCH.md), [Training](TRAINING.md), [Benchmarks](BENCHMARKS.md) |
| Find limitations and cleanup work | [Known issues](KNOWN_ISSUES.md), [Technical debt](TECHNICAL_DEBT.md) |
| Contribute a scoped change | [Contributing](CONTRIBUTING.md) and [engineering contract](AGENTS.md) |
| Understand the complete requested campaign | [Campaign requirements](docs/CAMPAIGN_REQUIREMENTS.md) |

The assignment registry is a plan. The authoritative state at `.agents/state/project_state.json`, accepted reports, independent reviews, and commit history establish what actually happened. Session-specific counts belong in those records, not in a static headline.

## License

Original project code is licensed under [Apache-2.0](LICENSE). Datasets, papers, third-party implementations, pretrained weights, and generated assets require their own provenance and license decisions. The project license does not relicense those materials. No dataset or pretrained model is bundled by this foundation.
