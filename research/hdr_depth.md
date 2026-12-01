# Depth, scene-linear color and exposure contract

A017, 2026-12-01. **Original research proposal, awaiting independent acceptance; no runtime or HDR capability is implemented.** Equations and fixtures below are independently derived. The source manifest is [hdr_depth.json](references/hdr_depth.json). A011's accepted SDR contract remains the first CPU baseline; this document specifies a separately labeled future HDR/depth adapter.

## 1. Primary evidence and rights boundary

**D1.** Khronos, [Vulkan Guide: Depth](https://docs.vulkan.org/guide/latest/depth.html), inspected 2026-12-01, explains clip depth, homogeneous division and viewport depth mapping. Vulkan's ordinary clip convention uses zero-to-one depth, while its depth-clip-control extension can select the negative-one-to-one convention. The viewport mapping is affine; its named minimum may exceed its named maximum. These distinctions require explicit metadata.

**C1.** OpenEXR, [Scene-Linear Image Representation](https://openexr.com/en/latest/SceneLinear.html), inspected 2026-12-01, distinguishes scene-referred linear quantities from display encoding and warns that the format itself does not enforce a linear interpretation. **C2.** Its [test-image descriptions](https://openexr.com/en/latest/test_images/index.html) explain examples with negative RGB coordinates and values above one. Only descriptions were read; no test images were acquired.

**E1.** AMD, [FSR2 2.3.3 manual, Exposure](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-temporal/), inspected 2026-12-01, describes division by a pre-exposure value separately from a subsequent exposure multiplier. RePixel's single `E` below specifically means the input packing multiplier, not every field named exposure in an engine API.

**L1.** [OpenEXR repository license](https://github.com/AcademySoftwareFoundation/openexr/blob/main/LICENSE.md) has BSD-3-Clause conditions for the identified software. **L2.** [FSR2 repository license](https://github.com/GPUOpen-Effects/FidelityFX-FSR2/blob/master/LICENSE.txt) contains an MIT-form grant for that software and associated documentation; its displayed header identifies FSR2 2.2, so it is not proof of an identical artifact grant for the 2.3.3 website. Both inspected 2026-12-01. No source code, figures, images, data or weights are incorporated. Web-document/figure rights are not presumed from software licenses. The attempted Vulkan Guide license URL was inaccessible; rights for copying that documentation remain unresolved. Reading, links and original paraphrase are the bounded use here. Mutable web URLs are not immutable source pins; incorporation requires exact artifact/license review.

## 2. Canonical depth and metadata

The temporal-facing quantity is **positive axial view depth `z` in meters**: the dot product of a point's displacement from the camera origin with the camera's unit forward axis. It is not Euclidean camera range. In a view convention looking along negative Z, `z=-z_view`; along positive Z, `z=z_view`. Multiply renderer world units by a declared positive finite meters-per-unit factor. Reject zero/negative forward depth and nonfinite transformed coordinates. A point `(3,0,4)` in a positive-Z view has axial depth 4 m and range 5 m; these cannot be substituted.

Record projection type, near `n`, far `f` or an explicit infinite-far flag, units, forward-axis sign, NDC interval, viewport depth endpoints `v0,v1`, projection reversal, geometry coverage/validity and frame identity. Near and far use the same positive axial units. Ordinary finite projection requires finite `0<n<f`. Infinite far is only supported for the perspective formula here. Orthographic infinite far, logarithmic depth, unknown projections and oblique near-plane variants require separately verified adapters. Do not infer a convention from observed min/max depth.

Let `h` be a stored hardware depth, `ndc_z=z_clip/w_clip`, and `q` the projection's normalized zero-to-one coordinate:

- Zero-to-one NDC: `q=ndc_z`.
- Negative-one-to-one NDC: `q=(ndc_z+1)/2`.
- Viewport mapping: `h=v0+(v1-v0)*q`, hence `q=(h-v0)/(v1-v0)`.

`v0!=v1`, both endpoints and `h` must be finite. Validate `q` in `[0,1]`; do not clamp an invalid sample into validity. Reversed viewport endpoints are undone by the affine inverse; a reversed projection is a separate flag. Reversing both cancels the hardware ordering. Do not apply an extra `1-h` merely because the renderer uses the word reversed. Decode integer UNORM storage to its declared normalized value before this mapping.

## 3. Independently derived linearization

For conventional perspective depth, homogeneous projection has `q=a+b/z`. Setting forward endpoints `q(n)=0`, `q(f)=1` gives `a=f/(f-n)`, `b=-fn/(f-n)`. Reversing the projection gives `q_r=1-q`. Solving for `z`, and then taking the infinite-far limit, yields:

| Projection | Forward mapping | Inverse to positive axial depth |
| --- | --- | --- |
| Perspective finite, near 0/far 1 | `q=f/(f-n)-fn/((f-n)*z)` | `z=n/(1-q+q*n/f)` |
| Perspective finite reversed, near 1/far 0 | `q=n*(f-z)/((f-n)*z)` | `z=n/(q+(1-q)*n/f)` |
| Perspective infinite, near 0/far 1 | `q=1-n/z` | `z=n/(1-q)` |
| Perspective infinite reversed, near 1/far 0 | `q=n/z` | `z=n/q` |
| Orthographic finite, near 0/far 1 | `q=(z-n)/(f-n)` | `z=n+(f-n)*q` |
| Orthographic finite reversed, near 1/far 0 | `q=(f-z)/(f-n)` | `z=n+(f-n)*(1-q)` |

The finite inverses avoid multiplying `n*f`; this is an algebraic choice, not a measured numerical guarantee. Infinite perspective's far endpoint has no finite surface depth: `q=1` forward or `q=0` reversed denotes an infinite limit. Classify it as sky/background with **invalid finite-surface history**, not an enormous finite distance. A finite far endpoint may be a real surface or a clear value; a separate coverage/validity mask resolves that ambiguity. Clear values alone cannot prove geometry.

For valid finite data, all denominator/results must be positive and finite. Reject unknown encodings, NaN/Inf hardware depth, invalid units, noninvertible viewport, out-of-range depth or arithmetic overflow. Missing/invalid depth rejects history for that pixel; it does not invalidate otherwise usable current spatial color. Projection metadata errors reject the adapter/frame. Do not substitute epsilon for a zero denominator. A future implementation may specify a format-dependent rounding tolerance, but must test it and never broaden image/depth validity implicitly.

For a general supported matrix adapter, reconstruct a homogeneous view point using `P_inverse*(ndc_x,ndc_y,ndc_z,1)`, divide xyz by its finite nonzero w, then apply the declared forward-axis sign and units. XY must use the same sampled point, viewport, jitter and projection used to produce the depth. Validate inverse/projection conventions using known points; a generic matrix inverse does not justify assuming the scalar formulas for oblique or logarithmic encodings.

### Original depth vectors

For `n=1 m,f=101 m`:

| `q` | Finite perspective forward | Finite perspective reversed | Orthographic forward | Orthographic reversed |
| --- | --- | --- | --- | --- |
| 0 | 1 | 101 | 1 | 101 |
| 1/2 | 101/51 | 101/51 | 51 | 51 |
| 1 | 101 | 1 | 101 | 1 |

At surface `z=2 m`, forward `q=101/200`, reversed `q=99/200`; both invert to 2 m. Infinite perspective with `n=1 m` maps `z=4 m` to forward `3/4`, reversed `1/4`; far endpoints are infinite. With viewport `(v0,v1)=(1/5,4/5)`, stored `h=1/2` yields `q=1/2`; swapped endpoints also yield `1/2`, while stored `h=4/5` then yields `q=0`. Negative-one-to-one `ndc_z=0` yields `q=1/2`.

## 4. Reconciliation with temporal reconstruction

A015's [temporal specification](temporal_reconstruction.md) requires the **same current surface evaluated in the previous camera and previous object/deformation state**. Supply `z_pred_prev` from that transform and compare against `z_prev` decoded from previous history under its own frame metadata. Current depth `z_t` cannot replace predicted previous depth. A surface at current 4 m, previous 5 m must compare against 5 m. Geometry cannot generally recover this previous depth from a two-component motion vector alone.

Retain A015's proposed test `abs(z_prev-z_pred_prev)<=max(0.001 m,0.01*z_pred_prev)` per nonzero history tap, requiring finite positive depths and the prescribed surface/validity checks. Units normalization precedes tolerance evaluation: 500 cm is 5 m, not 500 m. Keep depth associated with the selected surface; never average foreground/background hardware depth before linearization or average previous depths to hide a failed tap. Infinite sky remains invalid history pending a separate policy.

A015 backward motion remains jitter-free normalized UV `d=u_prev^0-u_t^0`, with upper-left origin and right/down axes. Its accumulated history lookup has no additional jitter; its raw previous-image lookup includes the previous/current sampling offsets. This depth adapter changes neither lookup nor the ownership rule. A011 spatial border replication still applies only to current reconstruction, while A015 requires actual valid temporal support.

## 5. Color profiles, highlights and exposure

**SDR baseline:** retain A011 linear-light RGB with sRGB primaries/D65, input `[0,1]`, no hidden clamp, and `E=1`. Decoding display sRGB does not recover scene radiance or undo tone mapping. HDR input remains unsupported by that baseline until a separate adapter/experiment is implemented and accepted.

**Proposed HDR profile:** three-channel, straight RGB, linear transfer, sRGB primaries/D65, signed finite float32 values, and a declared relative scene-reference normalization. No alpha/premultiplication, implicit chromatic adaptation, unknown gamut or encoded PQ/HLG/sRGB input is accepted. Convert other primaries with a separately reviewed color transform before this boundary. The profile's reference scale must remain stable within history; its values are relative quantities, not automatically physical radiance units or display nits. A change of scale/primaries/profile requires reset or an explicitly verified conversion.

Preserve finite values greater than one: `1` is not an HDR maximum. Preserve finite negative RGB channels in the signed profile; they may encode coordinates outside the chosen primary triangle or arise from reconstruction. Their presence does not mean negative physical emitted light. Record negative and above-one excursion counts; never silently clip them in normalization, accumulation or a declared linear loss. The SDR profile continues to reject out-of-range inputs. Display gamut mapping/clipping and quantization are separate named terminal conversions. Nonfinite current RGB rejects the frame, matching A015; never seed NaNs into history.

Define the positive finite input packing multiplier exactly:

`I_t = E_t * L_t`, so `C_t = I_t/E_t = L_t`.

Store canonical history `H` in the `L` domain; blend `H_t=(1-w)*C_t+w*H_warped`. If the consumer explicitly requests current pre-exposed output, emit `O_t=E_t*H_t`. Canonical output is simply `H_t`; the output-domain tag is mandatory. **Never multiply canonical history by `E_t/E_prev`.** That ratio is correct only for an alternative history stored as `E_prev*L`; it must not be added to the selected canonical policy. An exposure change alone does not require reset. Metadata absence, zero/negative/nonfinite exposure, or overflow during division/blend/output rejects the frame. Positive finite exposure alone is insufficient to guarantee representable results. Do calculations with an explicitly chosen precision and validate before narrowing to float32; FP16 limits are not covered by these arithmetic checks.

A stop increment `s` means multiplying this packing exposure by `2^s`; this is a local definition and does not assume the sign of a renderer's photographic EV control. Tone mapping, output transfer functions, and display clipping follow reconstruction. Exposure-dependent perceptual/log losses need a separate declared metric domain and negative-value rule; ordinary `log(L)` is undefined for zero/negative channels. Use original signed linear vectors for initial adapter tests.

### Original HDR vectors

| Case | Inputs | Expected canonical behavior |
| --- | --- | --- |
| Highlight | `L=(0.18,4,1000),E=2,I=(0.36,8,2000)` | Recover `(0.18,4,1000)` without clipping |
| Exposure drop | Same `L,E=0.25,I=(0.045,1,250)` | Same canonical history; optional current-preexposed output `(0.045,1,250)` |
| Signed input | `I=(-0.5,0,8),E=2` | Signed HDR yields `(-0.25,0,4)`; SDR rejects |
| Stable radiance | `I_prev=0.4,E_prev=2;I_t=0.8,E_t=4` | Both normalize to 0.2; age-eight blend stays 0.2; emitted value 0.8 |
| Wrong extra scaling | Multiply canonical history 0.2 by `4/2` | Produces 0.4 and fails expected canonical value |
| Real lighting change | `I_prev=0.4,E_prev=2;I_t=1.6,E_t=4` | Canonical values 0.2 and 0.4 differ; exposure normalization cannot make changed lighting identical |
| Invalid exposure/color | `E=0,-1,NaN,Inf` or RGB NaN/Inf | Reject frame; no silent fallback exposure |
| Overflow | Finite `I=1e308,E=1e-308` in float64 verifier | Division is nonfinite and rejected; this is a stress fixture, not valid float32 input |

## 6. Executed original arithmetic verifier

Extract this fenced program between the markers and execute with Python 3.12 standard library. It checks mathematical fixtures and failure decisions; it is not reusable runtime implementation, a renderer, a neural model, float32 precision certification or a quality/performance benchmark. All data are original scalars.

<!-- A017-VERIFIER-BEGIN -->
```python
from fractions import Fraction as F
from math import inf, isfinite, isclose, sqrt

checks = 0
def check(ok):
    global checks
    assert ok
    checks += 1

def inv(q, n, f, reverse=False, ortho=False):
    if not isfinite(q) or not 0 <= q <= 1 or not isfinite(n) or n <= 0:
        raise ValueError('invalid depth/near')
    if f != inf and (not isfinite(f) or f <= n):
        raise ValueError('invalid far')
    if ortho:
        if f == inf:
            raise ValueError('infinite orthographic unsupported')
        return n+(f-n)*(1-q if reverse else q)
    if f == inf:
        den=q if reverse else 1-q
        return n/den if den else inf
    den=q+(1-q)*n/f if reverse else 1-q+q*n/f
    z=n/den
    if not isfinite(z) or z <= 0:
        raise ValueError('invalid result')
    return z

def fails(fn):
    try:
        fn()
    except (ValueError, OverflowError, ZeroDivisionError):
        return True
    return False

n, f = F(1), F(101)
for q, forward, reverse in [(F(0),n,f),(F(1,2),F(101,51),F(101,51)),(F(1),f,n)]:
    check(inv(q,n,f)==forward)
    check(inv(q,n,f,True)==reverse)
check(inv(F(101,200),n,f)==2)
check(inv(F(99,200),n,f,True)==2)
for q in (F(0),F(1,2),F(1)):
    check(inv(q,n,f,ortho=True)==1+100*q)
    check(inv(q,n,f,True,True)==101-100*q)
check(inv(F(3,4),n,inf)==4)
check(inv(F(1,4),n,inf,True)==4)
check(inv(1,n,inf)==inf)
check(inv(0,n,inf,True)==inf)
check(not isfinite(inv(0,n,inf,True)))
for q in (-0.1,1.1,float('nan'),inf,-inf):
    check(fails(lambda q=q: inv(q,n,f)))
for near in (0,-1,float('nan'),inf):
    check(fails(lambda near=near: inv(0.5,near,101)))
for far in (0,1,-1,float('nan'),-inf):
    check(fails(lambda far=far: inv(0.5,1,far)))
check(fails(lambda:inv(0.5,1,inf,ortho=True)))

def viewport(h,v0,v1):
    if not all(isfinite(v) for v in (h,v0,v1)) or v0==v1:
        raise ValueError('invalid viewport')
    q=(h-v0)/(v1-v0)
    if not 0 <= q <= 1:
        raise ValueError('outside viewport')
    return q
check(viewport(F(1,2),F(1,5),F(4,5))==F(1,2))
check(viewport(F(1,2),F(4,5),F(1,5))==F(1,2))
check(viewport(F(4,5),F(4,5),F(1,5))==0)
check(fails(lambda:viewport(0.5,1,1)))
check(fails(lambda:viewport(2,0,1)))
check((F(0)+1)/2==F(1,2))
check(sqrt(3*3+4*4)==5 and 4 != 5)
check(500*F(1,100)==5)
check(abs(F(5)-F(5))<=max(F(1,1000),F(1,100)*5))
check(abs(F(5)-F(4))>max(F(1,1000),F(1,100)*4))

def canonical(rgb,e):
    if not isfinite(e) or e<=0 or not all(isfinite(x) for x in rgb):
        raise ValueError('invalid color/exposure')
    out=tuple(x/e for x in rgb)
    if not all(isfinite(x) for x in out):
        raise ValueError('normalization overflow')
    return out
L=(F(18,100),F(4),F(1000))
for e in (F(2),F(1,4)):
    check(canonical(tuple(e*x for x in L),e)==L)
check(canonical((F(-1,2),F(0),F(8)),F(2))==(F(-1,4),0,4))
check(canonical((F(2,5),),2)==canonical((F(4,5),),4)==(F(1,5),))
check((1-F(7,8))*F(1,5)+F(7,8)*F(1,5)==F(1,5))
check(F(4)*F(1,5)==F(4,5))
check(F(1,5)*4/2!=F(1,5))
check(canonical((F(8,5),),4)==(F(2,5),))
for e in (0,-1,float('nan'),inf):
    check(fails(lambda e=e:canonical((1,),e)))
for c in (float('nan'),inf,-inf):
    check(fails(lambda c=c:canonical((c,),1)))
check(fails(lambda:canonical((1e308,),1e-308)))
check(isclose(inv(0.5,0.1,1000),0.1999800019998,rel_tol=1e-12))
print(f'PASS: {checks} original arithmetic assertions; research only')
```
<!-- A017-VERIFIER-END -->

## 7. Next acceptance and measured limits

A019 must retain the SDR baseline and label HDR/depth as separate prerequisite-gated experiments. Future adapter acceptance must exercise every table and rejection case, current/previous camera motion, finite far clear-versus-surface masks, changed units, projection reversal versus viewport reversal, scene-reference changes, highlights and signed values, float32 extremes, and output-domain tags. Independently rerun these equations before implementing them. Then test actual buffer formats and quantization with independent reference values. No dataset, pretrained weight, OpenEXR image, package installation, paid API, GPU execution, reconstruction quality or timing measurement is part of this assignment. Infinity/sky, alpha, wide-gamut transforms, logarithmic/oblique depth, FP16 range and HDR perceptual evaluation remain deferred.
