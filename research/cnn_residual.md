# Small CNN and residual candidates for RePixel

Assignment A012 · research specification · 2026-12-01 · base `7520992a8c0013b784e520da1999799081cc0f11`

## Status and evidence boundary

**Proposed original configurations:** Plain24 and Res16x3, each with separate native 2x and 4x models. They are deliberately small starting points, not reproductions of published networks or claims of architectural novelty. No reusable model implementation, training, dataset acquisition, pretrained weights, quality measurement, runtime benchmark or GPU work was performed. The observed evidence here is source inspection and bounded integer arithmetic. Independent acceptance and the Wave 2 implementation gate remain outstanding.

Consumed complete context `.agents/reports/contexts/A012.json` (SHA256 `36d93c2b2e46d0eb073005147ffdd352fa05fc63e52c6666618879eede9984a0`) and concise Wave 1 handoff (SHA256 `6b1d127965d129f906862eb4d0fa588c8487106b06ee826ad3fb4a75e6fcfc23`). The `transition_review` in `.agents/reports/waves/01_audit.json` is approved and binds both hashes. Neither approval authorizes implementation or training in this assignment.

## Primary evidence and design rationale

Shi et al. introduce learned low-resolution features followed by subpixel rearrangement [R1, Section 2]. This motivates doing every learned convolution on the LR grid. Lim et al. remove batch normalization from their SR residual blocks and describe residual scaling of 0.1 in their larger EDSR model [R2, Sections 3.1–3.2]. These are reasons to test a normalization-free small residual candidate; they do not establish that scaling, width or depth is optimal here. Both candidates below use the same output operator and pixel-space skip to reduce comparison confounds. Residual scaling 0.1 is a fixed research choice, not a learned parameter.

Neither the quality gains nor the hardware-specific speed claims in those papers are RePixel results. Their datasets, larger models, initialization, losses and hardware differ. We do not transfer their numerical results into our expected outcome. The operator contract follows the official Conv2d and PixelShuffle definitions [R3–R4]; all candidate counts and budgets below are our derivations.

## Common tensor and sampling contract

Input `x` is contiguous NCHW FP32, shape `(N,3,H,W)`, channel order RGB, with positive integer N,H,W. Scale `r` is exactly 2 or 4; output is `(N,3,rH,rW)`. This proposal uses finite, scene-linear RGB in [0,1], opaque SDR synthetic fixtures, no gamma encoding in the network, no channel mean subtraction, and no exposure normalization. HDR, alpha, temporal data and engine motion/depth inputs are outside this candidate contract. A019 must reconcile these provisional choices with A011/A013 before implementation; changing them creates a named protocol revision.

Every convolution below uses a 3x3 kernel, stride 1, dilation 1, groups 1, one zero-padded LR pixel on each side, and a learned bias for every output channel. Thus `Hout=floor((H+2-2-1)/1+1)=H`, including H=1; W is identical [R3]. There are no pooling, normalization, dropout, depthwise groups, hidden projections or implicit trainable parameters. All ReLUs are `max(t,0)`. All adds and scalar multiplications preserve shape and carry no parameters. The learned branch is unconstrained at output: no sigmoid, ReLU or clipping before loss/metrics.

Define the shared nonlearned baseline `B_r(x)` by bilinear upsampling with half-pixel coordinates `u=(j+0.5)/r-0.5`, `v=(i+0.5)/r-0.5`, clamped source indices at borders, and no antialiasing filter on enlargement. Output dimensions are explicitly `(rH,rW)`. This is a specified operation, not an assumption about a library default. Both candidates output `B_r(x) + PixelShuffle_r(z)`.

Head channels are `3r²`: 12 for 2x and 48 for 4x. For `c in [0,2]`, `a,b in [0,r-1]`, channel order is `y[n,c,rh+a,rw+b] = z[n,c*r*r+a*r+b,h,w]` [R4]. This preserves exactly `3r²NHW` values. A native 4x run uses its own 48-channel head and one shuffle by 4; it never invokes the 2x model twice. Scale-specific models have separately initialized trunks and heads, no shared weights and no cross-scale pretraining. Loading both complete scale models therefore sums their parameter counts.

## Candidate A: Plain24

