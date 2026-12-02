# Benchmark protocol and evidence inventory

## Current measurements

A039 implements a fixed, bounded original-image benchmark composing the accepted spatial training, checkpoint inference, interpolation and metric APIs. The [versioned protocol](benchmarks/protocols/spatial.json) was recorded before execution in the [coordinator declaration](.agents/reports/audits/a039-protocol-declaration.json). The [author report](.agents/reports/agents/039.json) preserves the original measurement records; the [independent final-source run](.agents/reports/audits/a039-root-benchmark.json) preserves the corrected runtime's complete result. The [peer review](.agents/reports/audits/a039-peer-review.json) verifies source, checkpoint state, output bytes and measurement arithmetic.

Each complete invocation performs four training runs: Plain24-R and Res16x3-R at native 2x and 4x, with two real Adam/MSE updates each. It evaluates both models and bilinear, bicubic and Lanczos3 on two test images per scale, producing **20 per-image records and 100 timed samples**. LR images are 12x16. Per scale, two original training sources participate in updates; one validation source is retained without selection, and two test sources are used only for evaluation. The complete plan and source manifests are saved before the first update.

The final coordinator suite passed **19 tests and 44 subtests** and performed **eight actual updates**. Its 20 output hashes and complete metric records matched the earlier author CLI results. This is source-bound original-fixture evidence. Two updates and two analytic test patterns do not establish useful reconstruction quality, natural-image generalization or a winning architecture. The checkerboard fixture becomes spatially constant at LR for both scales, so identical interpolation results on that image are expected. This protocol is distinct from the deferred Adam-L1 S1 study.

| Claim family | Current evidence status |
| --- | --- |
| Spatial training/inference composition | Measured actual CPU updates, checkpoint loading, original-data outputs and identity checks |
| PSNR and SSIM | Measured per-image linear-SDR distortion on the fixed original test fixtures; no general quality claim |
| CPU public-API latency | Five measured calls after one warmup per image/method; raw samples, median and nearest-rank p95 retained |
| Kernel-only timing, peak memory and throughput | Unavailable in this protocol; not inferred from public-API timings |
| Learned perceptual image quality | LPIPS unavailable: no approved weights and missing optional dependencies; no mock score used |
| Temporal stability or GPU performance | Unavailable at this spatial checkpoint |
| Superiority over another upscaler | Unestablished; no ranking or automatic promotion is emitted |

### Run the bounded spatial benchmark

From a checkout with the documented CPU dependencies installed, select an output directory that does not already exist:

```bash
PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
python3 benchmarks/spatial.py \
  --output-dir /tmp/repixel-spatial-run-001 \
  --expected-protocol-hash cdfc1645decd0ba8990179440fa9ff82feef721849dd5756f51d2bebece620b9
```

This command executes eight optimizer updates; it is not a report-only command. The fixed protocol allows ten cooperative engine seconds per model run and a 120-second child-process timeout. It creates a new directory and retains raw arrays, source manifests, the complete plan, configurations, training histories, checkpoints, outputs, logs and `result.json`. A fresh child contains training's process-global RNG/thread changes. There is no retry or artifact cleanup. Short, failed or unreported training stays incomplete, with actual returned progress and explicit uncertainty.

The reusable entry point is `benchmarks.spatial.run_benchmark(output_dir, expected_protocol_hash=...)`. Each invocation receives a new UUID and UTC start/end metadata. Environment records include observed CPU-model information or an unavailable reason, software versions and actual thread/determinism settings. Source commit denotes checkout ancestry; exact code hashes identify executed bytes even when the checkout is dirty. Fresh tracker lineage changes checkpoint BODY hashes between runs; fixed input/output and model-state identities provide the relevant numerical comparison.

Timings include public API validation, copies, hashing and allocation as declared in the protocol. Neural and interpolation boundaries include different overheads, so their latency comparisons are explicitly incomparable. With five samples, nearest-rank p95 is simply the maximum observed sample, not a reliable estimate of a population tail. Matching CPU model labels does not establish identical load, clocks or machines. Unknown CPU identity blocks cross-experiment latency comparison. No kernel-only speed, real-time capability or GPU result follows from these numbers.

The original author CLI preceded the UUID/UTC/CPU-model correction and remains labeled with its original source hash. Those missing fields were not backfilled. The separate final coordinator execution covers the corrected source. Older environment and foundation observations remain in the [benchmark records](.agents/reports/benchmarks/) and [workspace recovery record](.agents/reports/audits/workspace_recovery.md); their dates and source boundaries are historical.

## A benchmark record must be reproducible

Every benchmark record must include a unique experiment ID, UTC timestamp, source commit and dirty-tree status, exact command/configuration, relevant dependency versions, OS/kernel, CPU, memory, device and driver identities, input provenance, model/checkpoint checksum, precision, and artifact paths. Preserve stdout, stderr, exit status, raw samples, and the interpretation separately.

Use explicit result categories: **measured**, **estimated**, **simulated**, **unavailable**, or **failed**. An unavailable metric should carry a reason, not a zero value. A failed run should preserve partial observations without being silently included as a successful comparison.

Store versioned raw results and protocol versions under the reviewed benchmark scope. Reports must point to artifacts that survive the session. A chart without recoverable raw data is insufficient promotion evidence.

## Spatial measurement contract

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
