# Wave 4 spatial pipeline acceptance audit

## Decision and scope

The accepted original-data CPU spatial path satisfies the A040 acceptance criteria under the conditions below. A clean checkout ran actual training, terminal checkpoint loading, full-frame and tiled inference through the public command, three interpolation baselines, and explicit PSNR/SSIM evaluation at native 2x and 4x. Independent byte, optimizer-state, interpolation and metric checks passed. The evidence supports a **level 4 tested CPU prototype for this narrow spatial workflow**. It does not establish useful reconstruction quality, a real-time engine, a GPU backend or production readiness.

This is the independent A040 worker's audit of A031–A039 composition and its own authored regression. Coordinator review is still required to accept A040 itself. This document does not approve a Wave 5 transition: the complete Wave 4 archive, concise handoff, state snapshot and all ten A041–A050 contexts must be produced and independently reviewed afterward by this same worker. No future artifact or approval is presumed here.

## Exact source and execution boundary

The assigned detached base was `c8aea5e23d993926c78765d27b4cd7e8955196d9`. Canonical state revision 91 has A001–A039 completed and approved, with A040 running. The dispatch-time static status documents still described 38 accepted assignments; they were not used to overwrite the canonical count. All 39 current reports independently passed the complete JSON schema, all 23 list-valued fields, exact Markdown rendering and canonical report/review hash checks during this audit.

The only authored executable change is `tests/test_spatial_end_to_end.py`. It was committed before neural execution as `278e4f80fd981b723a2739fa2da565ff194345c4`, and both the benchmark child and the enclosing test's source observation recorded `worktree_dirty: false`. No accepted runtime source was changed. The exact test SHA256 is `69de7b7a81ae9a29420e11e61d2019b43865154f1b1981c4211d6a75b4d14918`.

| Bound input | SHA256 |
| --- | --- |
| A040 full input context | Recorded in 040.json source bindings, including the complete embedded Wave 3 handoff |
| Benchmark runtime | `ff77dd8026cc85f564caad306be12e1ff0b270e094a8c1bdcc1f06c920cbc459` |
| Benchmark protocol file | `6cb247dd220d63b1c82f1a93b907a832cde7a96e0d986417a4746a3eba59ab58` |
| Benchmark canonical protocol | `cdfc1645decd0ba8990179440fa9ff82feef721849dd5756f51d2bebece620b9` |
| Training adapter | `80ad47f1d9e2a570deaf563d58325678ccae7f981482b75f20fecc27419523ae` |
| Reusable inference | `2e75e9036cee4a7b0d7896808773a521ebb083e193371f1d06b5e75e5f28f251` |
| Inference CLI | `96d599c346f5bda105649e851fa35934a33c86fc8f7c0ce3c64dca792aab3e41` |
| Spatial metrics | `b764d22566e5f26c56eb49899fa8907d6834f0a11bf3a535eea43f1af2245f5d` |
| Interpolation baselines | `3bcdb2b24a379fb52f18dca7941b31aee798273f3598155b7c7bcc874ca85a3d` |
| Captured author execution receipt | `280b6589e9f37c572daf1fd1291bcd4bbc046f816a5a008832ea74ca2d8d94dc` |

The complete observed receipt is embedded in 040.json, together with every runtime source identity, the fixed protocol, four full training configurations, source identities, all 20 output/metric records, all 100 raw timing samples, independent checks and the ten exact inference CLI command arrays. A read-only pytest hook copied the existing class result after execution; it did not launch another benchmark. Private raw arrays, model checkpoints, tracker directories and inference outputs were removed by the test's owned temporary-directory cleanup. They were inspected before removal; preserved hashes and records are evidence of those inspected artifacts, not a claim that their temporary paths remain accessible.

### Actual authored execution counts

| Execution | Actual count and result |
| --- | --- |
| System-Python collection/absence run | 9 tests discovered; 2 numerical tests passed; 7 learned-path tests explicitly skipped because Torch was absent; 0 updates |
| Clean CPU focused suite | 9 tests and 258 subtests passed, 0 skips, pytest duration 23.10 seconds |
| Complete benchmark child | Exactly 1 invocation; UUID `915ab831-33b8-4c15-b2b6-058c6aed7542` |
| Training API calls inside that child | Exactly 4 calls, with returned updates `[2, 2, 2, 2]`; total 8 actual Adam/MSE updates |
| Successful inference CLI processes | 8: full and tiled prediction for each of 2 architectures × 2 scales |
| Rejected inference CLI processes | 2: wrong checkpoint BODY identity and encoded color profile; both exited 2 and created no result directory |
| Other negative checks | Actual in-process checkpoint/input/device/metric/comparison refusals; 0 optimizer updates |
| Additional benchmark, resume, P0 or whole-repository run by A040 | 0 |
| GPU, paid API, external data or pretrained-weight acquisition | 0 |

