# Next implementation wave and entry gates

## Final session checkpoint — 2026-12-01

**20/100 assignments accepted; campaign paused for the pinned wall-budget boundary.** A019 integrated specification is accepted. A020 independent research audit is accepted. Wave2 handoff transition is **approved; dispatch remains blocked by resources**. No Wave3 task started. Read the [session closeout](.agents/reports/handoffs/wave_02_closeout.md) for actual counts, evidence and continuation gates. Earlier dated18-assignment paragraphs below describe their historical checkpoint and are superseded by this notice. [PR #1](https://github.com/mirzotipi-wq/Repixel/pull/1) is merged into `main`, the only repository branch. The reviewed work and its commit history are preserved. See the [main integration record](docs/MAIN_INTEGRATION.md).

## Finish Wave 2 first

The foundation is accepted; see its [closeout](.agents/reports/handoffs/wave_01_closeout.md). At documentation source `c3655bdf38b5228547e72258d1b494facad8ef0a` on 2026-12-01, seven research topic studies and license coverage are accepted. A019's integrated experiment plan and A020's independent audit still gate research-wave completion. Consult canonical state for later decisions.

Before A021–A030 dispatch, require accepted A019/A020 evidence, a complete Wave 2 archive, a separately reviewed concise context with verified full-archive hash/source revision, unchanged context caps, and sufficient authorized resources. The pinned one-hour wall clock began 21:00:16 UTC; ordinary pause/resume or a new campaign does not renew it. [Handoff](HANDOFF.md) explains the required authorization and reviewed policy migration at exhaustion.

## A021–A030: proposed implementation instructions

These descriptions follow the checked-in registry. A019/A020 findings may justify reviewed refinements before execution; they do not silently change another worker's scope.

| Assignment | Implement | Acceptance evidence |
| --- | --- | --- |
| A021 — Acquisition | Manifest-driven, explicitly requested downloads | Dry-run makes no network call; opt-in acquisition rejects checksum errors, unsafe archives and missing license metadata |
| A022 — Provenance and splits | Licensed artifact manifests and deterministic train/validation/test partitions | Source, attribution, checksum and split identity recorded; duplicate content and split leakage detected |
| A023 — Paired degradation | Deterministic HR/LR pair generation under the research conventions | Aligned 2x/4x fixtures with valid dimensions; source, seed and degradation parameters preserved |
| A024 — Synthetic sequences | Bounded images and motion sequences with known depth/vectors | Seeded edges, textures, occlusions and translating objects reproduce exact ground truth; no real-game equivalence claim |
| A025 — Loaders and augmentation | Optional PyTorch loaders and aligned paired transforms | HR/LR and vector geometry preserved; CPU tests cover seeds, batches, corrupt data and missing optional dependencies |
| A026 — Training loop | Bounded optimizer updates, accumulation and explicit precision/device controls | Real CPU updates with finite loss; configurable batches/accumulation; unsupported precision rejected clearly |
| A027 — Checkpoints | Atomic model/optimizer/scheduler/RNG/configuration saves and resume | Interrupted writes preserve the last valid checkpoint; corrupt inputs rejected; resumed CPU control matches declared tolerance |
| A028 — Experiment lineage | Local run/config/commit/data/timing/metric records | Planned/running/failed/completed states and actual steps remain distinct; resume preserves immutable prior measurements |
| A029 — Reproducibility and presets | Deterministic controls and documented memory presets | Two seeded CPU runs agree within stated tolerances; nondeterminism disclosed; memory estimates labeled and GPU expense authorized |
| A030 — Independent acceptance | Clean-checkout dataset/training/resume audit | Synthetic CPU workflow creates a valid checkpoint and traceable record; license gaps, leakage and unsupported hardware claims block acceptance |

## Evidence boundary

[Research](RESEARCH.md) supplies the current specifications and license decisions. No acquisition is implied by reading a source, citing a paper, or accepting its research note. Record the exact data/weight license and checksum before an explicitly approved download.

Future CPU smoke training would establish bounded plumbing and optimizer behavior, not useful reconstruction quality. Held-out quality, temporal stability, hardware compatibility and latency need their own [training](TRAINING.md) and [benchmark](BENCHMARKS.md) evidence. No implementation or completed Wave 3 assignment is claimed by this plan.
