# Spatial sampling contract for 2x and 4x reconstruction

Assignment A011; researched 2026-12-01. **Proposed research contract, awaiting independent acceptance.** No image-processing implementation, trained model, dataset, weights, performance measurement or quality result is established here. The equations and fixtures below are original derivations; temporary CPU arithmetic checks are described separately from proposed implementation tests.

## 1. Evidence and assumptions

Three inspected primary sources support a small number of external facts:

- **[S1]** Michael Unser, *Sampling—50 Years After Shannon*, Proceedings of the IEEE 88(4), 569–587, April 2000: [author-hosted paper](https://bigwww.epfl.ch/publications/unser0001.pdf), [bibliographic record](https://bigwww.epfl.ch/publications/unser0001.html). Section I explains the bandlimited sampling model, sinc reconstruction, and why ideal filters are approximations in practical imaging. Retrieved 2026-12-01. This is a theoretical reference, not a RePixel quality result.
- **[S2]** ONNX contributors, [Resize operator documentation](https://onnx.ai/onnx/operators/onnx__Resize.html), documentation header 1.24.0; inspected `half_pixel`, `align_corners` and integer `sizes` definitions, including Resize-13. Retrieved 2026-12-01. Its half-pixel transform is `(j + 0.5)/scale - 0.5`; corner alignment instead uses `j*(W-1)/(W_out-1)`. No backend conformance has been measured here.
- **[S3]** W3C CSS Working Group, [CSS Color 4](https://www.w3.org/TR/2026/CRD-css-color-4-20261201/), Candidate Recommendation Draft dated 2026-12-01, sections 10.2–10.3 and sample conversion equations. Retrieved 2026-12-01. It distinguishes encoded sRGB from linear-light sRGB and specifies the transfer breakpoints used below. Draft status is retained; CSS rendering choices are not imposed on RePixel.

Reference metadata and incorporation restrictions are in [spatial_sampling.json](references/spatial_sampling.json). Every choice marked **contract** is proposed by this assignment. Every fixture is constructed here, not taken from an external image.

## 2. Signal and pixel meaning

**Mathematical model.** Let `L(x,y)` be a continuous scalar radiance channel and `h_L` a normalized low-resolution measurement kernel. With lengths measured in LR pixel widths, define

\[
I_L[i,k]=(L*h_L)(k+\tfrac12,i+\tfrac12),\qquad \int h_L=1.
\]

Row index `i` increases down, column index `k` increases right, and the image's upper-left outer edge is `(0,0)`. The finite LR extent is `[0,W] × [0,H]`. RGB repeats the scalar construction per channel. A stored pixel is a measurement associated with a center; the center alone does not establish whether the measurement was a point sample, a pixel-area average, or a renderer's filtered/jittered sample.

For integer scale `s ∈ {2,4}`, HR index `(v,u)` has the same spatial support and center `((u+1/2)/s,(v+1/2)/s)` in LR units. Its measurement kernel `h_H` can differ from `h_L`. Upscaling interpolates the observed signal; recovering a finer measurement of `L` additionally needs assumptions about both kernels and lost detail. A data manifest must identify that degradation rather than calling every resize a physical camera model.

**Bandlimited idealization.** If the measured infinite signal has support strictly inside `|f_x|,|f_y| < 1/2` cycles/LR pixel, its ideal point samples permit separable sinc reconstruction [S1]. The strict inequality excludes an ambiguous Nyquist-boundary phase. In cycles/HR pixel this bound is `1/(2s)`: 1/4 at 2x and 1/8 at 4x. Frequencies above that limit do not become observed information merely because more output pixels are requested.

**Original ambiguity example.** Let `f(x)=cos(2π·0.25·(x−0.5))` and `g(x)=cos(2π·1.25·(x−0.5))`. At every LR center `x=k+0.5`, their values agree because their phase difference is `2πk`. At the first 2x center `x=0.25`, values are approximately `0.92387953` and `−0.38268343`. Thus these point samples cannot select a unique HR signal. Filtering or a learned prior changes the assumptions, not the identity of those observed samples. Finite image boundaries add a separate uncertainty; infinite sinc reconstruction is not proposed as the finite implementation.

## 3. Dimensions and center alignment

**Contract.** Input is a finite, contiguous conceptual NCHW tensor `[N,3,H,W]`, float32 RGB, `N,H,W >= 1`. Output is `[N,3,sH,sW]`; actual strides/storage ownership are implementation concerns to reconcile with the SDK. Reject unsupported scales, empty dimensions, nonfinite samples, or impossible allocation sizes. No implicit resizing, integer overflow, channel conversion, or spatial transpose is allowed. Arithmetic reference calculations may use float64/rational values.

Matching physical centers gives the source array coordinates

\[
x(u)=\frac{u+1/2}{s}-\frac12,\quad y(v)=\frac{v+1/2}{s}-\frac12.
\]

In edge coordinates the center is `x+1/2`, so its normalized location is `(u+1/2)/(sW)`. These are different coordinates with different origins: do not subtract another half pixel after converting to normalized edge coordinates. This contract agrees with the half-pixel equation in [S2]. Specify exact output sizes, not floating scale-derived rounding, at an export boundary.

| LR width W | Scale | HR width | First source coordinate | Last source coordinate |
| --- | --- | --- | --- | --- |
| 1 | 2 | 2 | −1/4 | 1/4 |
| 1 | 4 | 4 | −3/8 | 3/8 |
| 2 (even) | 2 | 4 | −1/4 | 5/4 |
| 2 (even) | 4 | 8 | −3/8 | 11/8 |
| 3 (odd) | 2 | 6 | −1/4 | 9/4 |
| 3 (odd) | 4 | 12 | −3/8 | 19/8 |

For `W=3,s=2`, all coordinates are `[-1/4,1/4,3/4,5/4,7/4,9/4]`. For `W=2,s=4`, they are `[-3/8,−1/8,1/8,3/8,5/8,7/8,9/8,11/8]`. Height follows exactly the same rule: LR `H=3,W=2` becomes `6×4` at 2x or `12×8` at 4x. Odd LR sizes need no padding.

The inverse center map is `u=s*(k+1/2)−1/2`; an LR center maps between two HR centers for these even scales. It is therefore incorrect to require an LR impulse to peak at a single coincident HR center. Corners-aligned interpolation is an alternate geometry [S2]; for `W=3,s=2` its step is `2/5` rather than `1/2`, so mixing the modes introduces a size-dependent warp. It is excluded from this proposed baseline.

## 4. Finite boundaries and reconstruction baseline

**Contract.** Extend each source index by replication:

\[
C_W(k)=\min(W-1,\max(0,k)),\quad
\widetilde I[i,k]=I[C_H(i),C_W(k)].
\]

For source `x`, let `a=floor(x)` and `t=x−a`. Linear reconstruction is `(1−t)*I[C_W(a)] + t*I[C_W(a+1)]`. Bilinear reconstruction is its separable 2D product: sum the four taps with weights `(1−t_x or t_x)*(1−t_y or t_y)`. Weights sum to one, hence all constant fields are exactly preserved in real arithmetic. A `1×1` input is constant under this extension at either scale; there is no reflect-padding size restriction. Reflection, periodic wrap, zero padding, and outside-tap exclusion/renormalization are different operators and must not be substituted silently.

The extension is a reproducible edge assumption, not evidence about unobserved scene content. For a unit constant image, zero extension would incorrectly lower the first 2x corner to `(3/4)^2=9/16`, while replication gives one. A future convolutional model must state its own padding and receptive field; this interpolation rule does not automatically determine convolution padding.

| 1D input | Scale | Expected replicated linear result |
| --- | --- | --- |
| `[0,1,0]` | 2 | `[0,1/4,3/4,3/4,1/4,0]` |
| `[0,1,0]` | 4 | `[0,0,1/8,3/8,5/8,7/8,7/8,5/8,3/8,1/8,0,0]` |
| `[1,0]` | 2 | `[1,3/4,1/4,0]` |
| `[1,0]` | 4 | `[1,1,7/8,5/8,3/8,1/8,0,0]` |
| `[1/3]` | 2 or 4 | 2 or 4 copies of 1/3 |

For a 2D impulse at the center of a `3×3` image, the HR response is the outer product of the applicable `[0,1,0]` row above. At 2x its four central values are `9/16`; at 4x they are `49/64`. A corner impulse uses the boundary response independently on both axes. These are shape/alignment fixtures, not claims that bilinear is the best reconstruction filter.

## 5. Original paired-data degradation and crop rule

**Contract for the first synthetic CPU comparison only.** Start from a declared linear-light HR array `T` of dimensions `H0×W0`. Keep the top-left rectangle with `Hc=s*floor(H0/s)` and `Wc=s*floor(W0/s)`. Reject if either is zero. Discard only bottom/right remainders and record them. Never change scale to fit an odd target, silently center-crop, or pad a training pair. A source `5×7` becomes `4×6` at 2x, LR `2×3`; at 4x it becomes `4×4`, LR `1×1`. These are separate datasets with different retained support unless the experiment selects a common divisible crop first.

Define the LR input by an exact block average:

\[
I_L[i,k]=\frac1{s^2}\sum_{a=0}^{s-1}\sum_{b=0}^{s-1}T[si+a,sk+b].
\]

The block's HR edge-coordinate center is `(s*(k+1/2),s*(i+1/2))`, giving the same half-pixel geometry. For paired LR patches starting at `(i0,k0)`, HR crops start at `(s*i0,s*k0)` and have exactly scaled dimensions. If cropping in HR first, the offset must be divisible by `s`; otherwise document a changed sampling phase.

A box average is an explicit simple degradation, not an ideal low-pass. Its 1D magnitude response is `|sin(πsf)/(s sin(πf))|` for HR frequency `f`, with the removable value one at zero. At the LR Nyquist frequency `f=1/(2s)`, it remains about `0.707107` for s=2 and `0.653281` for s=4; stopband content can alias. An aligned alternating 0/1 checkerboard averages to 1/2 for either even scale. One unit HR impulse produces amplitude `1/s²` in its containing LR block, zero elsewhere; this is a different fixture from interpolating an LR impulse. Bilinear enlargement of those block means is not an inverse of averaging. A higher-quality degradation requires its own kernel, phase, support and boundary specification before comparison.

## 6. Color domain and numeric range

**Contract.** Perform synthetic averaging, interpolation, and the initial reconstruction loss in linear-light RGB using sRGB primaries/D65. The SDR fixture range is `[0,1]`. Reject nonfinite values; reject out-of-range SDR inputs rather than silently clipping them. Float32 model predictions may exceed this range; report excursion counts and compute the declared linear loss without hidden clamping. Quantization/display clipping belongs to a named output conversion.

For an encoded sRGB channel `e ∈ [0,1]`, use the standard decoding relationship [S3]:

\[
D(e)=\begin{cases}e/12.92&e\le0.04045\\((e+0.055)/1.055)^{2.4}&e>0.04045.\end{cases}
\]

For linear `l ∈ [0,1]`, the inverse is `E(l)=12.92*l` for `l<=0.0031308`, otherwise `1.055*l^(1/2.4)−0.055` [S3]. Original checks: `D(0.5)=0.2140411405`; an equal linear mixture of black/white re-encodes to `E(0.5)=0.7353569831`. Averaging their encoded values instead gives 0.5, a different target. The published rounded breakpoints produce tiny round-trip error near the join; tests allow absolute `3e-8` in float64 and `2e-6` for float32.

Linear-light sRGB does not imply scene-referred radiance: decoding a display-referred image does not undo tone mapping. Renderer scene-linear HDR/exposure, negatives from wide-gamut transforms, alpha/premultiplication, YCbCr, color management and tone mapping require the explicit A017/A019 contract. They are unsupported inputs to this bounded SDR proposal. A linear-radiance synthetic fixture has no camera/exposure semantics until defined. Record transfer, primaries, exposure convention and metric domain separately.

## 7. Verification performed and next acceptance

Temporary standard-library rational/float checks, extracted from the original verifier below, were run on 2026-12-01; the assignment report records the exact command and outcome. They check independent hand-calculated expected arrays, dimensions, constant preservation, center inversion, even/odd/singleton sizes, impulse products, crop/block means, alias equality and color values. These small arithmetic checks are not backend integration tests, benchmark results or image-quality validation.

<!-- A011-VERIFIER-BEGIN -->
```python
from fractions import Fraction as F
from math import cos, pi, sin

def coordinates(w, s):
    return [(F(j) + F(1, 2)) / s - F(1, 2) for j in range(s*w)]

def linear(a, s):
    out = []
    for x in coordinates(len(a), s):
        k = x.numerator // x.denominator
        t = x-k
        out.append((1-t)*a[max(0,min(len(a)-1,k))] + t*a[max(0,min(len(a)-1,k+1))])
    return out

for s in (2,4):
    for w in (1,2,3,7):
        q=coordinates(w,s)
        assert len(q)==s*w and q[0]==F(1,2*s)-F(1,2)
        assert q[-1]==w-F(1,2*s)-F(1,2)
        assert all(s*(x+F(1,2))-F(1,2)==j for j,x in enumerate(q))
        assert linear([F(1,3)]*w,s)==[F(1,3)]*(s*w)
assert linear([0,1,0],2)==[0,F(1,4),F(3,4),F(3,4),F(1,4),0]
assert linear([0,1,0],4)==[0,0,F(1,8),F(3,8),F(5,8),F(7,8),F(7,8),F(5,8),F(3,8),F(1,8),0,0]
assert linear([1,0],2)==[1,F(3,4),F(1,4),0]
assert linear([1,0],4)==[1,1,F(7,8),F(5,8),F(3,8),F(1,8),0,0]
assert max(linear([0,1,0],2))**2==F(9,16)
assert max(linear([0,1,0],4))**2==F(49,64)
for s in (2,4):
    hc,wc=(5//s)*s,(7//s)*s
    assert (hc,wc)==((4,6) if s==2 else (4,4))
    checker=[[F((i+j)%2) for j in range(wc)] for i in range(hc)]
    means=[sum(checker[i+a][j+b] for a in range(s) for b in range(s))/(s*s)
           for i in range(0,hc,s) for j in range(0,wc,s)]
    assert all(v==F(1,2) for v in means)
    impulse=[[F(int(i==1 and j==1)) for j in range(wc)] for i in range(hc)]
    means=[sum(impulse[i+a][j+b] for a in range(s) for b in range(s))/(s*s)
           for i in range(0,hc,s) for j in range(0,wc,s)]
    assert means[0]==F(1,s*s) and sum(means)==F(1,s*s)
for k in range(-3,4):
    assert abs(cos(2*pi*.25*k)-cos(2*pi*1.25*k))<1e-14
assert abs(cos(2*pi*.25*(-.25))-.9238795325112867)<1e-14
assert abs(cos(2*pi*1.25*(-.25))+.3826834323650897)<1e-14
D=lambda e:e/12.92 if e<=.04045 else ((e+.055)/1.055)**2.4
E=lambda l:12.92*l if l<=.0031308 else 1.055*l**(1/2.4)-.055
assert abs(D(.5)-.21404114048223255)<1e-14
assert abs(E(.5)-.7353569830524495)<1e-14
for e in (0,.04045,.5,1):
    assert abs(E(D(e))-e)<3e-8
print('PASS: rational center/size/constant/impulse/crop/checkerboard checks and float alias/color checks')
print('Box Nyquist magnitudes:',*[1/(s*sin(pi/(2*s))) for s in (2,4)])
```
<!-- A011-VERIFIER-END -->

Before implementation promotion, A019 must reconcile this proposal with A013's upsampling operator and A017's color/exposure contract, and A020 must review the derivations independently. Next-wave implementation acceptance requires exact NCHW `2x/4x` sizes; independent execution of every numeric fixture above; `1×1`, `1×7`, `3×2` and `7×5` images; RGB channel isolation; finite/range rejection; recorded crop origin; full-image metrics plus separately labeled boundary-region errors; and a measured CPU/backend comparison with the declared rounding tolerance. Export/backend equivalence, richer anti-alias kernels, HDR, alpha and tiled inference remain unverified. No PSNR, SSIM, speed or learned-detail claim follows from the arithmetic results.