The child ran from `2026-12-02T02:10:16.681119+00:00` to `2026-12-02T02:10:21.902080+00:00`; supervisor wall time was 5.220806765 seconds. This is harness completion time, not inference latency. The observed environment was Debian GNU/Linux 13, Linux 6.18.64 x86_64, Python 3.12.16, NumPy 2.3.5, Torch 2.15.0+cpu, and an observed CPU model label `INTEL(R) XEON(R) PLATINUM 8573C`. The benchmark child recorded one intra-op thread, one inter-op thread and deterministic algorithms enabled. CPU model labels do not establish a unique host, frequency or load. The suite emitted one unrelated AnyIO pytest-plugin deprecation warning.

The focused command was:

```bash
PYTHONPATH=src:/workspace/scratch/6182f1039fa3/a040-evidence \
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
/workspace/scratch/6182f1039fa3/Repixel/.venv/bin/python -m pytest -q \
  tests/test_spatial_end_to_end.py -p capture_a040
```

The optional capture plugin only preserves the already executed result. The regression itself runs with the ordinary repository command `PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_spatial_end_to_end.py`. Each new complete invocation performs eight additional updates and must be counted separately.

## What the new regression establishes

### Original source and exact native pairing

The accepted A039 protocol was reused unchanged; it predates A040 and was already independently declared before A039 execution. At each scale it contains two training originals, one validation original and two test originals, with LR shape `[3,12,16]`. Training uses texture seed 3910 and ramp seed 3911. Validation uses sinusoid seed 3912 and is retained without checkpoint selection. The held-out checkerboard and edge use seeds 3913 and 3914. Every source has original-generated Apache-2.0 provenance and an explicit source-manifest hash.

A040 independently reconstructed the canonical raw-array header-plus-content digests for all 20 source buffers and all 20 output buffers. Ten source-descriptor digests and both full manifest identities matched. A separate float64 reshape/block-mean calculation reproduced every stored LR exactly after FP32 conversion; it does not call the degradation implementation. Source IDs are distinct within each five-record manifest and the declared train/validation/test splits remain explicit. The frozen benchmark's train-only adapter and accepted A037 train-only regressions establish selection; A040 did not claim that split labels alone prove absence of leakage in arbitrary external data.

### Genuine optimization and checkpoint state

Each selected architecture at each native scale completed exactly two returned Adam/MSE updates. A040 read the actual checkpoint without restoring RNG or optimizer state and independently checked:

- The checkpoint header's BODY checksum, the trusted BODY checksum and the computed BODY SHA256 agree. The whole-file SHA256 is different and is not accepted as a BODY identity.
- The checkpoint carries the complete run configuration and manifest identities, completed step 2, committed cursor `{batch_index: 2, sample_offset: 0}`, and an optimizer entry for every model tensor.
- All Adam state step counters equal 2; first moments are finite and at least one is nonzero.
- Reconstructing each initial model inside a preserved CPU RNG scope confirms zero initial heads. Both head tensors and every trunk parameter tensor differ in the actual terminal model.
- The immutable tracker ends in `completed` and binds the same checkpoint BODY hash.

| Model | Scale | Parameters | Adam tensor states | Changed head tensors | Changed trunk tensors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plain24-R | 2 | 13,692 | 8 | 2 | 6 |
| Res16x3-R | 2 | 16,108 | 16 | 2 | 14 |
| Plain24-R | 4 | 21,504 | 8 | 2 | 6 |
| Res16x3-R | 4 | 21,328 | 16 | 2 | 14 |

This establishes real learned-path execution. It is not a convergence, generalization or useful-quality result. A040 performed no new resume trajectory: exact uninterrupted versus resumed state equality remains separately attributed to accepted A037 and its independent coordinator review.

### Public inference command and separate input identity

All eight successful CLI calls used the nonconstant **edge** fixture, not the spatially constant checkerboard LR. A040 created a test-only input-manifest view from the existing original records. Its hash differs from the full checkpoint manifest, while each selected source and LR content identity remains unchanged. The CLI records both identities correctly instead of treating checkpoint training identity as the current input identity.

