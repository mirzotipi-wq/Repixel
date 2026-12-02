# Spatial metric protocol (A035)

This module measures one reference/prediction pair using NumPy. It implements
the selected full-frame PSNR definition and a separately named SSIM diagnostic.
Its tests establish numerical and validation behavior on original fixtures.
They establish no trained-model quality, perceptual validity, useful image
quality, speed claim, or S1 promotion result.

The governing source is [ReplicateResidual-SDR-v1](../research/implementation_spec.md)
and the [frozen experiment matrix](../configs/research/experiment_matrix.json).
S1 remains deferred. The accepted training engine supports MSE; the deferred S1
experiment specifies L1. This metrics implementation neither executes nor
changes that experiment.

## Public API and input meaning

Import from `repixel.evaluation.spatial_metrics`:

```python
ImageContract(
    protocol_id="ReplicateResidual-SDR-v1",
    color_profile="linear_srgb_d65_sdr_v1",
    layout="CHW",
    channel_order="RGB",
    data_range=(0.0, 1.0),
    exposure=1.0,
)

measure_psnr(reference, prediction, *, reference_contract,
             prediction_contract, crop_border=0)
measure_ssim(reference, prediction, *, reference_contract,
             prediction_contract, crop_border=0)
evaluate_spatial(reference, prediction, *, reference_contract,
                 prediction_contract, crop_border=0, include_ssim=True)
```

`SDR_CONTRACT` is an immutable `ImageContract` with the values above. Both
declarations must be passed explicitly. Only these contract values are
supported; incompatible declared domains, ranges, layouts, channel orders,
exposures, and protocol identifiers reject the measurement. A range declaration
means the nominal reference interval, which determines the metric peak. It is
not an instruction to constrain reconstructed values.

| Property | Required behavior |
| --- | --- |
| Storage | Ordinary NumPy ndarray, little-endian float32; no implicit cast of caller input |
| Shape | Exactly matching `[3,H,W]`, with positive H and W; no broadcasting, batches, alpha, HWC, or grayscale |
| Color | Caller-declared linear-light RGB, sRGB primaries/D65, exposure 1, opaque |
| Reference | Every value finite and in `[0,1]` |
| Prediction | Every value finite; negative and above-one values retained |
| Input views | Strided and read-only arrays supported; neither input is modified |
| Validation | Entire input, including any border subsequently cropped |
| Conversion | No transfer-function conversion, grayscale/luma conversion, normalization, clipping, resizing, tone mapping, or quantization |

An array cannot prove its own color encoding or truthful layout declaration.
Callers must bind the declarations to validated source/checkpoint provenance;
the metric module does not authenticate an image, manifest, source ID or model.
Encoded sRGB, Y/YCbCr, signed HDR, integer images and float64 source arrays are
unsupported contracts, rather than implicitly converted alternatives.

## Crop and precision

`crop_border` is a nonnegative integer number of pixels removed from **each**
spatial side of both arrays. Boolean, fractional and tuple crops reject. A crop
must leave at least one row and column. This optional symmetric crop is a
separate measurement setting: only `crop_border=0` matches the S1 PSNR spatial
extent. Never compare a cropped score to a full-frame score without identifying
the different regions. SSIM's valid-window border rule below is separate from
this explicit crop.

The retained float32 values are converted exactly to float64 before any
subtraction, squaring, weighting or reduction. Returned numerical results are
Python float/int values with no display rounding. Float32's smallest nonzero
value squared is representable in float64, so zero MSE distinguishes exact
equality of retained samples from a small nonzero error. Finite float32
overshoot is also squared in float64 without float32 overflow. NumPy and
implementation versions are recorded; last-bit equality across all platforms
and versions is not promised.

## PSNR-PooledRGB-LinearSDR-v1

For retained height H and width W, use all `N=3*H*W` channel samples:

\[
\mathrm{SSE}=\sum_{c,y,x}(P_{c,y,x}-R_{c,y,x})^2,\qquad
\mathrm{MSE}=\mathrm{SSE}/N,\qquad
\mathrm{PSNR}=-10\log_{10}(\mathrm{MSE}).
\]