A three-layer feature trunk followed by the scale-specific reconstruction head. All four convolutions have biases. The following table enumerates every operation; a dash means no learned bias or parameter exists.

| Operation | Input channels | Output shape | Weights | Biases | Parameters |
|---|---:|---|---:|---:|---:|
| A1 Conv3x3 | 3 | N,24,H,W | 648 | 24 | 672 |
| A1 ReLU | 24 | N,24,H,W | 0 | — | 0 |
| A2 Conv3x3 | 24 | N,24,H,W | 5,184 | 24 | 5,208 |
| A2 ReLU | 24 | N,24,H,W | 0 | — | 0 |
| A3 Conv3x3 | 24 | N,24,H,W | 5,184 | 24 | 5,208 |
| A3 ReLU | 24 | N,24,H,W | 0 | — | 0 |
| A4 Conv3x3 head | 24 | N,3r²,H,W | 648r² | 3r² | 651r² |
| PixelShuffle_r | 3r² | N,3,rH,rW | 0 | — | 0 |
| B_r(x) | 3 | N,3,rH,rW | 0 | — | 0 |
| Final pixel add | 3 + 3 | N,3,rH,rW | 0 | — | 0 |

`P_A=11,088+651r²`; the longest learned dependency spans 9x9 LR pixels (four 3x3 convolutions). This does not mean it can reconstruct all frequencies from those pixels.

## Candidate B: Res16x3

A linear stem and three independent residual blocks, each `f_k=f_(k-1)+0.1*C_k2(ReLU(C_k1(f_(k-1))))`. There is no activation after a block addition and no extra long feature skip. All eight convolutions have biases. Each block has its own weights; none are recurrently shared.

| Operation | Input channels | Output shape | Weights | Biases | Parameters |
|---|---:|---|---:|---:|---:|
| Stem Conv3x3 | 3 | N,16,H,W | 432 | 16 | 448 |
| Block1 Conv1 | 16 | N,16,H,W | 2,304 | 16 | 2,320 |
| Block1 ReLU | 16 | N,16,H,W | 0 | — | 0 |
| Block1 Conv2 | 16 | N,16,H,W | 2,304 | 16 | 2,320 |
| Block1 multiply by 0.1 | 16 | N,16,H,W | 0 | — | 0 |
| Block1 add its input | 16 + 16 | N,16,H,W | 0 | — | 0 |
| Block2 Conv1 | 16 | N,16,H,W | 2,304 | 16 | 2,320 |
| Block2 ReLU | 16 | N,16,H,W | 0 | — | 0 |
| Block2 Conv2 | 16 | N,16,H,W | 2,304 | 16 | 2,320 |
| Block2 multiply by 0.1 | 16 | N,16,H,W | 0 | — | 0 |
| Block2 add its input | 16 + 16 | N,16,H,W | 0 | — | 0 |
| Block3 Conv1 | 16 | N,16,H,W | 2,304 | 16 | 2,320 |
| Block3 ReLU | 16 | N,16,H,W | 0 | — | 0 |
| Block3 Conv2 | 16 | N,16,H,W | 2,304 | 16 | 2,320 |
| Block3 multiply by 0.1 | 16 | N,16,H,W | 0 | — | 0 |
| Block3 add its input | 16 + 16 | N,16,H,W | 0 | — | 0 |
| Head Conv3x3 | 16 | N,3r²,H,W | 432r² | 3r² | 435r² |
| PixelShuffle_r | 3r² | N,3,rH,rW | 0 | — | 0 |
| B_r(x) | 3 | N,3,rH,rW | 0 | — | 0 |
| Final pixel add | 3 + 3 | N,3,rH,rW | 0 | — | 0 |

`P_B=14,368+435r²`; the longest learned dependency spans 17x17 LR pixels (eight 3x3 convolutions), alongside shorter residual paths. Fixed 0.1 factors are counted as arithmetic and not parameters.

## Exact arithmetic and explicit cost model

For a dense convolution, `P=9*C_in*C_out+C_out`; dense forward MACs are `9*N*H*W*C_in*C_out`. Count one multiplication with accumulation as one MAC, even for zero-padded taps. Bias adds, nonlinearities, interpolation, rearrangement and residual adds are excluded from the MAC column. This is an algorithmic dense count, not a measured instruction count or latency.