For each model/scale, full inference and 5x7-LR-core tiled inference produced finite raw FP32 output of the native extent. The tiled record declares the correct LR halo, 4 for Plain24-R and 8 for Res16x3-R; its nine write rectangles cover each output pixel exactly once. Raw SHA256 and canonical content SHA256 matched the written bytes. Execution remained CPU with `fallback: null`, and output retained the explicit linear-SDR and unclipped contract.

| Model | Scale | Output shape | Full versus benchmark max absolute error | Tiled versus full max absolute error |
| --- | ---: | --- | ---: | ---: |
| Plain24-R | 2 | `[3,24,32]` | 0.0 | 0.0 |
| Res16x3-R | 2 | `[3,24,32]` | 0.0 | 0.0 |
| Plain24-R | 4 | `[3,48,64]` | 0.0 | 0.0 |
| Res16x3-R | 4 | `[3,48,64]` | 0.0 | 0.0 |

All four full predictions differ from their bilinear baseline. Assertions retain 2e-6 absolute and relative tolerances; observed zero difference is limited to these cases and this environment. These tiny tiles do not independently prove the minimum sufficient learned halo for every input. That stronger sensitivity evidence is the accepted A031 supplementary directional oracle recorded in `a038-peer-review.json`: 31x37 LR, interior tiles, both models/scales, and failure after reducing the correct halo by one. Its zero-update constructed weights remain distinct from the genuinely trained weights used here.

The new learned edge outputs happened to remain within `[0,1]`. The test does not rename that observation an overshoot experiment. Explicit absence of metric clipping is separately checked with a prediction of 2.0 against a zero reference, giving MSE 4 and negative PSNR; accepted A033/A034/A038 component fixtures provide the additional overshoot behavior.

### Independent interpolation and distortion arithmetic

The new scalar interpolation oracle implements direct two-dimensional normalized tap sums with independently written half-pixel coordinates, edge clamping, cubic coefficient -0.5 and Lanczos radius 3. It checks 216 channel/position probes across all 12 baseline output rows, including all four corners and edge-adjacent interior points. All pass the declared 2e-7 absolute tolerance. This complements the existing accepted fixed full-image baseline references; it does not assert equality to unspecified Pillow or Torch bicubic defaults.

All 20 stored outputs were independently evaluated with Python `math.fsum` squared-error accumulation and peak-1 PSNR. Gaussian11 SSIM was independently recomputed using separable Gaussian construction and raw weighted moments, rather than the production centered/anchored row algorithm. Every scalar SSIM and all three per-channel values matched within 2e-12; the largest observed scalar difference was **1.942890293094024e-14**. An analytic constant-pair/identity check anchors the alternate oracle. Its raw-moment formulation is used only on these bounded SDR arrays; it is not proposed as an extreme-range production replacement.

The comparison uses full RGB, FP64 reductions, crop 0, nominal peak 1, no clipping, no quantization, no color conversion and valid 11x11 Gaussian windows with sigma 1.5. Negative SSIM remains a valid reported number. A 10-pixel retained height produces explicit SSIM unavailability and a null value rather than a fabricated score.

The complete 20 per-image metrics and raw timing samples are embedded in 040.json. A read-only comparison against `a039-root-benchmark.json` (SHA256 `f97c2803315b3079f9bb483f311d35b9f8be7f3a65d028740b93a52b6f17c191`) found identical output raw hashes and complete production metric records for all 20 rows. This comparison performed zero new training or inference. Fresh checkpoint BODY hashes differ because actual run lineage differs.

### Actual refusal and unavailable-capability results

| Exercised condition | Observed disposition |
| --- | --- |
| Whole-file checkpoint hash supplied as trusted BODY hash | Actual API and CLI reject; CLI exit 2, no output directory |
| One-byte checkpoint body corruption | Actual load rejects against the trusted BODY hash |
| Requested `cuda` device | Actual loader rejects; no GPU job or silent CPU substitution |
| One-byte raw LR corruption | Actual manifested raw loader rejects content mismatch |
| Encoded-sRGB supplied to linear-SDR inference | Actual CLI rejects; exit 2, no output directory |
| Unsupported metric color contract | Actual evaluator rejects the declared domain |
| Retained image smaller than 11 pixels | SSIM explicitly unavailable with null value |
| Changed comparison crop | Distortion comparison refuses mismatched settings |
| Neural versus interpolation public-API latency | Explicitly incomparable; validation/hash/copy boundaries differ |
| LPIPS without approved weights | Actual availability and measurement path return unavailable/null; transformation not applied |
| GPU timing or peak memory | Not executed or unavailable; no inferred numeric result |