The peak is fixed at 1 from the nominal reference range, regardless of observed
minimum/maximum or reconstruction overshoot. Pool RGB squared errors **before**
taking the logarithm. There is no mean of channel PSNRs. Values below 0 dB are
valid when MSE exceeds 1. Exact zero MSE follows the frozen matrix's distinct
JSON representation:

```json
{"value": "infinity", "status": "infinite", "reason": "zero_mse"}
```

Finite results use `status="ok"`, a numeric `value`, and `reason=null`. No
nonfinite JSON number is emitted. Each PSNR metric also records peak, MSE, SSE,
element count, unit `dB`, protocol, and the pooling order.

This API has **no implicit dataset aggregation**. It measures a single image.
For an explicitly selected pooled dataset MSE, a downstream evaluator can sum
compatible records' SSE and element counts before dividing and logging. Equal
image means of PSNR, pixel-weighted pooled MSE, and seed/family medians are
different statistics. The caller must preserve its selected experiment's
aggregation and must not treat this module as a promotion decision. Reject
mixed color/range/crop/metric settings before composing results.

## SSIM-Gaussian11-LinearSDR-RGB-v1

The mathematical local statistics follow Wang, Bovik, Sheikh and Simoncelli's
2004 paper, equations 13–17: normalized 11×11 Gaussian weights with sigma 1.5,
weighted population means/variances/covariance, `K1=0.01`, `K2=0.03`, and the
arithmetic mean over local scores. There is no Bessel or other sample-covariance
correction. For peak L=1, `C1=0.0001` and `C2=0.0009`.
See [the authors' paper](https://ece.uwaterloo.ca/~z70wang/publications/ssim.pdf).

\[
w_{i,j}=\frac{\exp(-(i^2+j^2)/(2\cdot1.5^2))}
 {\sum_{a,b=-5}^{5}\exp(-(a^2+b^2)/(2\cdot1.5^2))},
\quad -5\le i,j\le5,
\]

\[
\mu_X=\sum wX,\quad v_X=\sum w(X-\mu_X)^2,\quad
c_{XY}=\sum w(X-\mu_X)(Y-\mu_Y),
\]

\[
\mathrm{SSIM}(X,Y)=
\frac{2\mu_X\mu_Y+C_1}{\mu_X^2+\mu_Y^2+C_1}
\frac{2c_{XY}+C_2}{v_X+v_Y+C_2}.
\]

| Setting | Fixed choice in this named RePixel diagnostic |
| --- | --- |
| Sample domain | Original-resolution linear RGB; no extra downsampling |
| Window | All 121 Gaussian taps, normalized in float64; no shrinking or adaptation |
| Window positions | Every pixel-centered window fully contained in the retained image |
| Border handling | Valid centers only; no reflect, replicate, wrap or zero padding |
| Map extent | `(H-10)*(W-10)` centers per channel when H and W are at least 11 |
| Channel aggregation | Mean of valid local scores per channel, followed by equal arithmetic RGB mean |
| Tiny images | If either retained extent is below 11: null value, `status="unavailable"`, reason `retained_image_smaller_than_11x11`, zero windows |
| Score policy | Raw score, including negative values; no score or prediction clamping |

The valid-center convention agrees with the authors' single-scale
`ssim_index.m` reference, whose map is smaller than the input by ten pixels in
each spatial dimension. The [authors' LIVE reference source](https://github.com/utlive/ssim/blob/main/ssim_index.m)
was inspected for this convention; no external source code is incorporated or
executed here. The implementation is independently written from the published
equations and uses direct centered statistics rather than filtered
second-moment subtraction.

The [authors' project page](https://www.ece.uwaterloo.ca/~z70wang/research/ssim/)
separately recommends viewing-scale downsampling, and describes grayscale
conversion for its database evaluations. This named diagnostic explicitly
chooses full-resolution linear RGB channel averaging. Its scores must therefore
not be presented as equivalent to those grayscale/database evaluations or to
MS-SSIM. SSIM was not a selected S1 promotion criterion. Numerical agreement
with these equations does not establish perceptual validity for game images,
overshooting predictions, or any display/viewing condition.

### Numerical implementation and memory

For each window, subtract its central pixel before calculating the weighted
mean offset, then accumulate centered squared deviations and covariance in
float64. This translation preserves the mathematical population statistics,
keeps exactly constant extreme float32 predictions at zero variance, and avoids
the cancellation in `E[X*X]-E[X]*E[X]`. No artificial epsilon, variance clamp,
or sample correction is added. Compute the luminance and contrast/structure
ratios separately. Returned index values can differ from ideal bounds at the
last bits of floating-point arithmetic; identity evaluates to exactly one.

Window arrays are stride-only views. Only one row of centers is materialized
at a time. Memory is `O(CHW)` for float64 inputs plus `O(CW*121)` scratch and
`O(CH)` row sums, rather than an allocated `C*H*W*121` window tensor. Arithmetic
work remains `O(CHW*121)`. This is a CPU reference with no real-time performance
claim or benchmark. Callers remain responsible for bounding their invocation
and data dimensions within the campaign's resource allowance.

## Records and failures

Every function returns a fresh dictionary with these top-level fields:

| Field | Contents |
| --- | --- |
| `schema_version`, `implementation`, `numpy_version` | Record and runtime identifiers |
| `contracts` | Separate validated reference and prediction declarations |
| `preprocessing` | Original/retained CHW shapes; dtype and byte order; float64 accumulation; crop amount and four edges; validation extent; explicit conversion/clipping policies |
| `observed_values` | Full-reference, full-prediction and retained-prediction min/max; below/above-range channel-sample counts and denominators |
| `metrics` | `psnr` and/or `ssim` with protocol, value, status and reason plus numerical settings and counts |

`measure_psnr` returns only the PSNR metric and `measure_ssim` only SSIM.
`evaluate_spatial` computes both after one validation/preprocessing pass.
With `include_ssim=False`, the SSIM entry has null value,
`status="not_requested"`, and `reason="include_ssim_false"`. This differs
from the tiny-image unavailable status and exact-PSNR infinity. All result
variants support `json.dumps(record, allow_nan=False)`.

Type errors reject malformed input kinds, dtypes, contract types/range tuple,
boolean numbers, crop types and a non-boolean `include_ssim`. Value errors
reject incompatible metadata, nonfinite data, reference range violations,
shape mismatch, and crops with no retained area. An unexpected nonfinite
float64 result raises `ArithmeticError`; it is not emitted as a metric.

```python
import json
import numpy as np
from repixel.evaluation.spatial_metrics import SDR_CONTRACT, evaluate_spatial

reference = np.zeros((3, 11, 11), dtype=np.float32)
prediction = np.ones_like(reference)
record = evaluate_spatial(
    reference,
    prediction,
    reference_contract=SDR_CONTRACT,
    prediction_contract=SDR_CONTRACT,
)
assert record["metrics"]["psnr"]["value"] == 0.0
assert record["metrics"]["ssim"]["windows_per_channel"] == 1
serialized = json.dumps(record, allow_nan=False)
```

## Verification evidence

All fixtures are generated from original formulas in
[`tests/test_spatial_metrics.py`](../tests/test_spatial_metrics.py). They include
analytic constant errors, unequal RGB errors, one-pixel impulses, crop-only
errors, inverse checkerboards, near-constant and extreme float32 predictions,
readonly strided views, and malformed metadata/input cases.

An independent scalar oracle uses 60-digit standard-library Decimal arithmetic,
Decimal Gaussian exponentials, and uncentered second moments of exact stored
float32 samples. It shares no production weights, traversal or reductions.
Frozen scalar expectations further bind the reference calculations:

| Original fixture | Expected SSIM |
| --- | ---: |
| Deterministic 3×13×15 modular pattern and shifted affine prediction | 0.48403110015950773 |
| Zero reference, unit impulse at center of each 11×11 channel | 0.0002643743162066148 |
| Zero reference, unit impulse at top-left of each 11×11 channel | 0.998826296357299 |
| 11×11 checkerboard versus its inverse | -0.9964064683569568 |

These are numerical regression fixtures, not image-quality benchmarks. No
external images, weights, MATLAB runtime, Torch, GPU or training are needed.
The author report records exact focused verification commands and outcomes;
independent acceptance belongs to the coordinator.