Let `L=N*H*W`. Conv MACs are `(11,016+648r²)L` for A and `(14,256+432r²)L` for B. Report convolution FLOPs as exactly `2*MAC` by the multiply-plus-accumulate convention; an exact dot product counting its first term differently will have a different scalar-operation total. Bias adds are `(72+3r²)L` for A and `(112+3r²)L` for B. ReLU comparisons are 72L and 48L respectively, reported separately from floating-point arithmetic. B adds 48L scalar multiplies and 48L residual additions. Both add `3r²L` for the final pixel skip. The specified direct four-tap bilinear implementation adds `21r²L` scalar arithmetic operations (four multiplies and three additions per output value), assuming its weights are precomputed and excluding coordinate/index generation. Shuffle has zero mathematical FLOPs but a materialized shuffle reads and writes `24r²L` bytes in FP32. Border handling, allocation, cache traffic, layout conversion and kernel workspaces can dominate and are not represented by MACs.

| Model | Scale | Parameters | MACs / LR pixel | MACs, N=1 H=W=64 | Conv GFLOPs, same 64² input | FP32 parameter bytes |
|---|---:|---:|---:|---:|---:|---:|
| Plain24 | 2 | 13,692 | 13,608 | 55,738,368 | 0.111476736 | 54,768 |
| Plain24 | 4 | 21,504 | 21,384 | 87,588,864 | 0.175177728 | 86,016 |
| Res16x3 | 2 | 16,108 | 15,984 | 65,470,464 | 0.130940928 | 64,432 |
| Res16x3 | 4 | 21,328 | 21,168 | 86,704,128 | 0.173408256 | 85,312 |

At LR 960x540, these models require respectively 7.0543872, 11.0854656, 8.2861056 and 10.9734912 convolution GMACs per frame in table order. These are computed estimates; they do not prove 1080p/4K real-time performance. For the same HR 1920x1080 output, 2x takes LR 960x540 and 4x takes LR 480x270, so do not compare the same-LR entries as same-output workload measurements. Both installed scales total 35,196 parameters for A and 37,436 for B.

### Memory assumptions

FP32 parameters occupy `4P` bytes. FP32 training with parameters, gradients and Adam's two moments needs `16P` bytes for those four arrays alone; this excludes saved activations, input/target, allocator overhead, optimizer temporaries and backend workspaces. No VRAM or process peak has been measured.

For an explicit conservative **named forward tensor ledger**, retain input plus every separately materialized operation output until forward completes, with no reuse/in-place/fusion. A retains three conv features and three ReLU features, so activation storage is `4L*(147+12r²)` bytes: input 3, features 144, head/shuffle/baseline/final each 3r². B retains stem 16 plus each block's five outputs (two conv, ReLU, scaled branch, add), so it is `4L*(259+12r²)` bytes. At N=1,H=W=64 these are 3,194,880 / 5,554,176 bytes for A at 2x/4x and 5,029,888 / 7,389,184 for B. Add weights separately. This is a reproducible ledger for that schedule, not an upper bound on framework RSS: zero-padding materialization, autograd buffers, convolution workspaces and parallel kernels remain unknown. A streaming implementation can release tensors and use less than this ledger. FP16 tensor storage would halve those particular arrays, without establishing accuracy, throughput or total training memory.

### Reproduction and observed verification

The following bounded standard-library arithmetic program was executed using `python -B` from this worktree. It checks independently summed layer counts against closed forms, exact table numbers, output shapes for singleton/odd/even inputs, and the memory ledger. It does not build or execute a network.

```python
expected = {'Plain24': [(13692,13608),(21504,21384)],
            'Res16x3': [(16108,15984),(21328,21168)]}
for name,c,n in [('Plain24',24,2),('Res16x3',16,6)]:
    for index,r in enumerate((2,4)):
        layers=[(3,c)]+[(c,c)]*n+[(c,3*r*r)]
        p=sum(9*a*b+b for a,b in layers)
        m=sum(9*a*b for a,b in layers)
        closed_p=(11088+651*r*r if c==24 else 14368+435*r*r)
        closed_m=(11016+648*r*r if c==24 else 14256+432*r*r)
        assert (p,m)==expected[name][index]==(closed_p,closed_m)
        for h,w in [(1,1),(7,11),(8,12)]:
            assert (h+2-(3-1)-1)//1+1==h
            assert 3*r*r*h*w==3*(r*h)*(r*w)
        ledger=4*64*64*((147 if c==24 else 259)+12*r*r)
        print(name,r,p,m,m*4096,ledger)
```

