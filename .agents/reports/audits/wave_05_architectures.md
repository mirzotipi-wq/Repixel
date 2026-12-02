# Wave 5 independent architecture evidence audit

## Decision

**No Wave 5 model is supported for promotion.** Four new architecture families and the diagnostic tools have bounded CPU evidence. Their tiny original-data studies do not establish useful reconstruction quality, real-time performance, learned perceptual improvement or a deployable graphics engine.

This is original A050, authored by independent worker /root/a050 (actual worker 9), with read-only support /root/a050/capability_crosscheck (worker 10). Neither authored A041–A049. Root must independently accept A050; this document does not approve a Wave 6 transition.

Reviewed detached base: **64de30abacec29cc3396d347c78dcd81b7d9202c**. Canonical revision120 has **49 accepted assignments**, A001–A049, and A050 allocated. Status/handoff prose still describe48; immutable canonical records take precedence. Only the original four A050 audit/report files are authored.

The [machine-readable audit](../../../research/architecture_audit.json) retains full classifications, exact numeric results, source identities and four complete executed verification programs. Its SHA256 is **48baa479c6c491a021de53878df35e1468ee26c60b67dbcdfc320e81a0da8d81**.

## Classification

Measured applies only to the stated execution. Unmeasured identifies a missing capability/comparison even when structural tests exist. Rejected rejects a claim or nonconforming evidence, not the code's existence. Recommended describes a bounded use and never activates a model.

| Candidate/capability | Classification | Disposition and reason |
| --- | --- | --- |
| Shared half-pixel bilinear | Recommended control; measured | Preserve exact geometry/unclipped baseline, without a recovered-detail claim. |
| Selected Plain24-R / Res16x3-R | Measured | Preserve accepted CPU workflow; no new selection or superiority. |
| Residual dense default | Measured | Retain experimental default; connectivity benefit is not established. |
| Attention default | Measured | Retain experimental default with global-dependence and cost limits. |
| Window transformer | Measured | Retain bounded native 2x/4x windows; fewer parameters do not prove speed or total memory. |
| Multiscale full | Measured | Retain aligned fusion; alignment is not a detail-recovery result. |
| no_dense, explicit trained no-attention comparison, no_fine/no_half/no_quarter | Unmeasured matched trained comparisons | Structural/gradient tests exist. A042 measures initialized attention overhead; A049 and retained A048 studies measure defaults. |
| Corrected fixed-feature loss | Measured diagnostic | Not LPIPS or learned/human-calibrated perceptual quality. |
| Original A045 v1 acquisition | Rejected for conforming comparison | Preserve labeled history; accepted acquisition evidence is corrected v2. |
| Learned perceptual loss/LPIPS | Unmeasured, unavailable | Approved allowlist empty; actual availability is null/approved_weights_missing. |
| Edge objective/scalar sharpening | Measured diagnostic | Preserve pixel/artifact costs; it is not an SR architecture study. |
| Artifact screens/blind mitigations | Measured; blanket deployment rejected | Keep all beneficial, unchanged and destructive outcomes. |
| Bounded search/matched comparison | Measured tools | Preserve fixed budgets, failed-work reservations and read-only blocked promotion. |
| Quality/deployment/GPU/temporal/real-time gains | Unmeasured; current promotion rejected | Require separately approved data, protocol, runtime/hardware and independent evidence. |

## Source-bound matched comparison

