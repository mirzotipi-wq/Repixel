# Temporal reconstruction: motion, history and disocclusion contract

A015, 2026-12-01. **Original proposed research specification, awaiting independent acceptance.** This document creates no runtime, neural model, acquired asset, benchmark or renderer integration. The embedded standard-library verifier checks small arithmetic fixtures only. It extends A011's [spatial contract](spatial_sampling.md): upper-left edge origin, right/down axes, half-pixel centers, linear-light color, explicit dimensions and replicated borders for current-image spatial reconstruction.

## 1. Primary evidence and incorporation boundary

- **T1:** AMD, [FidelityFX Super Resolution 2.3.3 manual](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-temporal/), inspected 2026-12-01, sections “Providing motion vectors,” input jitter, and camera discontinuities. The documented motion points from the current pixel to its previous-frame position. Jitter is excluded unless the cancellation flag is used. The manual describes reactive masks for content lacking reliable depth/motion and resetting on camera cuts. These are source facts, not RePixel measurements.
- **T2:** Lei Yang, Shiqiu Liu and Marco Salvi, [A Survey of Temporal Antialiasing Techniques](https://research.nvidia.com/labs/rtr/publication/yang2020survey/), July 2020, Computer Graphics Forum; author/institution publication page and abstract inspected 2026-12-01. The abstract separates sample accumulation from history validation and identifies unresolved image-quality challenges. Only that inspected abstract is used here; this assignment does not claim a full-paper review.
- **T3:** AMD, [FSR2 repository license](https://github.com/GPUOpen-Effects/FidelityFX-FSR2/blob/master/LICENSE.txt), inspected 2026-12-01. This is an MIT-form grant for the identified software and associated documentation, requiring retention of copyright/permission notices. It is not a blanket grant for unrelated web figures, datasets or weights.

Every rule and number below is an **original RePixel design proposal or derivation** unless attributed above. No external source text, implementation, figure or binary is incorporated. The exact URLs, retrieved scope, mutable-version limitation and bounded rights decisions are recorded in [temporal_reconstruction.json](references/temporal_reconstruction.json). The proprietary paper/web-page reproduction rights have not been established; reading, linking and original paraphrase do not authorize redistributing their figures or copying code. Future incorporation requires artifact-specific review.

## 2. Frame record and coordinate spaces

For frame `t`, record frame/sequence IDs, monotonic timestamp, render dimensions `R_t=(W_t,H_t)`, output dimensions `O_t`, active viewport origin/extent, two-component jitter `J_t`, projection/view and previous-object transforms or equivalent supplied correspondences, color metadata, exposure `E_t`, motion-validity flags, and reset reason. Dimensions are positive integer pixel counts. UV is relative to the active viewport; an atlas offset must be removed before normalization. Baseline input/output sizes obey A011's exact 2x/4x scale; there is no implicit crop, aspect correction or allocation-size-as-viewport substitution.

Array coordinates have integer centers; edge coordinates have centers `k+1/2`. Normalized edge UV is dimensionless, origin top left, x right and y down. All two-component arithmetic below is componentwise. The float32 conceptual inputs are color `[N,3,H,W]`, motion `[N,2,H,W]`, depth and predicted previous depth `[N,1,H,W]`, and validity masks on the same render grid. Histories use the output grid and independent per-sequence/batch-member state. No history sharing across batch members is allowed.

Define jitter as a **sampling offset** in current render-pixel widths: raw sample index `k` measures the unjittered image at

`u_t^0 = (k + 1/2 + J_t) / R_t`.

Positive `J_x` samples farther right; positive `J_y` farther down. This sign is a definition, not an assumption about an engine's projection-matrix API. Thus the jittered raster projection of a fixed point is `u_t^j = u_t^0 - J_t/R_t`. An adapter that accepts a projection shift must verify this relation with a fixed point; invert the supplied sign when necessary. The intended subpixel range is `[-1/2,1/2)` on each axis; record the actual sequence and index, and reject nonfinite/out-of-contract metadata.

### Motion contract

Store **backward, jitter-free normalized UV displacement** at the current sample:

`d_t = u_(t-1)^0 - u_t^0`.

The vector denotes the same surface/material point, not a difference between two unrelated screen pixels. It includes camera and object motion, including deformation when supported. Zero is a valid static displacement; missing data must have an invalid flag. Motion is displacement over the recorded frame pair, not pixels/second. Do not multiply it by frame duration again.

| Adapter input | Conversion into `d_t` |
| --- | --- |
| Backward displacement in current render pixels | divide by `R_t` |
| Backward displacement in output pixels | divide by declared output dimensions used by the producer |
| Difference of raw pixel coordinates with changing dimensions | convert both endpoints to normalized unjittered UV separately; division of their difference is insufficient |
| Unjittered NDC endpoint difference with x right/y up and range `[-1,1]` | `(delta_x/2, -delta_y/2)` after each homogeneous divide |
| Backward jittered UV displacement `d_j=u_prev^j-u_cur^j` | `d_t=d_j+J_prev/R_prev-J_t/R_t` |
| Forward flow defined on previous pixels | requires inversion/visibility handling onto the current grid; negation alone at the same array index is generally wrong |

For geometry, obtain each endpoint from its own frame's unjittered transform and perspective divide: `clip_t=P_t V_t M_t X_t`, `clip_prev=P_prev V_prev M_prev X_prev`. Deformation must use the same material-point correspondence and previous deformation. Transform both NDC endpoints to this document's UV convention before subtracting. Reject missing correspondence, invalid divide, nonfinite values, or endpoints behind/outside the accepted camera volume. A 2D vector alone cannot predict previous-view depth for general object motion.

## 3. Three different lookups

**Current reconstruction.** At an unjittered output center `u=(p+1/2)/O_t`, sample current color at source array coordinate

`x_current=R_t*u-J_t-1/2`.

Use A011's replicated bilinear border rule. At `J=0` and `O=sR`, this reduces exactly to `(p+1/2)/s-1/2`. Baseline motion/depth ownership is nearest current render sample `k=clamp(floor(x_current+1/2),0,R_t-1)` (ties choose the larger index); read motion, validity, current depth, predicted previous depth and surface ID together from that sample. No bilinear mixing of vectors across surfaces is permitted. This piecewise-constant ownership approximates correspondence at output centers and must be evaluated at thin edges; it is not exact analytic surface reconstruction.

**Accumulated history.** Store `H_prev` on an **unjittered output grid**. Its lookup is

`u_history=u+d_t`, then `x_history=O_prev*u_history-1/2`.

Do not add jitter again. Each output pixel stores accumulated color, validity, capped age and the current selected surface's depth/ID; depth itself is not temporally averaged. Prior predicted depth is compared in the previous camera's view space, as specified below.

**Raw previous image (diagnostic/ablation).** A current raw sample `k` maps to

`x_prev_raw=R_prev*((k+1/2+J_t)/R_t+d_t)-J_prev-1/2`.

For equal dimensions this is `k+R*d_t+J_t-J_prev`. This formula follows by equating the previous sample's physical UV with `u_t^0+d_t`. It explains why copying a raw-frame jitter correction into accumulated-history sampling causes an error. The equation also remains meaningful under resolution changes, but the initial baseline deliberately resets on such changes.

## 4. History validity and disocclusion

Use bilinear color history only if **every nonzero-weight tap** is in the old active image, has a valid history record, finite color, accepted surface correspondence and compatible depth. A coordinate exactly on the last center is valid: its out-of-range neighbor has zero weight and must not be read. A coordinate even slightly outside the center hull is invalid. In 2D test the Cartesian product of nonzero x/y taps. Never clamp or wrap history coordinates to turn an unseen region into valid evidence; never read out-of-bounds memory and mask it afterwards. This deliberate temporal rejection differs from A011's spatial replication and is not a conflict: current border extension is a reconstruction assumption, while history reuse requires evidence of visibility. Singleton dimensions accept only their one exact history center.

Require positive linear depth in **meters along the previous camera's forward axis**, not hardware depth, Euclidean range or current-camera depth. The producer supplies `z_pred_prev` for the current surface evaluated with previous camera and object/deformation state. Store `z_prev` per history tap in that same frame's positive view-depth convention. A017 must provide the hardware-depth conversion and units adapter. The original synthetic baseline accepts a tap if

`abs(z_prev-z_pred_prev) <= max(0.001 m, 0.01*z_pred_prev)`.

These tolerances are proposed fixtures, not measured optimums. All participating depths must be finite and positive. Surface IDs, when supplied, must also agree; depth alone cannot distinguish coplanar unrelated objects. On any failed tap reject the whole color history; do not blend background/foreground depths first or renormalize the remaining taps. Newly exposed background behind an old foreground therefore starts with current color. Thin geometry, slope, nearest-sample ownership and imperfect IDs can over-reject; visual acceptance must measure this separately. Missing predicted depth means spatial-only fallback for that pixel in this strict baseline. Sky/infinite depth, multilayer transparency and unreliable correspondence use invalid-history/reactive flags until a dedicated policy is reviewed.

## 5. Accumulation, exposure and reset policy

For valid history, let `n_prev` be the minimum capped age of its contributing taps, `n=min(n_prev+1,8)` and `w=(n-1)/n`. Output `H_t=(1-w)*C_t+w*H_warped`; store age `n`. At age eight the recurrence keeps history weight `7/8`; age is a weight-control state, not a claim of eight independent samples. Invalid history, reset or a boolean reactive mask gives `w=0`, `H_t=C_t`, age one. Current invalid/nonfinite color rejects the frame rather than seeding history with NaNs. Reject invalid/zero ages on claimed-valid old taps. No default neighborhood color clipping is specified; a separately named 3x3 min/max clipping ablation may be compared, since clipping can suppress valid detail as well as stale history.

The executed arithmetic fixtures use A011's linear-light SDR domain and `E=1`. For a proposed HDR adapter, explicitly define input pre-exposure as `I_t=E_t*L_t`, with `E_t>0`. Convert `C_t=I_t/E_t`, accumulate canonical scene-linear `L`, then emit `E_t*H_t` if the consumer requires current pre-exposure. A history stored in old pre-exposed units would instead require multiplication by `E_t/E_prev`; this is an alternative storage policy, not an extra step on canonical history. Tone mapping and nonlinear encoding occur after accumulation. An exposure change alone does not require reset under correct canonical normalization; missing/nonpositive/nonfinite exposure rejects the frame. A017/A019 must reconcile primaries, negative/HDR range and output semantics before enabling this extension. No HDR capability is established here.

Reset before reuse on first frame, explicit request, camera cut/teleport, sequence/batch identity change, resize of either render or output extent, active viewport change, scale or aspect change, projection mode/FOV discontinuity, frame-number discontinuity or missing previous transform, unknown history format/version, color/exposure convention change, or device/context recreation. Normal continuous camera transforms are represented by motion and are not cuts. After reset, all pixels use spatial reconstruction with age one; stale allocations must remain logically invalid until written. Jitter changes within a correctly recorded sequence do not trigger reset. A producer may mark a discontinuity explicitly even if automatic detection sees none.

Dynamic-resolution retention is **deferred**: normalized endpoint mapping avoids accidental pixel-unit scaling, but does not prove old surface coverage/precision is sufficient. The conservative first implementation resets on every size change, including returning to a previous size. Later retention experiments need previous/current active extents and jitter scaling, unchanged output support, deterministic auxiliary-buffer resampling, allocation bounds, resolution-ratio limits, and independent validity/quality tests. No hidden history resize is permitted.

## 6. Required implementation tests (specified, not executed)

| Case | Constructed input and expected behavior |
| --- | --- |
| Static | Constant RGB, zero valid vectors, identical depth/IDs; output constant through jitter sequence, age reaches eight; no color drift |
| Camera translation | Orthographic world plane shifts one output pixel right, so backward vector is `(-1/O_x,0)`; current point reads previous index one smaller |
| Camera rotation/zoom | Generate both projected endpoints analytically from frame-specific matrices; verify perspective division, y conversion and previous-view depth; no constant-flow assumption |
| Moving object | Camera fixed, foreground translates two output pixels right; foreground `d_x=-2/O_x`, background zero; motion/depth/ID ownership follows foreground |
| Disocclusion | Newly visible surface predicts previous depth 5 m, old foreground is 2 m; reject, weight zero and age one |
| Camera depth change | Same point is 4 m now, 5 m in old view, old history is 5 m; accept using predicted 5 m, not current 4 m |
| Jitter | Static raw point changes source coordinate by `J_t-J_prev`; accumulated output history remains at the same index |
| Borders and invalid data | NaN/Inf vectors, missing motion flags, invalid depth/age/ID and any positive-weight off-image tap reject; valid zero vector remains valid |
| Cuts/state | Poison old history with bright values, then cut/reset/sequence change; output equals current reconstruction exactly; separate batch members remain isolated |
| Resolution | Change `4x3 -> 8x6` render or change output/viewport; reset and age one; returning to old extent must not resurrect history |
| Exposure | Constant radiance 0.2, `E_prev=2`, `E_t=4`: inputs 0.4/0.8 normalize to 0.2; optional emitted current-preexposed output is 0.8 |
| Reactivity | Unreliable transparent/animated region explicitly reactive: current color only; opaque valid region still accumulates |

Future tests must include both 2x/4x, odd and singleton dimensions, y-only/diagonal motion, nonzero viewport origins, subpixel motion, finite extreme vectors and separate reset reasons. Compare spatial-only control, raw accumulation, validated accumulation and clipping ablation on identical original synthetic sequences. Report whole-frame and disoccluded-region error separately, static temporal variance, trailing-color error after motion, and rejection rate; reference and metric domain must be fixed. Reject wrong-sign mappings, nonfinite outputs, any stale-history reset leakage or out-of-bounds access regardless of aggregate quality. Latency, memory, ghosting and quality remain unmeasured; no performance claim follows from these equations.

## 7. Executed small arithmetic fixtures

The following original standard-library program is embedded for exact rerun. It checks mathematical fixtures, not a renderer, interpolation backend, learned model or complete temporal implementation. Rational values make the sign/jitter/border expectations exact. In floating implementations, specify a bounded coordinate tolerance separately without expanding the valid image support.

<!-- A015-VERIFIER-BEGIN -->
```python
from fractions import Fraction as F
from math import floor

half = F(1, 2)
def raw(k, rc, rp, jc, jp, d):
    return rp*((k+half+jc)/rc+d)-jp-half

def hist(p, oc, op, d):
    return op*((p+half)/oc+d)-half

def taps(x, width):
    a = floor(x)
    t = x-a
    ts = [(a, 1-t), (a+1, t)]
    return [(i, w) for i, w in ts if w != 0]

def supported(x, width):
    return all(0 <= i < width for i, w in taps(x, width))

checks = 0
def check(condition):
    global checks
    assert condition
    checks += 1

# Current point p=3 came from p=2: backward vector is negative.
check(hist(3, 8, 8, -F(1,8)) == 2)
check(hist(3, 8, 8, F(1,8)) == 4)  # wrong sign demonstrably differs
check(hist(3, 8, 8, 0) == 3)
check(hist(4, 8, 8, -F(2,8)) == 2)
# Static raw-frame correspondence includes sample-offset difference.
check(raw(1, 4, 4, F(1,4), -F(1,4), 0) == F(3,2))
check(raw(1, 4, 4, F(1,4), -F(1,4), -F(1,4)) == half)
# Differing render extents: normalized coordinates, never subtract raw pixels.
check(raw(1, 4, 8, 0, 0, 0) == F(5,2))
check(raw(1, 4, 8, F(1,4), -F(1,4), 0) == F(13,4))
# Jittered endpoints -> jitter-free displacement.
jc, jp, rc, rp = F(1,4), -F(1,4), 4, 4
dj = jc/rc-jp/rp
check(dj+jp/rp-jc/rc == 0)
# NDC (+.25,-.5) difference -> UV (+.125,+.25).
check((F(1,4)/2, -(-F(1,2))/2) == (F(1,8), F(1,4)))
for s in (2,4):
    for p in (0,1,s*3-1):
        u=(F(p)+half)/(s*3)
        check(3*u-half == (F(p)+half)/s-half)
# Exact final center: unused off-image zero-weight tap cannot invalidate it.
check(taps(F(3),4) == [(3,F(1))])
check(supported(F(0),4))
check(supported(F(3),4))
check(not supported(-F(1,8),4))
check(not supported(F(25,8),4))
check(supported(0,1))
check(not supported(F(1,8),1))
# Per-tap previous-view depth, with synthetic units in meters.
def depth_ok(old, predicted):
    return old>0 and predicted>0 and abs(old-predicted)<=max(F(1,1000),F(1,100)*predicted)
check(depth_ok(F(5),F(5)))
check(not depth_ok(F(2),F(5)))
check(depth_ok(F(505,100),F(5)))
check(not depth_ok(F(5051,1000),F(5)))
check(not depth_ok(0,F(5)))
# Exposure normalization and canonical-history blend.
check(F(2,5)/2 == F(4,5)/4 == F(1,5))
check(4*F(1,5) == F(4,5))
check((1-F(7,8))*F(1,5)+F(7,8)*F(1,5) == F(1,5))
check(F(0)*999+(1-F(0))*F(1,5) == F(1,5))
print(f'PASS: {checks} exact arithmetic assertions; no runtime or quality benchmark')
```
<!-- A015-VERIFIER-END -->

Acceptance requires independent rerun and review of these derivations, A017/A019 reconciliation, then separately authorized runtime implementation and the scenario tests above. The source claims, original proposals, executed arithmetic and future acceptance tests remain distinct.