The observed LPIPS dependency record lacks torchvision, lpips and tqdm, and the approved pretrained allowlist remains empty. The `0.375` adapter-test sentinel in historical A036 tests is not a perceptual score and is not used here. The benchmark's superiority and promotion flags remain false.

## Maturity assessment and remaining engineering gaps

These ratings use PROJECT_STATUS.md's ten levels and are scoped audit assessments. They do not mutate the capability matrix or canonical task state. A higher-rated component cannot promote the unfinished full system by arithmetic averaging.

| Subsystem | Maximum supported level in this audit | Evidence and limiting boundary |
| --- | --- | --- |
| Selected spatial models and reconstruction helpers | 4 — tested prototype | Independent component oracles, finite gradients, real parameter changes, native 2x/4x and strict configs; CPU FP32 eager only |
| Original-data spatial training/checkpoint workflow | 4 — tested prototype | Actual bounded updates, complete identities, terminal checkpoint and accepted same-environment exact resume; no useful-quality training |
| Checkpoint-backed spatial inference | 4 — tested prototype | Full/tiled public command runs for all four learned model/scale cases, byte identities and actual refusals; raw trusted original-data input only |
| Bilinear/bicubic/Lanczos and PSNR/SSIM references | 4 — tested prototype | Fixed numerical references plus independent pipeline arithmetic; explicit SDR geometry and finite CPU scope |
| Fixed controlled spatial evaluation | 4 — tested prototype | Predeclared finite composition and reproducible original-array outputs; two test patterns, five timing samples and no superiority claim |
| Optional perceptual adapter | 2 — experimental implementation | Its unavailable/provenance/normalization gates are tested, but no approved real provider or numerical LPIPS reference was executed |
| Temporal reconstruction | 1 — research completed | Accepted conventions and analytic fixtures exist; a temporal reconstruction backend is not established by this spatial wave |
| GPU/native neural inference, renderer and game integration | 0 — not implemented for pixel reconstruction | Existing C/C++ buffer-layout validation does not process pixels or establish Vulkan/neural execution |
| Complete RePixel product | 2 — experimental implementation | The documented CPU subsystem runs; representative quality, runtime/backend, compatibility, release, operational and external-use gates remain open |

No promotion to pre-alpha level 5 or beyond is supported by this audit. In particular, bounded two-update MSE training is not the deferred Adam-L1 S1 study. There is no useful trained-model release, natural/game-image generalization, temporal quality, HDR behavior, representative resolution/load study, GPU latency, native renderer, sustained maintenance or external compatibility evidence.

The principal carried-forward technical risks are:

- Training and inference duplicate the full recipe validator; coordinated versioned changes are required to keep their accepted identities compatible.
- Trusted expected hashes establish byte integrity, not authenticated provenance, truth of color metadata or legal rights. Checkpoint ancestors and the input root remain caller-controlled trust boundaries.
- Exact resume is limited to the tested software environment, sorted original identity data, zero loader workers, no augmentation/custom RNG/prefetch and committed optimizer boundaries. Global controls and arbitrary callbacks are not transactionally isolated by the low-level runner; the benchmark uses a fresh supervised child.
- Tiling bounds activation work but retains a whole output allocation. Limits count dimensions/work and cooperative engine time; they do not measure peak RSS or preempt every filesystem/kernel operation. No actual timeout kill occurred in A040.
- Tracker absolute paths are not relocatable, and full-chain validation can produce quadratic cumulative append work. A crash can leave an unfinished run or new output directory; two-file output publication is not atomic.
- Five shared-host public-API samples yield a descriptive median and maximum-as-nearest-rank-p95. They do not estimate robust tail latency. Cross-family overheads differ; no kernel-only, throughput, GPU or real-time result follows.
- Checkerboard LR is constant at both scales, so equal interpolation values there are expected. Same families/seeds across scales are not independent natural-scene evidence. Two test originals do not support a quality ranking.
- Session tokens, external worker compute and billing remain unknown. Zero owned-local ledger charges do not establish zero consumption. The original campaign clock and zero paid-API/GPU authorizations remain unchanged.

## Prior evidence and documentation consistency

