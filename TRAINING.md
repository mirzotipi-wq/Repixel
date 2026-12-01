# Training: prerequisites and future recipe

## Availability

The inspected foundation has no dataset loader, trainable RePixel model, training entry point, downloadable checkpoint, or accepted quality evaluation. Installing the optional PyTorch dependency does not create those features. The historical host had CPU-only PyTorch `2.15.0+cpu`; GPU availability must be checked afresh after recovery.

This document specifies the evidence a future training implementation must produce. It intentionally provides no invented `train.py` command or placeholder checkpoint. Implementation belongs to the registered dataset, training, and spatial-model assignments after their prerequisites are accepted.

## Before acquiring data

Create a provenance manifest before any download. Record source URL, dataset/version identifier, license text or stable license reference, intended use, attribution, redistribution restrictions, file checksums, and the decision approving use. Record the same information for external pretrained weights. The project Apache-2.0 license applies to original code and does not supply missing data or weight permissions.

Define the split rule before training. Keep related source images, nearby frames, and derived crops from leaking across the intended evaluation boundary. Preserve a manifest of exactly which files and transformations define each split. Describe any synthetic generator, seeds, scene assets, renderer version, and output conventions.

## Recipe contract

A future runnable recipe should be a reviewed configuration plus source commit, with these recorded fields:

| Area | Required information |
| --- | --- |
| Data | Manifest/checksum, split, decoding, color domain, valid range, crop/alignment rules |
| Degradation | Scale, kernel or process, order of operations, parameter distributions, randomness |
| Model | Architecture identifier, full parameters, tensor layout, expected dimensions, initialization |
| Objective | Loss components, exact weights, reduction, masking, metric definitions |
| Optimization | Optimizer, schedule, batch size, accumulation, precision, clipping, stopping rule |
| Resources | Device, memory allowance, time/step budget, worker count, authorization if expensive |
| Reproducibility | Seeds, software/hardware versions, deterministic settings and known limitations |
| Checkpointing | Save interval, format version, model and optimizer state, RNG/sampler progress, checksums |
| Evaluation | Held-out manifest, baseline, metric versions, evaluation interval and promotion rule |
| Artifacts | Logs, failures, checkpoint paths, resume command, final result status |

A seed alone is not the complete experiment description. The implementation must disclose which operations and environments were actually checked for reproducibility and which remain uncertain.

## Staged execution once code exists

1. **Data contract checks:** decode a small approved fixture set, verify shapes and ranges, reproduce pair generation, and reject invalid metadata. Do not start with a large download.
2. **Forward/backward smoke check:** run a tiny bounded CPU case, verify finite values and expected tensor shapes, and preserve its result. This tests plumbing only.
3. **Checkpoint/resume test:** compare an uninterrupted controlled run with a stop-and-resume run under the declared reproducibility conditions. Check model, optimizer, schedule, and data-position state as applicable.
4. **Small experiment:** use an approved finite budget and fixed split; record wall time, steps, loss, validation results, and resource use. Include a baseline with the same data convention.
5. **Quality evaluation:** evaluate the selected checkpoint on the held-out protocol from [Benchmarks](BENCHMARKS.md), report per-image and aggregate evidence, and inspect failure cases.
6. **Larger training:** proceed only when the small experiment justifies the cost and the required data, hardware, and spending authorization exist.

CI may run small deterministic smoke checks once an implementation is present. It must not automatically start long GPU training, acquire large datasets, or call a paid provider.

## Checkpoints and interruption

Checkpoint writes should preserve the last valid checkpoint on interruption. A loader must validate version, architecture identity, data assumptions, and required state before resuming. Document whether resumption is exact under tested conditions or merely continues optimization from an approximate state. Preserve the original experiment ID and add a resume event; do not count recovery as a new successful experiment.

Validate external checkpoint provenance before loading it. Define a supported trust boundary and serialization format in the implementation rather than assuming arbitrary downloaded objects are safe.

## Claims and completion

A decreasing training loss, a successful forward pass, or overfitting a tiny fixture is insufficient evidence of a useful upscaler. A completed training assignment must identify the code, approved data, recipe, actual command, resulting checkpoint, evaluation evidence, cost, and remaining limitations. If hardware is unavailable, mark the hardware-dependent work blocked and preserve the runnable prerequisites. Do not fabricate a trained model or relabel synthetic checks as production quality.
