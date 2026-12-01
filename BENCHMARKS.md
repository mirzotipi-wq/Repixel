# Benchmark protocol and evidence inventory

## Current measurements

There is no RePixel trained-model quality benchmark, temporal-quality benchmark, inference-latency benchmark, GPU-memory measurement, or vendor comparison in the inspected foundation. Unit tests and successful builds are correctness evidence for their tested behavior; they are not reconstruction-quality or real-time performance measurements.

The [historical bootstrap environment](.agents/reports/benchmarks/environment-bootstrap.json) recorded Linux, Python 3.12.14, PyTorch `2.15.0+cpu`, `cuda_available=false`, and no exposed NVIDIA or DRI device interfaces. That record belongs to the pre-recovery environment. The [recovered environment record](.agents/reports/benchmarks/environment-recovered.json) is a separate observation; refresh it for any new experiment. The [workspace recovery record](.agents/reports/audits/workspace_recovery.md) explains why historical evidence and recovered artifacts must be distinguished. Neither a historical CPU-only package nor missing device interfaces supplies any GPU performance result.

| Claim family | Foundation evidence status |
| --- | --- |
| Campaign state, dependency selection, and bounded command behavior | Focused tests and assignment reports; inspect exact accepted commit |
| Package or native build | Use the relevant actual build report; a declared build recipe is not a run |
| PSNR, SSIM, perceptual image quality | Unavailable: no evaluated trained checkpoint and licensed held-out protocol |
| Temporal stability, ghosting, flickering | Unavailable: no accepted temporal implementation and sequence evaluation |
| Inference latency, throughput, device memory | Unavailable: no accepted inference benchmark path |
| Superiority over another upscaler | Unavailable: no matched comparative experiment |

## A benchmark record must be reproducible

Every future benchmark record must include a unique experiment ID, UTC timestamp, source commit and dirty-tree status, exact command/configuration, relevant dependency versions, OS/kernel, CPU, memory, device and driver identities, input provenance, model/checkpoint checksum, precision, and artifact paths. Preserve stdout, stderr, exit status, raw samples, and the interpretation separately.

Use explicit result categories: **measured**, **estimated**, **simulated**, **unavailable**, or **failed**. An unavailable metric should carry a reason, not a zero value. A failed run should preserve partial observations without being silently included as a successful comparison.

When benchmark implementation arrives, store versioned raw results and protocol versions under the reviewed benchmark scope. Reports must point to artifacts that survive the session. A chart without recoverable raw data is insufficient promotion evidence.

## Spatial quality protocol to implement

Predeclare the dataset and license, immutable file manifest and checksums, train/validation/test separation, degradation procedure, scale factors, color conversion, crop/border policy, clipping, alignment, and aggregation rule. Treat test data as held out from architecture and threshold selection. Compare each candidate with named interpolation baselines using exactly the same inputs and output dimensions.

For each image, retain its identity, dimensions, baseline results, candidate results, metric implementation/version, metric parameters, and failure status. State whether metrics use RGB or another declared representation and whether results are averaged per image or from a combined error total. Keep the original images or licensed references sufficient to reproduce selected visual comparisons.

Report aggregate values alongside per-image distributions and representative failure cases. Do not choose only favorable scenes. Perceptual metrics need their own dependency, model-weight, and license provenance; unavailable metrics remain unavailable. A CPU smoke training loss is not a substitute for held-out image quality.

## Temporal protocol to implement

Start with deterministic synthetic sequences whose geometry and motion are known. Include static scenes, translations, subpixel motion, occlusions, newly visible regions, camera cuts, exposure changes, and resolution changes. State which signals are supplied by the fixture and which are estimated by the algorithm.

Evaluate reprojection alignment separately from final image quality. Preserve sequence order, reset rules, frame timestamps, history length, motion/depth conventions, and masks. Define temporal differences, ghosting checks, and flicker measures before comparing variants. Synthetic success supports only the tested synthetic cases; rendered scene and real integration evidence are additional requirements.

## Runtime protocol to implement

Define what one timing includes: preprocessing, transfer, allocation, compute, synchronization, postprocessing, or end-to-end reconstruction. Record warmup count, timed sample count, batch size, resolution, scale, thread count, queue/synchronization policy, precision, and whether buffers and pipelines are reused. Capture raw samples and report median, tail statistics, and throughput with their definitions.

Only measure a GPU that is actually present and accessible. Verify completion synchronization before attributing timing to device execution. Report memory methodology and distinguish model storage, persistent allocations, temporary allocations, and peak observed use. A CPU fallback result must be labeled as CPU. Compile time, dispatch submission time, and buffer-validation time must not be renamed neural inference latency.

## Regression and promotion rules

Agree on the baseline commit, protocol, minimum quality improvement, allowed regressions, resource budget, and noise-handling rule before the experiment. Repeated trials or confidence analysis should address a concrete source of uncertainty, not create artificial precision. Preserve all valid runs, including losing candidates.

A reviewer checks comparability, data leakage, missing runs, units, timing boundaries, and provenance before accepting a claim. Different datasets, training budgets, precision, or hardware may require separate result groups rather than a single ranking. Do not claim parity with or superiority over DLSS, FSR, or XeSS without valid matched comparative measurements and an explicit scope for the claim.