Observed: all assertions passed; four output rows match the parameter/MAC/memory table. Shape examples `(1,3,7,11)` map to `(1,3,14,22)` and `(1,3,28,44)`; `(1,3,8,12)` maps to `(1,3,16,24)` and `(1,3,32,48)`. Direct sum verifies counts independently of the simplified formulas. Constant/impulse/checkerboard **network behavior is not tested** by arithmetic; that remains an implementation gate. Arithmetic is stronger than an unsupported estimate but weaker than instantiated model and profiler checks.

## Fixed future comparison and stopping criteria

This is a proposal for a later, separately reviewed CPU experiment. It does not reserve resources, change policy or authorize execution before Wave 2 exit. The coordinator must first fit it inside remaining campaign resources; reduce the entire protocol uniformly before starting if needed and record a new version. Never silently extend a stopped run.

1. Freeze A011/A013 tensor/border/color/shuffle conventions and A017/A018 licensing/metric choices. Use original deterministic procedural scenes only: constants, ramps, slanted edges, thin lines, impulses, checkerboards, sinusoidal patterns and bounded random textures. Freeze generator, scene IDs and exact bytes/hashes before training. Scene-disjoint 256 train / 32 validation / 32 test examples per scale; disjoint generator seed ranges 0–255 / 1000–1031 / 2000–2031. Patch input is always 16x16 LR with corresponding 32x32 or 64x64 HR. LR is aligned nonoverlapping r-by-r area averaging of HR, with no added noise; record this simple synthetic degradation's limited realism. Do not choose generator or hyperparameters from test results.
2. Run both models at each scale with initialization seeds 11,23,47: 12 runs. Within each seed and scale, use identical example order, 100 updates, batch size 1, mean RGB L1 loss over all HR pixels, Adam lr=0.001, betas=(0.9,0.999), eps=1e-8, weight_decay=0, no scheduler, no augmentation, FP32, one CPU thread, deterministic operators and no compilation. Initialize every non-head convolution with independent zero-mean Gaussian weights of std=sqrt(2/(9*C_in)); biases zero. Initialize the final head weights/biases to zero so the initial result is exactly the common bilinear baseline. The first step's zero trunk gradient is expected, and shared by both candidates. No pretrained warm start or checkpoint reuse between runs.
3. Evaluate the fixed final update-100 checkpoint; no best-of-validation checkpoint selection or early-success stopping. Every run has a 60-second owned CPU wall cap, the entire experiment a 900-second wall cap including generation/evaluation, and a 1-GiB process RSS abort threshold. The 12 run caps sum to 720 seconds, leaving at most 180 seconds for overhead. Observe caps with the approved runner; abort immediately on nonfinite input/output/loss/gradient, shape mismatch or failed deterministic rerun. Timeout or memory termination means incomplete evidence, not a bad quality score or permission to enlarge resources. Interrupted runs preserve seed, last step, elapsed time and stop reason.
4. Compare with the same bilinear baseline and nearest-neighbor baseline at both scales. Report full-frame RGB MSE/PSNR with data_range=1 and no clipping/crop; PSNR=10log10(1/MSE), infinite when MSE=0. Report exact-match cases separately and use pooled MSE across fixed test pixels before aggregate PSNR so perfect constants do not distort averages. Also report per-scene-family pooled MSE/PSNR, MAE, worst-case absolute error, edge/border errors and overshoot fraction. No LPIPS/SSIM claims without a separately fixed implementation. Report every seed and median of the three seed-level pooled PSNRs, no statistical significance claim from three seeds.
5. Retain both candidates unless one meets the predeclared promotion rule: all 12 runs complete; promoted model's median test pooled PSNR is at least 0.10 dB above bilinear at its scale, no scene-family median PSNR is more than 0.10 dB worse, outputs stay finite, and no phase/checkerboard artifact gate fails. Among qualifying candidates, require at least 0.10 dB median advantage over the other to declare a quality preference; otherwise report a tie and compare resource cost. These margins are proposed engineering thresholds, not demonstrated perceptual significance. Before training, zero-head outputs must match the specified bilinear baseline within max absolute error 1e-6 on constant, impulse, edge and checkerboard fixtures, at all r² phases and singleton/odd/even dimensions. For trained models, evaluate constant RGB levels 0, 0.25, 0.5, 0.75 and 1 on 32x32 LR fields; discard an 8-LR-pixel border, compute each output phase mean per channel, and reject if the largest phase-mean difference exceeds 1/255. This fixed artifact threshold is an engineering screen, not a perceptual guarantee. Any indexing/alignment error blocks promotion regardless of aggregate score.
6. Separately measure CPU inference only after correctness: same host/runtime/thread/dtype, N=1 at LR 64x64 and 128x128, 5 warmups plus 20 timed complete forwards, median/p95 and baseline process RSS/peak RSS recorded. Include interpolation, shuffle and final add; exclude I/O and preprocessing only if stated. Set a 60-second aggregate timing cap within the 900-second total. Incomplete timing is unknown. Quality budget uses equal updates and identical exposure; it is **not equal compute**: B costs about 17.46% more conv MACs at 2x and about 1.01% fewer at 4x. Report that tradeoff without inferring faster execution from MACs. No GPU or real-time claim follows from CPU measurements.