Accessible A049 runtime source is [public commit 1181f6173a70ec466d49fdaf46f4fd8cb68b329b](https://github.com/mirzotipi-wq/Repixel/commit/1181f6173a70ec466d49fdaf46f4fd8cb68b329b). Root's separate publication map verifies17 runtime hashes; A050 read that map and independently matched those hashes to the audited checkout. This is a source mapping, not another measurement. Historical local executable **bf633354653cb59a79017236d3fc0475d90b0008** and report **6dfc9c9e50434ee953e0cb16db24cf87f351e70e** retain their original identities.

Runner SHA256: **6389cd9ec3cb6ef77976170dafb4351107f5b14009029978fe83afeace66ba5a**. All17 current transitive bindings match the final receipt and [independent review](session_d483_review_A049.json).

A050 decoded the complete540,532-byte [retained receipt](../../../evaluation/architecture_promotion.md), matching inspected author bytes exactly. Byte SHA256: **b64ef9a3b2281bd1d201428c3e4c943020a2952303586759994b2e5716e0dd35**. Canonical SHA256: **4c85f6ae99671e35098732ea2792677b54e8e54788e06d836f6ec2d18c2389c0**. Earlier receipt versions are not relabeled as final-source execution.

The frozen protocol has seven families × native 2x/4x × seeds49/97:28 trials. Twenty-four neural trials receive two SGD/MSE updates each, totaling48; four bilinear controls receive zero. Each scale has two training originals, one retained unused validation original and two test originals. Terminal checkpoint selection is fixed. Stored FP32 HR is acquired through FP64 box means with one narrowing; LR is12×16. Test checkerboard/edge sources are disjoint from train texture/ramp and validation sinusoid, but are only two analytic test families; checkerboard LR is constant under this acquisition.

Every neural model shares paired data/seeds/updates and a24,000-parameter ceiling. Parameters, arithmetic, initialization and elapsed work remain unequal. Equal updates and a common cap are not matched compute or parameters. A050 checked24 valid neural/control pairs and six actual incompatibility refusals for source, dataset, seed, environment, steps and held-out IDs.

### Observed PSNR differences, not a ranking

Each interval is candidate pooled PSNR minus its same-scale/seed bilinear control over two seeds. It is not a confidence interval.

| Family | Parameters2x /4x | 2x delta, dB | 4x delta, dB |
| --- | ---: | ---: | ---: |
| bilinear | 0 / 0 | +0.000000 to +0.000000 | +0.000000 to +0.000000 |
| cnn | 13,692 / 21,504 | -0.012707 to -0.005740 | +0.000182 to +0.000389 |
| residual | 16,108 / 21,328 | -0.010359 to -0.005800 | +0.000181 to +0.000316 |
| residual_dense | 16,764 / 21,984 | -0.011219 to -0.006551 | +0.000203 to +0.000342 |
| attention | 16,552 / 21,772 | -0.010359 to -0.005800 | +0.000181 to +0.000316 |
| window_transformer | 9,152 / 14,372 | -0.019410 to -0.010218 | +0.000339 to +0.000612 |
| multiscale | 16,892 / 22,112 | -0.010855 to -0.007255 | +0.000227 to +0.000331 |

**Every trained 2x default worsens held-out distortion; all 4x changes are below0.001 dB.** These results do not establish convergence, generalization, useful quality or selection. Attention/residual output hashes coincide for all eight paired images, so this run does not isolate learned attention benefit.

Evaluation is full unclipped linear-SDR RGB, crop0, FP64 pooled peak1 PSNR and Gaussian11 SSIM. A050 independently reconstructed56 SSE/PSNR records and56 direct-window SSIM values with168 channels. Maximum SSE error is5.684341886080802e-14; maximum scalar/channel SSIM error is3.3306690738754696e-16. Eight scalar half-pixel bilinear controls agree within5.960464477539063e-08.

It also checked20raw inputs/5,760 scalar acquisition pixels and replayed16 experimental outputs exactly from eight current-source models. The accepted artifact verifier separately checks all20 inputs,56 outputs and24 states. These are zero-update checks. The prior reviewer independently reproduced all28numeric rows after its own48-update run; its13-test/246-subtest corrected suite remains prior evidence.

One warmup and five sequential full-forward samples per trial include input validation/allocations/output creation but exclude imports, input copies, metrics and writes. Fixed family order, shared-host variability and tiny inputs prevent reliable intervals or deployment conclusions; p95 is the largest of five. Peak RSS/GPU timings are null. A042's separate initialized32×32 overhead ratios are about1.0620(2x)/1.1026(4x). Support recalculated all80 samples and summaries without another timing run. Theoretical MACs/logical tensor bytes are not measured peak memory.

## Architecture capability boundaries

Support built18scale/variant configs, directly counted parameters, checked round trips, and confirmed odd5×7 initial outputs exactly equal bilinear. Four experimental IDs actually reject selected training dispatch. Selected inference stays Plain24-R/halo4 and Res16x3-R/halo8. Initialization/interface checks are not trained-quality evidence.

**Residual dense:** dense has16,764/21,984 parameters; no_dense has10,492/15,712. Connectivity ablation changes capacity. Batch≤4, LRside≤64, total batch LRpixels≤4,096 and HRpixels≤65,536 are admitted. Training32-update/60s ceilings require a caller. Actual safe A027 checkpoint/next-update tests exist; selected factory integration does not.

**Attention:** three gates add444 parameters and mean-pool the entire unpadded image. Constructed center-only local paths/nonzero gates expose a distant-output change0.08540880680084229 after a far-right edit; paired no-attention control changes0. This is a capability counterexample, not training. Ordinary independent tiles cannot recover an omitted global descriptor by reusing CNN halos. Focused checkpoint evidence is a state_dict round trip, not the selected safe-file path.

**Window transformer:** two unshifted4×4blocks keep full-image top-left origin, masked padded keys and zero invalid queries. Convolutions, not shifted/global attention, mix across windows. A 5×7 input pads8×8:four windows,2,048score elements/block,8,192 bytes per named FP32score tensor. The2,097,152-byte maximum is likewise per tensor, excluding total live buffers/autograd/workspace. Future tiling requires window phase/context/border proof. In-memory weights-only serialization does not establish selected checkpoint integration.

**Multiscale:** fixed box lattice, integer expansion and crop preserve declared odd-size alignment. All variants allocate16,892/22,112 parameters, but removed branches skip work and insert zero slots. Equal parameters do not equalize compute or imply a smaller deployed model. Safe checkpoint recovery is tested; full config identity must distinguish same-shaped variants. Tiles must preserve factor-four origin.

All families have native 2x/4x CPU eager FP32 evidence with finite NCHW linear-SDR inputs and unclipped predictions. Tensors cannot authenticate color semantics. Export, mixed precision, GPU, temporal and native renderer integration remain unestablished.

## Loss, artifact and search studies

**A045 corrected v2:**12 trials/144 recorded updates. A050 matches every non-timing field to [independent reproduction](reproduction-A045-corrected.json), verifies current sources/fourfixture identities/1,152 scalar block means, and checks fixed-feature arithmetic on a new zero-update FP64 fixture. Original v1 FP32 acquisition stays labeled nonconforming.

| Objective | 2xheld-out mean MSE | 4xheld-out mean MSE |
| --- | ---: | ---: |
| MSE | 0.0029663884221282646 | 0.004289910334776556 |
| Mixed | 0.002965957689239451 | 0.0043200292215898675 |
| Proxy-only | 0.0029690764658258277 | 0.003993950983669187 |

Common initial4xMSE is0.003908502453066153:all trained variants worsen it. Small 2xchanges on related phases prove no perceptual/generalization benefit. Equal rates/steps do not equalize gradient scale. Real learned weights remain unavailable, and the shared accepted engine remains MSE-only.

**A046:**one sharpening scalar, two48-update objectives, not SR model training. A050 decodes32 arrays and independently reproduces pixel/signed-Sobel MSE for16 outputs with zero component-MSE difference. The prior [independent review](review06-loss-evidence.json) also reconstructed96 scalar transitions. Mixed-objective held-out pixel/edge MSE improve2.6047%/7.8029%, while false-edge magnitude/residual variation rise6.0127%/4.7427%. Mean excursion rises0.000014088271528736288→0.0020402278503213354, and train distortion worsens. Derivative-only objectives miss DC offsets and some high-frequency errors. Preserve all costs.

**A047:**A050 independently decodes30 images, reconstructs20 scalar MSEs and10 complete pixelwise mitigations:four improvements,two unchanged,four harms. Median removes injected ringing but erases a pristine thin line(MSE0→1/64). Phase balance removes injected period2/4errors and genuine periodic textures(MSE0→1/64). Unsharp improves blurred-step MSE0.0078125→0.006103515625 while creating excursions; it harms a pristine step. These are same-resolution patterns, not native-scale SR trials. Reference-envelope/phase/gradient screens can miss oscillations, cancel local phase errors or confuse misregistration/direction. Thresholds lack perceptual calibration. [Integrity evidence](reproduction-A047-integrity.json).

**A048:**both8-trial receipts and source snapshots reconstruct exactly with zero patch fuzz/offset. Each records16 updates/88reservedCPU seconds/four exact repeat pairs. Initial/final divisor 256/257datasets and source hashes differ; never pool them as repeats. AST shows only two pure gate validators changed after final measurement; generation/training/evaluation are unchanged. Current generator reproduces the final manifest and768 independent scalar means. Both actual receipts fail current advisory promotion. Positive metadata-only unit fixtures are not representative execution. Failed work retains reservations/lower-bound progress; CPU/wall/input caps are not an RSS quota. [Search integrity](reproduction-A048-integrity.json).

## Prerequisites and handoff

Useful-quality promotion requires a separately reviewed preregistered study, representative source-disjoint original or asset-specifically authorized data, fixed terminal selection, adequate seeds/reproduction, per-family/border/artifact regressions and uncertainty. Preserve acquisition/color/source/config identities and independently review both quality and latency. S1/A1/O1 remain distinct deferred proposals.

Deployment requires architecture-specific tiling/checkpoint integration, realistic shapes/full pipeline timing and actual memory/device evidence. Software Vulkan enumeration is preparation only: no logical-device/shader/model correctness or speed follows. Local Debian evidence does not replace Ubuntu24.04CI for exact integrated source. Learned perceptual use needs approved artifact rights/hash/provider/runtime/normalization and numeric references before acquisition/execution.

Original clock:2026-12-01 21:00:16.561446 UTC through2026-12-02 09:00:16.561446 UTC. Preserve43,200wall seconds,14,400owned-local command seconds,three-worker concurrency and zero paid API/GPU allowances. A050 adds zero optimizer updates/downloads/physical GPU work. Zero canonical ledger entries do not mean zero session usage; external/session compute/tokens/billing remain unknown.

Next: independently accept A050, prepare complete Wave 5archive/concise handoff/state snapshot/ten next-wave contexts, and obtain separate transition review before resource-admitted dispatch. Selected configs/factories/weights, accepted reports, policy and canonical state remain unchanged.

## Verification provenance

The main successful zero-update audit took3.491486206 seconds after imports on Python3.12.16/Torch2.15.0+cpu/NumPy2.3.5 with one intra-op/inter-op/OMP/MKL/OpenBLAS thread. Nine accepted reports pass schema/render/snapshot/review binding checks;34 existing source bindings plus two historical snapshots verify. Read-only canonical audit reports49 accepted and no issues. All cited source/report/review digests and executed programs are retained in the machine audit.

An initial auditor-only assertion wrongly required exactly30keys in older reports although schema permits extras; it stopped before numerical work. The corrected check validates all30 required fields/full schema. No candidate/runtime/policy correction was needed. No new correctness finding remains.

A049 raw buffers were inspected in temporary author storage; durable receipt/source recipe permit regeneration, which is a separately admitted/counted48-update study. Hashes establish identity, not authenticated execution. No new full suite, hosted CI, training study or hardware benchmark is claimed.