The audit read the accepted A031–A039 author results and independent coordinator reviews. Their focused executions remain distinct from A040's new eight updates. The A031 built-in-int/enum-scale correction is a separate root-authored, independently reviewed change; the original A031 report and prior public source were not relabeled or rewritten. Likewise, A039's older author CLI measurements preceded the UUID/UTC/CPU-model addition; its separate final root receipt covers the corrected source. This audit does not attribute either older execution to later bytes.

At the assigned base the latest stored green Ubuntu 24.04 record covers public source `90c79f163a0682fa865ab814d9e84f26b18cb760`, run `46790389747`: 510 CPU-neural tests and 1,779 subtests, with only optional JSON Schema validation skipped, plus 145 governance tests. That source contains A038 and the reviewed enum-scale correction; it excludes A039 and A040. This stored historical CI is not evidence that the current A040 commit has passed hosted CI. The coordinator owns the separate current-source integrated run and publication receipts.

During report finalization the coordinator independently ran the complete integrated suite in a separate clean detached checkout of the exact A040 test commit `278e4f80fd981b723a2739fa2da565ff194345c4`. Its result was **538 tests and 2,081 subtests passed**, one explicit local AF_UNIX tensor-FD transport capability skip, and 75.57 seconds of pytest time. All 145 standard-library governance tests, repository gates, Ruff lint and 145-file formatting checks passed; source stayed clean. The nine A040 tests were included in that single whole-suite execution. The separately captured A040 segment again performed four training calls/eight updates, eight successful and two rejected CLI calls, and reproduced all 20 output hashes/full metric records. The whole suite also runs other existing training tests; its total optimizer work is not mislabeled as eight updates.

These are coordinator executions, not additions to the author's eight-update count. A040 inspected their frozen Git bytes read-only and verified the unchanged test hash, clean source, actual segment count and all 20 output/metric identities. Root commit `874dcdb6a07578d1ee7726d9d0199418462322e2` preserves `continuation-40-checks.json` and `a040-root-end-to-end.json`; the latter has exact SHA256 `01066e361a8371c94ea176d0e430be1f271b46f18a5f1d1dea4f299eea5ae6f2`. Their separate source and result bindings are recorded in 040.json. No extra focused run was needed to capture them.

The later stored green **A039** Ubuntu CI receipt at root commit `01fa8bbf87666396be83d94f2e8b637ec7c4ff29` covers public source `b12f7095064f7dbd2e160a7943e19ea91bb9941e`, run `46793039268`: 529 CPU-neural tests and 1,823 subtests, with only optional JSON Schema validation skipped, 145 governance tests, and passing lint/format gates. That hosted source includes A039 but excludes the A040 regression. The current A040 evidence is the separately bound local integrated pass; no A040 hosted result is invented.

A040 also independently reviewed the documentation delta at root commit `a924b21ea8d28c843da79192776e3cca5ef1b33c`, which is outside this worker's authored scope. The six frozen documents/dispatch files and their exact hashes are recorded in 040.json. BENCHMARKS.md SHA256 `6eca65a84bc902d25f96f3e9276a31cb8c41776e91948054e402d0fbeff2eec0` accurately describes the accepted API, eight actual updates, original split counts, 20 rows/100 timing samples, 10-second cooperative and 120-second child limits, explicit retained output directory, metadata source distinction, unavailable LPIPS/GPU/memory and descriptive-only timing. README/status/handoff/next-wave counts agree with 39 accepted assignments and twenty dispatched continuation workers, nineteen accepted. The next-wave transition remains gated. No documentation blocker was found; this is a read-only review, not additional execution or a policy change.

## Acceptance and next transition

The focused pipeline acceptance criteria pass on the clean, hash-bound CPU source, and the coordinator's separate integrated source validation has passed. Final audit/report/schema/scope review and report-bound A040 acceptance remain coordinator responsibilities before creating the Wave 4 closeout. Broader integrated-suite results belong to that coordinator's source-bound receipt and are not folded into this author's execution count.

After A040 acceptance, prepare the full archive, complete concise context, source-state snapshot and all ten A041–A050 context packs. The same A040 worker must independently bind their exact hashes, verify all forty current reports and unchanged resources, ensure complete AGENTS and concise handoff inclusion with no omitted/truncated content under 32,768 bytes and 8,000 estimated tokens, and authorize Wave 5 only if those gates pass. This future review is a continuation of the same worker and attempt, not a new assignment or a preapproved transition.
