# NumPy interpolation baselines

A034 implements **`repixel_separable_interpolation_v1`** for the selected
[ReplicateResidual-SDR-v1 contract](../research/implementation_spec.md).
The public implementation is [repixel.baselines](../src/repixel/baselines.py).
It provides native 2× and native 4× bilinear, Keys bicubic, and Lanczos-3
predictions with explicit geometry, precision and border rules. There are no
external images, pretrained weights or library resampler calls in this work.

## Public API

```python
from repixel.baselines import MODES, protocol_metadata, upscale

# lr is a manifest-validated NumPy [3, H, W] little-endian float32 array.
prediction = upscale(lr, scale=4, mode="lanczos3")
recorded_protocol = protocol_metadata(scale=4, mode="lanczos3")
```

`upscale(image, *, scale, mode="bicubic")` returns a new C-contiguous
little-endian float32 array. `protocol_metadata(*, scale, mode="bicubic")`
returns a fresh JSON-safe dictionary. `MODES` is
`("bilinear", "bicubic", "lanczos3")`; other names are rejected. Both APIs
accept Python and NumPy integers 2 and 4, and reject booleans, floats,
fractional scales and anisotropic scales. Native 4× uses one direct 4×
coordinate mapping, rather than composing two calls at 2×.

The runtime depends on NumPy and the standard library. It does not import
Torch or Pillow. The optional Torch comparison in the test suite is separate
from the implementation.

| Property | Required convention |
| --- | --- |
| Stored input | Ordinary NumPy ndarray, CHW `[3,H,W]`, H and W positive |
| Channels | R, G, B; no alpha, channel reordering or batching |
| Input numeric format | Little-endian float32, finite values in [0, 1] |
| Color | Linear-light RGB, sRGB primaries, D65, exposure 1 |
| Output shape | `[3, scale*H, scale*W]`, exact integer extents |
| Output numeric format | New C-contiguous little-endian float32 storage |
| Prediction range | **Unclipped**, including negative and above-one excursions |
| Preprocessing | Identity in linear light; no gamma transform, color conversion, quantization or antialias prefilter |
| Coordinates | Integer source indices denote sample centers; y grows down and x grows right |
| Borders | Clamp each tap's integer index to the nearest edge, keeping its weight |
| Accepted storage | Read-only, noncontiguous and negative-stride arrays; input is never modified |

A raw array cannot prove its color encoding or layout intent. The caller must
validate its source manifest and provide the declared CHW linear-light values.
In particular, encoded sRGB and HWC data must not be relabeled as this protocol.
The API rejects incompatible shape/dtype and invalid samples; it does not
guess or convert them. A three-channel axis of length three can be structurally
ambiguous with HWC data, so provenance/layout validation remains a caller duty.

## Sampling definition

For either axis, output sample index `j` maps to source position

```text
u = (j + 0.5) / scale - 0.5
n = floor(u)
```

