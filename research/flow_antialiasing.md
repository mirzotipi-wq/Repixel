# Optical flow, renderer motion and temporal antialiasing

Assignment A016; 2026-12-01. **Research specification awaiting independent acceptance.** No flow estimator, renderer, TAA implementation, dataset, weights, quality benchmark or timing result was produced. Original scalar arithmetic below verifies conventions and counterexamples only.

## 1. Evidence and recommended experiment boundary

- **[F1]** AMD, [FidelityFX Super Resolution 2.3.3 documentation](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-temporal/), inspected 2026-12-01: input motion is current-to-previous; vector units and jitter handling are explicit integration requirements. Its reactive/composition masks address content whose appearance is inadequately described by depth and surface motion, including transparency and animated effects. These are product-specific requirements, not measured RePixel behavior.
- **[F2]** Meister, Hur and Roth, [UnFlow, AAAI 2018](https://cdn.aaai.org/ojs/12276/12276-13-15804-1-2-20201228.pdf), pp. 7252–7253, inspected 2026-12-01: bidirectional flow consistency informs occlusion masks; brightness constancy fails under illumination changes. Their census-based loss is a robustness technique, not a guarantee of valid correspondence. No paper benchmark was reproduced.
- **[F3]** Yang, Liu and Salvi, [A Survey of Temporal Antialiasing Techniques](https://research.nvidia.com/labs/rtr/publication/yang2020survey/), Computer Graphics Forum 2020, inspected 2026-12-01: the author-hosted abstract distinguishes accumulation from history validation and frames TAA as temporally amortized supersampling. Only the landing-page abstract was inspected; the linked full PDF timed out. Detailed mechanisms below are original proposed reasoning, not claims of full-paper review.

The [reference manifest](references/flow_antialiasing.json) records inspected sections, rights evidence and failed retrievals. Recommend a first experiment using original analytic scenes, exact motion and explicit visibility. Then corrupt the vectors in controlled ways. An image-estimated flow arm requires a separately accepted estimator and acquisition/license review. Using exact motion first isolates accumulation and validity errors without conflating them with an unmeasured estimator.

## 2. Motion describes a mapping, not permission to reuse history

| Property | Engine motion vectors | Estimated optical flow |
| --- | --- | --- |
| Definition in this proposal | Project the same surface/material point with current and previous transforms | Infer apparent correspondence between two image observations |
| Inputs | Previous/current camera and object/deformation state, coverage and ideally visibility | Two images; optional priors or depth, with their own declared assumptions |
| Useful control | Analytic vectors can be exact for a declared synthetic surface | Useful when transforms are unavailable or appearance motion differs from geometry |
| Failure questions | Was previous skeletal/deformation state stored? Are particles, UV animation and transparent layers represented? | Is texture sufficient? Are repeated patterns ambiguous? Are brightness, blur and visibility assumptions valid? |
| Fundamental limit | A surface projection can land behind an occluder; correct geometry does not establish visible history | A convincing match can identify the wrong repeated feature; a new surface has no previous visible match |
| Comparison contract | Test geometry correspondence and visibility separately | Measure endpoint error against known correspondence only where defined; separately assess invalid-history classification |

These distinctions are design deductions. A moving specular highlight can cross a stationary surface with zero geometric motion; a transparent mixture can contain several motions in one pixel. Consequently there need not be one vector that perfectly transports the final shaded color. An engine vector is not universal color ground truth, and image flow is not a replacement for a visibility mask. Input provenance must identify which quantity is being evaluated.

## 3. Shared coordinate, jitter and color proposal

Use A011's upper-left outer-edge origin, x right, y down, pixel center `(k+1/2,i+1/2)`, RGB NCHW and exact 2x/4x dimensions. Linear-light SDR fixtures use sRGB primaries and values in `[0,1]`; do not compare encoded sRGB values as if linear. A017/A019 must settle broader HDR/exposure semantics.

Adopt the A015 proposal communicated during this assignment: canonical motion is normalized unjittered UV displacement

`d(u) = u_previous^0 − u_current^0`.

`R_c=(W_c,H_c)` and `R_h=(W_h,H_h)` are current and previous raw dimensions; division/multiplication below is componentwise. `J_c,J_h` are **sample-location offsets in their respective raw pixel units**, not projected geometry shifts. A current raw array index `p=(k,i)` addresses previous raw array coordinate

`q_raw = R_h * ((p + 0.5 + J_c)/R_c + d) − J_h − 0.5`.

At fixed resolution, define the explanatory adapter `B_px=R_c*d`. Then `q_raw=p+B_px+J_c−J_h`. A surface that moved right by one raw pixel has backward `B_px=(-1,0)`. An optical-flow estimator run on jittered images typically returns displacement between raw sample grids: at equal dimensions its canonical adapter is `d=(B_observed−J_c+J_h)/R_c`, assuming the estimator's declared direction is current-to-previous. Do not negate a forward field at the same coordinates and call it an inverse: inverse flow belongs at the mapped position.

For an already reconstructed **unjittered output history** at dimensions `D_h`, sample using `q_out=D_h*(u_current^0+d)−0.5`; do not add a second jitter correction. At fixed raw dimensions an HR displacement is `s*B_px`, but across dynamic resolution changes there is no single interchangeable raw-pixel unit. Use the UV equation with both dimensions. A015 baseline resets on every render/output/viewport size change; the dynamic-resolution equation above is a checked mapping for future work, not permission to retain history across such a change. Crop/viewport changes require explicit transforms or a reset; normalized coordinates alone do not encode them.

A011 replication applies to spatial reconstruction. **Temporal validity is checked before border extension:** reject a historical bilinear footprint if any tap with nonzero weight lies outside history. Never clamp an out-of-frame mapping and mark it valid. Also reject nonfinite vectors, missing history, cuts, invalid exposure metadata and incompatible viewport/scene identity. First-frame output uses current reconstruction only.

## 4. Confidence and failure rules

Confidence is proposed as a collection of observable diagnostics; it is not a calibrated probability. Preserve distinct geometry-valid, correspondence-valid, photometric-compatible and accepted-history masks. Zero vector means stationary, not invalid. Conversely a finite vector means only that arithmetic is possible.

For equal-size, zero-jitter fixtures let `q=p+B(p)` and let `F(q)` be reverse-direction flow sampled at q. Define consistency residual `r_fb=||B(p)+F(q)||_2` in raw pixels. Out-of-bounds q is invalid before sampling. A trial acceptance condition is `r_fb<=0.25` raw pixel, with a predeclared sweep `{0,0.25,0.5,1}`. These are proposed experiment thresholds, not literature defaults or calibrated values. At unequal sizes compute a UV residual then multiply by a declared evaluation resolution; never combine differently scaled pixel vectors directly.

For color, compare `r_photo=mean_RGB |C_c(p)−a*C_h(q)|` only after visibility and exposure checks. Here positive finite `a=E_c/E_h` is explicitly defined by stored pre-exposed values `C=E*L`. The unexposed scene-linear alternative uses `a=1`. A residual threshold sweep `{0,0.01,0.05,0.1}` is meaningful only for the declared normalized SDR domain. Clipped highlights cannot be restored by an exposure ratio. Nonlinear tone mapping, local light changes, shadows and view-dependent shading can break this model even when geometry is correct.

| Failure | Why a naive confidence score misleads | Proposed response and evaluation |
| --- | --- | --- |
| Occlusion/disocclusion | Newly visible background maps to an old foreground sample; geometric vector can still be finite | Visibility/identity/depth consistency rejects reuse; label disocclusion separately from outside-frame motion |
| Uniform region / aperture | Many displacements preserve a constant image, or motion parallel to a straight edge is unconstrained | Texture diagnostic and uncertainty; photometric residual alone cannot certify flow |
| Repeated texture | Wrong-period correspondence can give zero residual and consistent reverse flow | Include period-shift decoys with known geometry; score accepted-history false positives |
| Exposure / brightness changes | Correct flow has nonzero photometric residual | Normalize known exposure; separately reject incompatible appearance; do not relabel every brightness change as geometric error |
| Alpha, particles, reflections | Several layers or appearance motions share one sample | Reactive/material information where available; fall back to current reconstruction and record coverage |
| Motion blur / thin geometry | A pixel integrates multiple times or surfaces | Explicit acquisition model and masks; no assertion that one vector explains its color |

A useful operational rule is: hard-invalid history always receives zero weight. Soft evidence may reduce the weight after hard checks. Neighborhood clipping could reduce stale colors but can also erase fine detail; evaluate it as a separate future arm rather than assuming it fixes motion or preserves detail. Depth comparisons require A017's same-space depth contract; comparing unrelated raw depth conventions is forbidden.

## 5. Original fixtures and checked arithmetic

The following finite examples are mathematical controls, not measured image-quality results. The alias fixture uses periodic mathematical sample phases in [0,1); these are not production jitter offsets, whose canonical range is [-1/2,1/2). The actual protocol below uses only ±1/4 jitter. Correspondence masks refer to the physical scene, even when a color happens to match accidentally.

| Fixture | Inputs and expected result |
| --- | --- |
| Integer translation | Old row `[0,0,1,0,0,0]`, current `[0,0,0,1,0,0]`, `B=-1`, zero jitter. q=`[-1,0,1,2,3,4]`; bounds mask `[0,1,1,1,1,1]`; valid warped row equals current. Reverse flow at q is +1. |
| Static jitter | `p=2`, `J_c=1/4`, `J_h=−1/4`, `B=0`: raw lookup `q=5/2`. An already unjittered history uses zero geometric displacement without this additional half-pixel shift. |
| Dynamic resolution | `W_c=4,W_h=8,p=1,J_c=J_h=0,d=−1/4`: q=`1/2`. Treating −1 current pixel as −1 previous pixel would be wrong. |
| Disocclusion | Old foreground covers indices `{2,3}`, new covers `{3,4}` and moves right one. Current index2 is newly visible background: background geometric `B=0` maps to old foreground index2, so visibility is false despite in-bounds coordinates. Current indices3,4 have `B=−1` and old foreground sources2,3. |
| Brightness | Same stationary radiance `L=1/4`, exposures `E_h=1,E_c=2`: raw residual `1/4`; corrected residual `|1/2−2*(1/4)|=0`. If current brightness is a local lighting change with no known exposure explanation, color reuse is not certified. |
| Alias phase | `L(x)=1/2+1/2*cos(2π(x−1/2))`. A unit-width pixel-area average is exactly1/2 at every phase. Point samples at `x=k+1/2+J` with `J∈{0,1/4,1/2,3/4}` are `[1,1/2,0,1/2]`. Their mean is1/2; individual phase errors are `[1/2,0,−1/2,0]`. Averaging these four phases is an identity for this signal only. |
| Ghost decay | In a vacated pixel with true/current color0 and contaminated history1, a deliberately naive blend `H_n=(1−β)*0+β*H_(n−1)` with β=3/4 gives `[3/4,9/16,27/64,81/256]`; after four frames stale energy remains81/256. A hard validity reset gives0 immediately. |
| Ambiguity | Constant row1/2 and a repeated period2 pattern each admit wrong mappings with zero color residual. A reverse field constructed to invert that wrong mapping also has zero cycle residual; these scores cannot prove correctness. |

<!-- A016-VERIFIER-BEGIN -->
```python
from fractions import Fraction as Q
from math import cos, pi
old=[0,0,1,0,0,0]; current=[0,0,0,1,0,0]
q=[p-1 for p in range(6)]
valid=[int(0<=x<6) for x in q]
assert q==[-1,0,1,2,3,4] and valid==[0,1,1,1,1,1]
assert all(old[q[p]]==current[p] for p in range(6) if valid[p])
assert Q(2)+Q(1,4)-Q(-1,4)==Q(5,2)
assert 8*((Q(1)+Q(1,2))/4-Q(1,4))-Q(1,2)==Q(1,2)
old_fg={2,3}; new_fg={3,4}
assert 2 in old_fg and 2 not in new_fg
assert {x-1 for x in new_fg}==old_fg
assert abs(Q(1,2)-Q(1,4))==Q(1,4)
assert abs(Q(1,2)-2*Q(1,4))==0
samples=[.5+.5*cos(2*pi*j) for j in (0,.25,.5,.75)]
assert all(abs(a-b)<1e-14 for a,b in zip(samples,[1,.5,0,.5]))
assert abs(sum(samples)/4-.5)<1e-14
assert [Q(3,4)**n for n in range(1,5)]==[Q(3,4),Q(9,16),Q(27,64),Q(81,256)]
assert abs(Q(1,2)-Q(1,2))==0 and -2+2==0
print('PASS: eight original scalar fixture groups; no image/flow/quality benchmark')
```
<!-- A016-VERIFIER-END -->

## 6. Proposed aliasing, flicker and ghosting protocols

All protocols below are **unexecuted**. Use original 64×48 raw analytic scenes, scales2 and4, 32 frames at an assigned 1/60s interval; this interval is synthetic time, not measured runtime. Store per-frame transforms, jitter, exposure, object IDs, exact visible correspondences, hard validity masks and high-resolution pixel-area ground truth. Use phase schedule `(-1/4,-1/4),(1/4,-1/4),(1/4,1/4),(-1/4,1/4)` repeated. Declare box versus point measurement explicitly. Static, x/y translation of1/4 and1 raw pixel/frame, occluder motion, brightness steps at frame16 and cuts at frame24 are separate cases. Scene definitions must preserve linear colors in `[0,1]`. No downloaded content is needed.

Common comparison arms: current-only A011 bilinear; exact-vector temporal blend with β∈{0,1/2,3/4,9/10}; the same with hard visibility gates; same with proposed residual thresholds. Wrong-sign, zero, +1-pixel bias, missing and nonfinite vector controls expose convention errors. An estimated-flow arm remains pending a separate accepted implementation. Hold jitter, inputs, ground truth and initial history fixed. Report full sequence and frames8–31 separately; never hide initialization/reset failures by reporting only steady state.

**Aliasing protocol.** Use analytic sinusoidal gratings at0.25,0.5,0.75 and1 cycles/raw pixel, orientations0°,45°,90° and all four phases. Integrate the declared area footprint analytically (or validate any quadrature tolerance before using it). Report RGB mean absolute error against area ground truth and phase-dependent amplitude error for each frequency; retain sharpness/contrast error alongside temporal metrics so constant output cannot win by erasing detail. A011's block average and these analytic point/area examples are distinct acquisition models; compare within one model at a time. Ground truth at HR uses HR pixel areas, not LR means repeated to HR.

**Flicker protocol.** Use static high-frequency gratings and thin lines, then motion-compensated moving equivalents. Let `e_t=Y(output_t)−Y(truth_t)` at corresponding ground-truth surface locations with `Y=.2126R+.7152G+.0722B` (chosen linear-sRGB luminance metric). Report `mean |e_t−warp_GT(e_(t−1))|` on a fixed, externally supplied pairwise-visible mask, plus per-track temporal standard deviation and ordinary frame error. Exposure normalization follows section4. Do not measure raw frame differences during motion or lighting changes as flicker. Report mask count/coverage; an empty mask is N/A, never zero. Estimated-method masks must not choose the scoring region.

**Ghosting protocol.** Move an opaque white rectangle over black background, then stop/remove it at frame16. Known disocclusion/vacated pixels define a fixed trailing region and exact black target. Report per-frame mean and maximum absolute error there, summed error over frames16–31, and first frame with error<=0.01 for three consecutive frames; if absent, report censored beyond frame31. Also report newly covered foreground error and temporal noise to expose oversuppression. Use reset and no-reset controls. This measures stale history in a controlled scene, not overall perceptual quality.

**Flow/validity protocol.** Where correspondence exists, report mean/p95 endpoint error in declared raw evaluation pixels and count. Score accepted-history false-positive fraction on oracle-invalid pixels and false-negative fraction on oracle-valid pixels with denominators shown. A missing reverse flow disables that diagnostic; it must not silently pass. Separate occlusion, out-of-frame, brightness-only, texture ambiguity and invalid-number cases. No universal threshold or production accuracy is established by the proposed sweeps.

## 7. Handoff and acceptance boundary

A015 owns final history lifecycle and canonical motion choices; A017 owns depth/exposure details; A019 must reconcile those with this proposal before implementation. Preserve UV direction, independent per-frame dimensions, jitter meaning, raw-versus-output-history distinction and hard-invalid precedence. Carry every fixture into future implementation checks with exact rational expectations and declared float tolerance (1e-6 for these small float32 values). A020 should independently rerun the scalar verifier, inspect source rights and challenge the fixed scoring masks, phase/reference definitions and ghosting censor rule.

Stop any future smoke experiment after the declared32 frames per case, fail on nonfinite output or hard-invalid history reuse, and archive unsuccessful runs. Resource budgets and authorization belong in A019 before execution. No latency, GPU portability, training, neural accuracy, PSNR/SSIM, flicker reduction or ghosting improvement is claimed here. The only executed evidence is source inspection, bounded arithmetic and report/scope validation.
