# Attention feasibility and bounded comparison contract

A014; researched 2026-12-01. **Research proposal awaiting independent acceptance.** All operation and storage numbers below are original arithmetic estimates. No attention implementation, neural training, image-quality result, measured latency, GPU allocation, dataset or checkpoint acquisition occurred.

## Recommendation and primary evidence

Start with a small residual CNN, then test a channel gate and a local spatial gate. Evaluate one pair of 8×8 window blocks only if the declared memory/latency gates pass. Keep transposed channel attention as a separate ablation. Exclude materialized global spatial attention at the three target feature sizes. This ordering is an inference from the estimates below, not a ranking of measured reconstruction quality.

Primary references retrieved 2026-12-01:

- **[S1]** Hu, Shen and Sun, *Squeeze-and-Excitation Networks*, CVPR 2018, pp. 7132–7141, [CVF record](https://openaccess.thecvf.com/content_cvpr_2018/html/Hu_Squeeze-and-Excitation_Networks_CVPR_2018_paper.html). Its channel recalibration concept motivates the gate comparison; classification results do not establish super-resolution performance. The search service returned the primary record, abstract and copyright notice; a later direct open returned HTTP 403.
- **[S2]** Liu et al., *Swin Transformer: Hierarchical Vision Transformer using Shifted Windows*, [arXiv:2103.14030v2](https://arxiv.org/html/2103.14030v2), 17 August 2021, §3.2 equations 1–2. Fixed windows replace quadratic token interactions with a fixed local neighborhood; alternating partitions connect neighboring windows. The proposed 8×8, 48-channel experiment below is original and is not a reproduction of Swin.
- **[S3]** Zamir et al., *Restormer: Efficient Transformer for High-Resolution Image Restoration*, [arXiv:2111.09881v2](https://arxiv.org/html/2111.09881v2), 11 March 2022, §3.1. Its attention mixes channels using correlations over spatial positions and uses pointwise/depthwise projections. This motivates a separate complexity comparison, not a claim of interchangeable spatial attention or a reproduced Restormer result.

[Reference manifest](references/attention.json) records observed paper licenses and acquisition restrictions. S2's arXiv page labels CC BY 4.0; S3 labels CC BY-NC-SA 4.0. CVF's S1 record retains author/rightsholder copyright. Paper permissions do not establish code, weight, dataset, or patent permissions. Only original prose, equations and arithmetic are incorporated here. External code/assets/weights remain unreviewed and blocked from incorporation pending A018; no commercial permission is inferred from S3's paper license.

## Shapes, precision and counted work

Use A011's proposed NCHW, linear-light SDR RGB, exact 2×/4× sizes, half-pixel bilinear baseline and replicated finite boundaries. Attention operates **before upsampling**, on feature tensor `[B,C,H,W]`, with `B=1`, `C=48`, four heads `h=4`, head dimension `d=12`, window side `m=8`, gate reduction `r=8`. Flatten spatial positions in row-major order, `N=H*W`. Window padding gives `Hp=8*ceil(H/8)`, `Wp=8*ceil(W/8)`, `Np=Hp*Wp`; no padding is assumed for global or channel attention.

One MAC is one multiply-accumulate; an optional FLOP convention counts that as two floating operations. Values in GMAC use decimal `10^9`; MiB use binary `2^20` bytes. Counts cover one attention module's matrix/convolution work with bias-free Q/K/V/output projections. They exclude normalization, softmax, exponentials, gate nonlinearities, activation copies, residual sums, allocator padding, caches, kernel workspace and training/backward state. These omitted operations still consume time and memory. No full transformer count may be inferred from this module table. A two-layer feed-forward subnetwork with expansion two would add `4*N*C*C` MAC and at least one `2*N*C` hidden tensor; it is deliberately absent from the experiment.

Two storage scenarios are estimated: two bytes per feature/score element (FP16), or four (FP32). Actual CPU experiments use FP32; FP16 is hypothetical storage accounting, not a claim that the local CPU or a future GPU executes it efficiently. Mixed precision may keep softmax scores/accumulations in FP32; that score storage must use four bytes even when features use two. A stored score tensor is only one allocation; simultaneous logits/probabilities double it. Training retains additional tensors and gradients.

| Mechanism | Definition | Counted MAC per module | One score/gate allocation at b bytes |
| --- | --- | --- | --- |
| Channel gate | Spatial mean, `48→6→48` MLP, sigmoid channel weights, broadcast multiplication | Dense layers `2*C*C/r = 576` MAC; separately `C*(N−1)` pooling additions, `C` divisions and `N*C` gate multiplies | `b*C` gate values; descriptor/hidden tensors additional; output still `b*N*C` |
| Local spatial gate | Mean and max over channels, concatenate two maps, replicated 7×7 convolution `2→1`, sigmoid, broadcast over C | `98*N` MAC; reductions and `N*C` multiplies additional | `b*N` gate values; two pooled input maps additional |
| Global spatial attention | Q,K,V each `[h,N,d]`; row-softmax of `Q*K^T/sqrt(d)` followed by multiplication by V and output projection | `4*N*C*C + 2*N*N*C` MAC | `b*h*N*N` |
| Window spatial attention | Independently apply the preceding operator to `[h,64,d]` tokens per window, over `Np/64` windows | `4*Np*C*C + 2*Np*64*C` MAC | `b*h*Np*64` if all windows materialized |
| Transposed channel attention | Q,K,V each `[h,d,N]`; per-head channel correlation and channel mixing, plus three 3×3 depthwise Q/K/V projections | `4*N*C*C + 27*N*C + 2*N*C*C/h` MAC | `b*h*d*d = b*C*C/h` |

The transposed variant's correlation aggregates global statistics but does not give each pixel its own weights over every other pixel. A channel gate also gives one shared scalar per channel, while the local spatial gate gives one shared scalar across channels per pixel. These are different expressivity choices, not equivalent cheap implementations of dense spatial attention. The transposed count is derived from `h` matrix products of shape `d×N` by `N×d` and the reverse application, not from `N×N` matrices. Q/K normalization over spatial positions, stabilized softmax and any learned temperature must be specified before implementation; the experiment below specifies them explicitly.

## Three image-resolution estimates

Dimensions below are **LR feature height × width**. At 2× they yield 720×1280, 1080×1920 and 2160×3840 RGB outputs. At 4× the same LR dimensions yield 1440×2560, 2160×3840 and 4320×7680; the table still counts only LR attention, not output reconstruction. For a fixed output size, moving attention from 2× LR to HR multiplies linear-in-N terms by four and quadratic terms by sixteen.

| LR H×W | N; padded Np | Global GMAC | Window GMAC | Transposed channel GMAC | Spatial gate GMAC |
| --- | --- | ---: | ---: | ---: | ---: |
| 360×640 | 230,400; 230,400 | 5,098.2027264 | 3.538944 | 2.6873856 | 0.0225792 |
| 540×960 | 518,400; 522,240 | 25,803.6793344 | 8.0216064 | 6.0466176 | 0.0508032 |
| 1080×1920 | 2,073,600; 2,073,600 | 412,801.5384576 | 31.850496 | 24.1864704 | 0.2032128 |

Every channel-gate row adds exactly 576 dense MAC, respectively 11,059,200 / 24,883,200 / 99,532,800 feature multiplies, and a comparable number of reduction additions. Reporting only 576 operations would seriously understate its cost.

| LR H×W | Global scores FP16 MiB | Window scores FP16 MiB | Unpadded Q+K+V FP16 MiB | One spatial gate FP16 MiB |
| --- | ---: | ---: | ---: | ---: |
| 360×640 | 405,000 | 112.5 | 63.28125 | 0.439453125 |
| 540×960 | 2,050,312.5 | 255 | 142.3828125 | 0.98876953125 |
| 1080×1920 | 32,805,000 | 1,012.5 | 569.53125 | 3.955078125 |

Each transposed-channel score tensor is only **1,152 bytes FP16**, but its full Q/K/V maps are the same size as the unpadded column above. The channel gate itself is 96 FP16 bytes. All table storage doubles for FP32. For the padded 540×960 window case, Q/K/V instead occupies **143.4375 MiB FP16** because `Hp=544`; the 0.7407407% padding cost is included in window MAC and score storage. For two consecutive blocks, sum MAC counts; peak inference storage depends on lifetime/reuse, not simply twice the table. No reuse is assumed without inspection.

**Proposed per-module temporary-allocation ceiling: 512 MiB; whole future CPU process RSS ceiling: 2 GiB.** These are experimental acceptance limits, not additions to the current campaign authorization. Even at 360×640 one global FP16 score matrix is approximately 395.51 GiB, so reject materialization before allocation. Full-window FP32 scores plus Q/K/V already total 351.5625 / 796.875 / 3,164.0625 MiB respectively, before input/output/masks/workspace. Thus 540×960 and 1080×1920 naive window implementations are rejected by the 512 MiB module ceiling. At 1080×1920 even FP16 transposed Q/K/V exceeds it. A small score matrix alone does not establish memory feasibility.

Bounded batches of windows can reduce simultaneous score storage (256 windows require 8 MiB FP16 scores), with explicit synchronization and copy costs. Streaming/recomputation may reduce full-map storage, but exact global channel statistics need a whole-image reduction and a later application pass. Ordinary independent tiles change a global gate or transposed-channel operator. No tiled speedup, exact equivalence or fused-kernel availability is presumed. Arithmetic can reject a candidate; it cannot predict milliseconds, memory-bandwidth limits, kernel-launch overhead or cross-vendor support.

## Fixed prospective experiment contract

**Nothing in this section has been executed or newly authorized.** A019 must adopt the contract after A018 source/license review and Wave 2 acceptance, reserve the remaining campaign budget, and stop if that budget is smaller. No GPU, paid API, install, data download or weight download is part of this plan.

### Controls and six finite variants

Use one original common 48-channel CNN: replicated 3×3 stem `3→48`, two residual blocks each `3×3 48→48`, ReLU, `3×3 48→48`, then replicated 3×3 projection `48→3*s*s` and the A013-approved shuffle order. All convolutions have biases. Add its RGB residual to A011 half-pixel bilinear, initializing the final projection to zero. ReLU follows the stem. No batch normalization, dropout, pretrained weights or learned resampling. A019 must reconcile this common control with A012's accepted CNN and A013's channel ordering before execution; any changed architecture requires recounted costs, not silent substitution.

Train exactly five architectures at each scale, three seeds each (`11,23,47`): **30 runs maximum**, plus the deterministic bilinear reference:

1. **B0:** A011 bilinear only, no training or trainable parameters.
2. **B1:** The common CNN; attention slot is identity.
3. **G:** B1 plus channel gate after each residual block. Let the last MLP weights/bias be zero and use `2*sigmoid` so the initial gate is one. The MLP includes biases, `48→6`, ReLU, `6→48`; each gate has 630 parameters.
4. **P:** B1 plus the declared spatial gate after each residual block. Zero-initialize its 98 kernel weights and one bias, use `2*sigmoid`, initial gate one; 99 parameters per gate.
5. **W:** B1 plus two residual window modules in the same slots: first unshifted, second shifted `(4,4)` LR pixels. Each uses per-token LayerNorm (epsilon `1e-5`, learned affine), bias-free Q/K/V and output projection, four heads, no relative-position parameter and no MLP. Initialize output projection to zero. Exclude padded keys, discard padded queries, and mask cyclic-wrap cross-region links so image boundaries never connect through rolling. Restore original coordinates and crop to H×W after each module. Do not pass a wholly masked row into softmax. Singleton and odd dimensions need explicit cases. Attention logits/softmax use FP32.
6. **T:** B1 plus two residual channel modules in the same slots: LayerNorm as above, bias-free pointwise Q/K/V and 3×3 depthwise projections with replicate boundaries, `h=4`, normalize each Q/K channel vector over N with `max(L2norm,1e-6)`, channel logits `Q*K^T` with fixed temperature one, row-softmax, multiplication by V, bias-free output projection initialized to zero. No feed-forward module. This is an original fully specified ablation, not exact Restormer replication.

G/P/W/T preserve B1 at initialization, so the comparison does not start with arbitrary attenuation of features. Identical example order and seed labels permit paired comparisons, but different parameter counts and MAC remain visible. This is an equal-update, equal-wall-cap experiment, **not equal compute**; report consumed updates/time and complete model MAC/parameters. No best-seed selection or additional hyperparameter search.

### Data, training, timing and hard stops

Use only future original synthetic linear RGB arrays in `[0,1]`: constants, ramps, aligned and slanted edges, impulses, checkerboards, sinusoids and colored geometric overlays. A019 must freeze generator code, seeds, exact image manifests and content hashes before any run; a missing manifest blocks execution. Fix 256 training, 64 validation and 64 untouched test HR tiles per scale, each representing 32×32 LR pixels; disjoint image seeds `0..255`, `1000..1063`, `2000..2063` and a recorded family mix. Generate HR targets first and use A011's exact s×s block means. Do not treat this synthetic distribution as natural-renderer validity.

For every run: batch four; FP32; CPU; one intra-op and one inter-op thread; Adam with learning rate `1e-3`, betas `(0.9,0.999)`, epsilon `1e-8`, weight decay zero; linear-RGB mean absolute error; exactly 128 updates unless a hard cap stops the run; no schedule, augmentation, tuning or early stopping on validation quality. Use the final checkpoint only. Training plus one validation/test pass is capped at **30 seconds/run**, **900 seconds across all 30 runs**, and **2 GiB process RSS**. A cap hit yields an incomplete run; never compare its fewer updates as though equal training completed. Check cancellation and time every update. Checkpoint only at update 64 and 128; at most two checkpoints per run, 256 MiB aggregate artifacts. Reject a run before starting if projected checkpoint/storage allowance cannot fit.

Separate, later CPU profiling has **180 seconds total**, and correctness fixtures have **60 seconds total**: the whole proposed stage is at most **1,140 seconds of sequential owned-command wall time**, subject to smaller canonical remaining wall/compute limits. These budgets include startup/cleanup and cannot roll over. A maximum of one infrastructure retry is permitted only by replacing a failed attempt inside the same totals; no quality-driven retry. Record wall and process CPU time separately.

Profiling uses B0/B1/G/P/W/T at all three LR resolutions, batch one, FP32, both scales 2×/4×, same thread settings, inference mode, includes boundary padding/partition/copy and output reconstruction. Use five warmups then twenty timed iterations per model/resolution; at most five seconds per cell (36 model/resolution/scale cells = 180 seconds). If the cell cannot complete, record timeout and sample count, not a comparable p95. Report median and nearest-rank p95 (19th sorted value of twenty), peak RSS, estimated/observed temporary allocations and full output equality checks. Preflight known memory failures and mark skipped, never allocate their giant tensors. Global attention is estimates-only. A missing baseline measurement prevents latency-ratio acceptance. Record CPU model, OS, library/build, thread settings and exact commits; Ubuntu 24.04 remains the required CI target, while the current host is Debian.

### Predeclared rejection and promotion

- **Correctness:** reject any nonfinite output/gradient, shape or RGB ordering error, wraparound leakage, invalid softmax row or unexplained boundary/phase mismatch. Before training, every variant must equal the zero-residual bilinear control within `2e-6` absolute FP32 tolerance. Test `1×1`, `1×7`, `7×5`, `8×8`, `9×9`, `17×19` LR inputs, constants, RGB-isolated impulses and a ramp crossing each window edge. Check window partition/reassembly identity exactly. Gates must exclude padding from global reductions. For W, compare masked dense-per-window and chunked-window computations within `2e-6`; never require an independently tiled global T/G result to equal full-image output.
- **Resources:** reject any module above 512 MiB temporary allocation, process RSS above 2 GiB, or completed-cell p95 latency above **1.25× B1** at any required resolution. Timeout/skipped/missing resolution leaves the candidate ineligible for deployment promotion. These are screening limits, not a real-time guarantee; an absolute frame-time target needs later hardware/product definition.
- **Quality:** linear RGB MSE is computed on the complete output without clamping; pooled PSNR is `−10*log10(mean squared error)` with peak one (exact zero MSE reported as infinity). Each seed gets a single pooled test score. Reject if median paired candidate-minus-B1 PSNR is below zero or if any seed regresses by more than **0.10 dB**. Promotion additionally requires median gain at least **0.05 dB** and no mean absolute error increase above **2%** in the separately reported 4-HR-pixel outer border or 1-LR-pixel-wide window-seam neighborhood mapped to HR. For tiny images where border equals whole image, report that overlap; never omit it. Cases where baseline region MAE is zero require candidate region MAE ≤`2e-6` instead of dividing by zero. Reject new out-of-range prediction fraction exceeding B1 by **0.1 percentage point**.
- **Interpretation:** all three seeds at both scales must finish before an attention family can be promoted. Tiny synthetic experiments can falsify this configuration but cannot establish perceptual quality, temporal stability, real-time performance or vendor independence. Report per-family test failures, not just pooled averages. No automatic parameter search follows a failure.

## Arithmetic verification actually performed

The following standard-library-only verifier is embedded for independent re-execution. It checks integer formulas against separately recorded exact expected counts, odd-size padding, head factor and unit conversion. It allocates no image or model tensors and is not a latency benchmark.

<!-- A014-VERIFIER-BEGIN -->
```python
C,h,m,r=48,4,8,8
expected=[
 (360,640,230400,5098202726400,3538944000,2687385600,424673280000,117964800),
 (540,960,522240,25803679334400,8021606400,6046617600,2149908480000,267386880),
 (1080,1920,2073600,412801538457600,31850496000,24186470400,34398535680000,1061683200),
]
for H,W,Np,gm,wm,cm,gb,wb in expected:
 N=H*W
 assert Np==((H+m-1)//m*m)*((W+m-1)//m*m)
 assert gm==3*N*C*C+N*C*C+h*(N*N*(C//h))*2
 assert wm==(Np//(m*m))*(4*m*m*C*C+2*(m*m)**2*C)
 assert cm==4*N*C*C+3*9*N*C+2*h*N*(C//h)**2
 assert gb==2*h*N*N and wb==2*h*(Np//64)*64*64
 assert 4*h*N*N==2*gb
 assert 2*h*(C//h)**2==1152
 assert 2*C*C//r==576
 assert 98*N in (22579200,50803200,203212800)
print('PASS: 3 resolutions, independent MAC/head/padding forms and byte arithmetic')
assert (2*4*522240*64+6*522240*C)/2**20==398.4375
assert 398.4375*2==796.875
assert (540+7)//8*8==544
assert (1+7)//8*8==8 and (9+7)//8*8==16
assert 2*4*256*64*64/2**20==8
assert 30*30+180+60==1140 and 5*2*3==30
print('PASS: padded memory, chunk bound, singleton/odd sizes and exact finite budgets')
```
<!-- A014-VERIFIER-END -->

Remaining acceptance: A020 independently reruns arithmetic and challenges the proposed budgets; A019 freezes one coherent experiment/data/metric manifest with A011–A013 and A017–A018. No runtime capability or maturity promotion follows from this research report.