## Alternatives, risks and next gates

Pre-upsampled HR CNNs multiply feature-grid work by r²; keep as a future operator ablation rather than changing this comparison. Two sequential 2x heads at 4x alter both intermediate grid work and receptive fields; a later explicit ablation may test them. Batch normalization, attention, depthwise separable filters and perceptual/adversarial losses add independent questions and are deferred. The 0.1 block scaling could undertrain this tiny residual model under 100 updates; a later scale=1 ablation needs a new fixed budget, not retrospective tuning. The small synthetic test measures plumbing and narrow pattern fit, not real scene reconstruction quality.

Before an implementation assignment: reconcile shared contracts; approve original fixture manifest and frozen comparison; implement layer-count/shape/shuffle tests; instantiate actual parameter counts; test gradients and fixed zero-head baseline; measure actual memory and include uncertainty. Before any external code/figure/data/weight acquisition: obtain an asset-specific provenance/license review. No dependency, policy, campaign state or capability level is changed here.

## References and incorporation restrictions

All sources retrieved 2026-12-01; machine-readable metadata is in `research/references/cnn_residual.json`.

- **R1:** Shi et al., CVPR 2016, [primary paper](https://www.cv-foundation.org/openaccess/content_cvpr_2016/papers/Shi_Real-Time_Single_Image_CVPR_2016_paper.pdf), [publisher-hosted notice](https://www.cv-foundation.org/openaccess/content_cvpr_2016/html/Shi_Real-Time_Single_Image_CVPR_2016_paper.html). CVF states copyright remains with authors/rightsholders; access does not grant a general code, figure, dataset or weight redistribution license. Only paraphrased ideas are used.
- **R2:** Lim et al., CVPR Workshops 2017, [author-submitted primary text, version 1](https://arxiv.org/html/1707.02921v1), [CVF record](https://openaccess.thecvf.com/content_cvpr_2017_workshops/w12/html/Lim_Enhanced_Deep_Residual_CVPR_2017_paper.html). arXiv labels this version with its perpetual non-exclusive distribution license; that is not an open-source license for separate author code/weights. No figure, source code or weight artifact is incorporated. Direct CVF opens returned HTTP 403; the primary arXiv text and CVF search-indexed record were inspected instead.
- **R3:** [Official PyTorch 2.15 Conv2d documentation](https://docs.pytorch.org/docs/2.15/generated/torch.nn.Conv2d.html), parameters/shape sections. API semantics only; no documentation text or implementation code is copied. Dependency artifact notices remain a separate repository inventory concern.
- **R4:** [Official PyTorch 2.15 PixelShuffle documentation](https://docs.pytorch.org/docs/2.15/generated/torch.nn.PixelShuffle.html), shape section. API semantics only; no code, figures or model artifacts acquired. Stable documentation redirected to 2.15 at retrieval; runtime execution was not inferred from documentation access.