This is the half-pixel coordinate equation specified by
[ONNX Resize](https://onnx.ai/onnx/operators/onnx__Resize.html) and selected by
the RePixel contract. Each axis is processed independently. For a kernel with
radius `r`, use the `2*r` integer positions

```text
n - r + 1, ..., n + r
```

For each position `i`, form `k(u-i)`, divide all weights by their sum for that
output coordinate, and then clamp `i` into `[0, length-1]`. The normalized
weights, including negative weights, remain attached to the original taps.
Duplicate edge indices retain their individual contributions in ascending
unclamped-index order.

In symbols, `w_i = k(u-i) / sum_l k(u-l)`, and the 1D value is
`sum_i w_i * image[clamp(i)]`. Apply this in x and then in y, independently to
each RGB channel.

**The source coordinate itself is not clamped before kernel evaluation.**
That distinction affects bicubic/Lanczos at the first and last output centers.
There is no truncation of out-of-bounds weights, renormalization of only valid
taps, reflection, zero extension, wrapping or border crop. A singleton axis is
valid: all taps address its only stored sample.

### Bilinear

Radius 1, two taps per axis:

```text
k(t) = max(1 - abs(t), 0)
```

For the dyadic phases used by scales 2 and 4, weights are exact binary fractions.
The geometry agrees with the selected model baseline's
`torch.nn.functional.interpolate(..., mode="bilinear", align_corners=False,
recompute_scale_factor=False, antialias=False)`. The
[official PyTorch 2.15 documentation](https://docs.pytorch.org/docs/2.15/generated/torch.nn.functional.interpolate.html)
describes its half-pixel interpretation and edge-value padding. A measured
tolerance comparison is recorded below; the NumPy and Torch implementations
are not assumed to have identical floating-point execution.

### Bicubic

Radius 2, four taps per axis, **Keys coefficient a = -0.5**. With `d = abs(t)`:

```text
k(t) = (a+2)*d^3 - (a+3)*d^2 + 1     for 0 <= d < 1
       a*d^3 - 5*a*d^2 + 8*a*d - 4*a for 1 <= d < 2
       0                              otherwise
```

The polynomial is based on R. G. Keys, *Cubic Convolution Interpolation for
Digital Image Processing*, IEEE Transactions on Acoustics, Speech, and Signal
Processing 29(6), 1153–1160 (1981),
[DOI 10.1109/TASSP.1981.1163711](https://doi.org/10.1109/TASSP.1981.1163711),
equations (4) and (15). The primary paper was read through the
[Ncorr-hosted paper copy](https://ncorr.com/download/publications/keysbicubic.pdf)
because the publisher landing page required a browser challenge.

Only the mathematical kernel is adopted. RePixel's selected replicated-edge
extension differs from the paper's extrapolated endpoint construction; the
paper's endpoint accuracy results are not claimed for this border rule.
Normalization is explicit even though these cubic phase weights sum exactly
to one in the implemented 2×/4× arithmetic.

### Lanczos-3

Radius 3, six taps per axis:

```text
sinc(t) = sin(pi*t)/(pi*t), with sinc(0) = 1
k(t) = sinc(t) * sinc(t/3) for abs(t) < 3
       0                  otherwise
```

The windowed-sinc definition is described in Pharr, Jakob and Humphreys,
[*Physically Based Rendering*, fourth edition, §8.8.7](https://www.pbr-book.org/4ed/Sampling_and_Reconstruction/Image_Reconstruction#WindowedSincFilter).
This implementation evaluates the normalized sinc through `numpy.sinc` and
normalizes each discrete tap set to preserve constant images. It uses a
separable square support, without scale-dependent widening during enlargement.
The kernel, normalization, clamped-tap border and precision together define
the method; no equality to a Pillow or Torch Lanczos resize is asserted.

All numerical code and fixture generators here are independently authored.
Sources were consulted for mathematical definitions and coordinate/API
semantics; no source code, paper figures, photographs or external image assets
were incorporated.

## Precision and bounded resources

Coordinates, weights, weighted products, sums and the full horizontal
intermediate are float64. The x pass completes before the y pass. Taps are
accumulated in ascending original source-index order; there is no BLAS/matrix
reduction or global cache. Each output is narrowed to float32 only after both
passes. The precision regression fixture detects an implementation that rounds
the horizontal intermediate to float32 prematurely.

The default implementation checks both limits before scanning pixel values or
allocating tap/working arrays:

- Maximum output extent per axis: **16,384**.
- Maximum number of spatial output pixels: **16,777,216**, excluding channels.

The output allocation is at most 192 MiB. The full horizontal intermediate is
`3*H*(scale*W)` float64 elements, at most 192 MiB at 2× or 96 MiB at 4×.
Individual strip buffers contain at most 131,072 spatial pixels, or 3 MiB when
float64 RGB. Several such temporary buffers and axis tables can be live at
once; these component bounds are not a measured process-RSS guarantee.
The caller's input, allocator overhead and imported libraries also consume
memory. This is a bounded CPU reference for research, without streaming,
batching, arbitrary-size tiling, cancellation callbacks, autograd or a GPU
backend.

Input type, dtype, shape, finiteness and range are validated. Errors are
`TypeError` for unsupported types and `ValueError` for unsupported values or
extents. Output values remain finite for this bounded input/kernel contract,
and overshoot is retained. Repeated calls are deterministic in the tested
environment; cross-version or cross-platform bit identity is not guaranteed,
especially for transcendental sinc evaluation.

## Independent fixed references

The step fixture is one RGB row with values `[0,1]` repeated in every channel.
The singleton y axis repeats the same reference row. These are real-number
reference values; test expectations narrow them to float32 once.

| Mode | Scale | Expected output row |
| --- | ---: | --- |
| bilinear | 2 | `[0, 0.25, 0.75, 1]` |
| bilinear | 4 | `[0, 0, 0.125, 0.375, 0.625, 0.875, 1, 1]` |
| bicubic | 2 | `[-0.0703125, 0.203125, 0.796875, 1.0703125]` |
| bicubic | 4 | `[-0.0732421875, -0.0478515625, 0.083984375, 0.345703125, 0.654296875, 0.916015625, 1.0478515625, 1.0732421875]` |
| lanczos3 | 2 | `[-0.10316235017406385, 0.21039157608873646, 0.7896084239112635, 1.103162350174064]` |
| lanczos3 | 4 | `[-0.1175378594977297, -0.06453763608169008, 0.09189103104407638, 0.34953153994153374, 0.6504684600584663, 0.9081089689559236, 1.06453763608169, 1.1175378594977297]` |

[tests/test_baselines.py](../tests/test_baselines.py) also freezes center-impulse
responses for length-three and length-five rows. Their outer product defines an
asymmetric 3×5 spatial impulse response in one color channel. It freezes
Lanczos output for the ramp `[0,0.25,0.5,0.75,1]`; normalized Lanczos does not
exactly reproduce all linear ramps at these discrete phases, so a straight-line
oracle would be incorrect for that mode.

The tests cover constant images, singletons, odd dimensions, both borders,
impulse support and RGB independence, mirror/transpose consistency, native 4×
versus cascaded 2×, input rejection and allocation limits. Cubic additionally
matches a `fractions.Fraction` oracle built from cubic Hermite basis functions
and central-difference slopes, rather than from the implementation's kernel
polynomial. A small-to-large precision fixture tests narrowing order.
Changing strip sizes must leave identical output.

### Reference derivation

Triangle and cubic fixtures are exact rational values. Cubic references were
derived from the independent Hermite construction with adjacent slopes
`(f[i+1]-f[i-1])/2` and `(f[i+2]-f[i])/2`, using replicated samples beyond
the edge.

Lanczos literals were calculated with 90-digit `decimal.Decimal` arithmetic,
the pi literal below, and a convergent sine Taylor series stopped below
`1e-85`. No baseline function was imported during derivation. This bounded
standalone generator reproduces the Lanczos step, impulse and ramp references:

```python
from decimal import Decimal as D, ROUND_FLOOR, localcontext

PI = D(
    "3.141592653589793238462643383279502884197169399375105820974944592307816406"
    "2862089986280348253421170679"
)

def sine(x):
    term = total = x
    for k in range(1, 160):
        term *= -x*x / D((2*k)*(2*k+1))
        total += term
        if abs(term) < D("1e-85"):
            return total
    raise RuntimeError("reference series did not converge")

def reference(values, scale):
    values = list(map(D, values))
    result = []
    for j in range(len(values)*scale):
        u = D(2*j+1)/D(2*scale) - D("0.5")
        n = int(u.to_integral_value(rounding=ROUND_FLOOR))
        numerator = denominator = D(0)
        for i in range(n-2, n+4):
            d = u-i
            a = D(1) if d == 0 else sine(PI*d)/(PI*d)
            b = D(1) if d == 0 else sine(PI*d/3)/(PI*d/3)
            weight = a*b
            numerator += weight*values[min(max(i, 0), len(values)-1)]
            denominator += weight
        result.append(float(numerator/denominator))
    return result

with localcontext() as context:
    context.prec = 90
    for source in ([0, 1], [0, 1, 0], [0, 0, 1, 0, 0],
                   ["0", "0.25", "0.5", "0.75", "1"]):
        for scale in (2, 4):
            print(source, scale, reference(source, scale))
```

Fixed-reference assertions use zero relative tolerance and absolute tolerance
`1e-7` after float32 narrowing. Exact rational Hermite, constants, deterministic
repeats and chunk equivalence have exact equality assertions. The Torch
bilinear comparison uses `atol=2e-7, rtol=0` for CPU float32 inputs of shapes
`[1,3,H,W]`, with `(H,W)` equal to `(1,1), (1,5), (3,1), (5,7), (17,19)`,
at both scales. It skips explicitly when optional Torch is absent.

## Recorded verification

Measured on **2026-12-02T01:00:00.548775+00:00**, Debian GNU/Linux 13 (trixie),
x86_64, Intel Xeon Platinum 8573C, kernel 6.18.64.
The project CI target remains Ubuntu 24.04; this worker did not run hosted CI.
Python 3.12.16, NumPy 2.3.5,
Torch 2.15.0+cpu, Pillow 13.0.0,
pytest 9.2.0, Ruff 0.17.6,
jsonschema 4.26.0 were installed. Pillow is recorded for
environment context and was not a resampling backend or numeric oracle.

The focused suite passed **18 tests and 199 subtests**, with no skips, in
**1.72 seconds**. One unrelated installed AnyIO pytest-plugin deprecation
warning was reported. The fixed step and 3×5 impulse outputs matched every
float32 reference **exactly** in this environment (maximum absolute error 0
for all six mode/scale combinations). The optional Torch comparison actually
ran: its maximum absolute discrepancy was **1.1920928955078125e-7** across ten
shape/scale combinations. This is measured tolerance agreement, not general
bit identity.

The largest step excursions in the measured fixtures were Lanczos-3 at 4×:
minimum **-0.11753785610198975**, maximum **1.1175378561019897**.
Bicubic also retains excursions; downstream loss/metrics must see these values.

### Small CPU timing record

Timing used one original `default_rng(34)` float32 image of shape `[3,48,64]`
with values in [0,1], all modes, and both scales. Each combination had two
unmeasured warmup calls followed by nine measured calls using
`time.perf_counter_ns()`. Times include validation, tap construction,
allocation and both passes. There is no cached plan or reused output.
OMP, MKL and OpenBLAS thread environment variables were all set to 1.

| Mode | Scale | Output CHW | Median ms | 95th percentile ms |
| --- | ---: | --- | ---: | ---: |
| bilinear | 2 | 3 × 96 × 128 | 0.314867 | 0.561999 |
| bilinear | 4 | 3 × 192 × 256 | 1.887591 | 3.308907 |
| bicubic | 2 | 3 × 96 × 128 | 0.593286 | 0.801732 |
| bicubic | 4 | 3 × 192 × 256 | 2.812374 | 3.376606 |
| lanczos3 | 2 | 3 × 96 × 128 | 0.605294 | 0.963781 |
| lanczos3 | 4 | 3 × 192 × 256 | 3.574649 | 4.493644 |

The percentile is the linear sample quantile of only nine observations. These
are descriptive tiny-array CPU measurements on a shared host, without an
isolated performance claim, representative game imagery, trained-model
comparison or resolution scaling claim. Raw nanoseconds, output-byte hashes,
full protocol metadata and environment details are in
[034.json](../.agents/reports/agents/034.json).
**GPU timing is unavailable**: this implementation is NumPy CPU-only, and no
GPU run was authorized or attempted. No useful reconstruction-quality or
real-time conclusion follows from these timings.

## Reproduction and evaluation records

From the repository root, with the project's environment active:

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python -m pytest -q tests/test_baselines.py
python -m ruff check src/repixel/baselines.py tests/test_baselines.py
python -m ruff format --check src/repixel/baselines.py tests/test_baselines.py
```

To repeat just the timing procedure:

```python
import time
import numpy as np
from repixel.baselines import MODES, protocol_metadata, upscale

image = np.random.default_rng(34).random((3, 48, 64), dtype=np.float32)
for mode in MODES:
    for scale in (2, 4):
        for _ in range(2):
            upscale(image, scale=scale, mode=mode)
        nanoseconds = []
        for _ in range(9):
            start = time.perf_counter_ns()
            output = upscale(image, scale=scale, mode=mode)
            nanoseconds.append(time.perf_counter_ns() - start)
        print(protocol_metadata(scale=scale, mode=mode), nanoseconds)
```

A039 or any other evaluator should persist the returned protocol metadata,
input/target shapes, immutable source and split identities, array hashes, the
source commit, hardware and timing procedure alongside its metrics. Use the
same LR samples, targets and declared metric crops across methods. Record
prediction minimum/maximum or excursion counts, and retain the unclipped
prediction for metrics. If an image is clipped/encoded for display, identify
that as a distinct presentation artifact; it must not replace the prediction
used for numerical evaluation.

The raw ndarray API does not validate manifests, assign split membership,
compute quality metrics, load checkpoints or decide a benchmark's fairness.
Those responsibilities remain with the existing data/evaluation callers.
