# Optional perceptual metric protocol (A036)

**Real LPIPS is unavailable in this accepted-data scope.** No pretrained weights
are approved or acquired. `lpips`, `torchvision`, and `tqdm` are absent from the
worker environment. The adapter reports missing measurements as JSON `null`,
with a reason and the observed dependency versions. It never installs packages,
downloads weights, searches a checkpoint cache, or substitutes another model.

The adapter targets **LPIPS metric version 0.1, AlexNet, Python package
`lpips==0.1.4`**, with learned calibration enabled and scalar output. The
implementation and original test doubles establish availability, validation,
and conversion plumbing. They provide no actual LPIPS reference score, useful
image quality, perceptual validity, performance, training, or S1 promotion
evidence. The deferred S1 experiment and A035's unclipped linear metrics remain
separate protocols.

## Public API

```python
from repixel.evaluation.perceptual import (
    LocalLPIPSWeights,
    perceptual_availability,
    measure_lpips,
)
from repixel.evaluation.spatial_metrics import SDR_CONTRACT

availability = perceptual_availability()
assert availability["value"] is None
assert availability["reason"] == "approved_weights_missing"

record = measure_lpips(
    reference, prediction,
    reference_contract=SDR_CONTRACT,
    prediction_contract=SDR_CONTRACT,
    weights=None,
    crop_border=0,
    overshoot="reject",
)
```

`LocalLPIPSWeights(path, provenance)` describes one explicitly supplied local
NPZ and a JSON-compatible provenance dictionary. There is no default path,
default weight identity, provider download URL, or public bypass flag. Neither
API writes files. `perceptual_availability` needs only the standard library
when no approved artifact is present; importing the module does not import
NumPy, Torch, torchvision, or LPIPS. `measure_lpips` imports NumPy and the
accepted A035 validator lazily. A missing NumPy dependency returns unavailable.

Availability would mean that an approved artifact passed every local
integrity, provider-source, runtime, and strict model-load check. It would
still return `value=null`, `status="available"`, and
`reason="measurement_not_requested"`. A successful measurement would return
a finite Python float, `status="ok"`, and `reason=null`. Neither success path
is activated for any real artifact in the current revision.

## Repository approval and provenance boundary

The actual [research license register](../research/license_register.json) has
`acquisitions=[]`. Its SHA256 is
`a928de76ebe95532073af998a25f01076562eae09206836489a531dfeabcb3f7`.
It explicitly requires artifact-specific rights, identity, intended-use and
independent review before incorporating external weights. Package presence,
paper access, and a software license do not supply that approval. The relevant
[CNN provenance manifest](../research/references/cnn_residual.json) reserves
external models separately; the [sampling manifest](../research/references/spatial_sampling.json)
permits independently expressed transfer mathematics rather than copied
external code or images.

The adapter records the register hash and enforces an **empty source-controlled
approved-manifest digest allowlist**. An arbitrary caller dictionary containing
`approval.status="approved"` therefore returns
`artifact_not_approved_in_repository_register`. No runtime option can expand
the allowlist. Future activation requires independent review of the exact
artifact and runtime, a reviewed register update, an adapter source change to
bind the accepted manifest digest, and real-provider reference checks. Merely
editing a caller manifest, installing the package, or changing the register
alone cannot enable this revision. This assignment performs none of those
acquisitions or activation steps.

The proposed local declaration has these required fields. Values in a future
declaration must describe actual reviewed artifacts; there is deliberately no
copyable "approved real weights" example.

| Field | Required meaning |
| --- | --- |
| `schema_version` | Integer `1` |
| `format` | `lpips-alex-v0.1-full-state-npz-v1` |
| `artifact_id`, `source_url` | Exact identity and origin of the converted full-state bundle |
| `sha256`, `byte_size` | Lowercase SHA256 of exact NPZ bytes and positive exact byte count, at most 16 MiB |
| `license`, `license_evidence`, `attribution` | Artifact-specific rights evidence and required attribution; nonempty strings |
| `sources` | Exactly two independently reviewed source records, including source hashes/byte sizes, origin, rights evidence and attribution |
| `sources[*].role` and `artifact_id` | `backbone` / `torchvision.alexnet.IMAGENET1K_V1`, and `calibration` / `lpips.alex.v0.1` |
| `approval` | `status="approved"`, `intended_use="local_perceptual_evaluation"`, matching `artifact_sha256`, reviewer and review reference |
| `construction.recipe` | `lpips014-alex-random-shell-strict-npz-v1` |
| `construction.review_reference` | Independent review identifying the local conversion procedure, source artifact mapping, dependency notices, and no-download construction path |
| `construction.runtime_versions` | Exact versions of `numpy`, `torch`, `torchvision`, `lpips`, `scipy`, and `tqdm` |
| `construction.source_sha256` | Exact installed-source SHA256 values for the four provider files below |

The four source bindings are `lpips/lpips.py`,
`lpips/pretrained_networks.py`, `torchvision/models/alexnet.py`, and
`torchvision/models/_utils.py`. Every hash is verified against the installed
distribution's local file before provider import/construction. All runtime
versions must equal the reviewed declaration, and LPIPS must be 0.1.4. This
prevents silent runtime/provider selection. Source and manifest checksums
establish integrity, not the truth of a reviewer assertion or a sandbox for
hostile installed packages. The repository's independently reviewed allowlist
is the trust boundary; no actual entry exists.

The copied manifest digest uses SHA256 over compact sorted-key JSON with
`allow_nan=False`, default ASCII escaping, and no final newline. The manifest
is limited to 32,768 encoded bytes. The returned record preserves both its
full declaration and digest. The two original source-file hashes identify
upstream inputs to the conversion; this adapter verifies only the supplied
full-state bundle and provider source files, not unprovided upstream files.
The independent conversion review must establish that mapping.

## Local container and no-download construction

The complete state is one uncompressed NPZ of NPY-v1 arrays. Each array must
be C-order little-endian FP32, finite, and have exactly the named tensor shape
expected for LPIPS 0.1 AlexNet with dropout modules present. The state includes
all ten backbone weight/bias tensors, the two scaling buffers, and five
calibration weights under both registered aliases (`linN` and `lins.N`).
Omitting the backbone or allowing random layers to survive is prohibited.

The reader rejects URLs, a final symlink, FIFOs, non-regular files, files over
16 MiB, wrong byte count/hash, compression, duplicate or unknown archive
members, unknown keys, object dtypes, nonfinite values, and incorrect shapes or
payload lengths. NPY headers and exact expected shapes are checked before
array allocation. The archive has at most 64 members and at most 16 MiB of
aggregate uncompressed member data. Data is read once into bounded bytes and
decoded from that same verified snapshot, avoiding a hash-then-reopen race.
Neither `pickle` nor `torch.load` is used.

The [LPIPS constructor source](https://github.com/richzhang/PerceptualSimilarity/blob/master/lpips/lpips.py)
has separate controls for calibration and backbone initialization. The adapter
sets `pretrained=False`, `pnet_rand=True`, `net="alex"`, `version="0.1"`,
`lpips=True`, `spatial=False`, `pnet_tune=False`, `use_dropout=True`,
`model_path=None`, `eval_mode=True`, and `verbose=False` explicitly.
`pretrained=False` alone is insufficient: the
[backbone wrapper](https://github.com/richzhang/PerceptualSimilarity/blob/master/lpips/pretrained_networks.py)
passes the inverse of `pnet_rand` as torchvision's `pretrained` argument.

The [torchvision legacy argument wrapper](https://github.com/pytorch/vision/blob/main/torchvision/models/_utils.py)
maps false to `weights=None`. In the
[official AlexNet source](https://docs.pytorch.org/vision/stable/_modules/torchvision/models/alexnet.html),
only a non-null weights selection retrieves a state dictionary. These reviewed
paths explain why both flags are required. No fallback call with defaults is
permitted when this constructor fails. Mutable upstream web sources were
inspected on 2026-12-02; that inspection is not an immutable package approval
or an executed real-provider test. Runtime source hashes would bind a future
independently approved installation.

Construction runs inside an explicit CPU device context and a CPU RNG restore
context, followed by explicit CPU/FP32 placement. A non-FP32 global default
dtype returns `global_default_dtype_not_float32` **before** construction;
the adapter never changes that global setting. A caller's default device
cannot redirect construction to GPU. All parameter/buffer names and shapes
must match, `load_state_dict(strict=True)` must succeed, and every loaded value
must equal the supplied tensor, including duplicate aliases. Then evaluation
mode and disabled parameter gradients are enforced. There is no persistent
model cache and no random-weight fallback measurement.

## Image domain, normalization, and crop

The required input declarations are A035 `ImageContract` instances for
`ReplicateResidual-SDR-v1`: CHW little-endian FP32 RGB, sRGB primaries/D65,
linear light, exposure 1, nominal interval `[0,1]`. References are wholly
finite and in range; predictions are wholly finite and may overshoot. Shapes
must match. Arrays are not decoded, resized, recolored, rounded, or modified.

The adapter deliberately uses A035's **private** `_prepare` validator to retain
exact shared declaration, full-input, and crop validation. This is an internal
coupling to the accepted A035 implementation, not a new public API promise.
Focused tests cover the shared behavior; changes to that helper require joint
review. No A035 source is changed by A036.

`crop_border` removes the specified nonnegative integer pixel count from each
side of both inputs, after validating all pixels including discarded borders.
The record includes original/retained shapes and all four edges. There is no
automatic border crop, interpolation, spatial tiling, padding, or image-size
adjustment. LPIPS retains its own convolution and pooling architecture.

| Setting | Exact adapter behavior |
| --- | --- |
| Default overshoot policy | `reject`: any retained prediction channel sample outside `[0,1]` returns unavailable with null value |
| Explicit alternate policy | `clip`: clip only the retained prediction to `[0,1]` before transfer conversion; record full/retained out-of-range counts and actual clipped count |
| Cropped-away finite overshoot | Counted in full-input observations; does not affect the retained comparison |
| Reference processing | Never clip; any full-input range violation is an error |
| Transfer conversion | Independently expressed standard piecewise linear-sRGB to encoded-sRGB equation below |
| Provider normalization | `2*encoded - 1`, then contiguous FP32 NCHW with batch size 1 |
| Provider call | `normalize=False`, avoiding a second affine normalization; LPIPS 0.1's internal scaling layer remains enabled |
| Resizing and quantization | None; no 224-pixel classification resize/crop and no 8-bit rounding |
| Arithmetic | Transfer and affine arithmetic in float64 on the stored FP32 samples, then one conversion to FP32 |

For a retained channel value \(x\in[0,1]\), use

\[
E(x)=\begin{cases}
12.92x,&x\le0.0031308,\\
1.055x^{1/2.4}-0.055,&x>0.0031308,
\end{cases}\qquad T(x)=2E(x)-1.
\]

The transfer equation follows the
[W3C sRGB conversion mathematics](https://www.w3.org/TR/2026/CRD-css-color-4-20261201/#color-conversion-code),
expressed independently here. No W3C sample code is copied. The author's
[LPIPS package documentation](https://pypi.org/project/lpips/0.1.4/) requires RGB
tensors normalized to `[-1,1]`; its
[image utilities](https://github.com/richzhang/PerceptualSimilarity/blob/master/lpips/__init__.py)
use ordinary encoded image samples. Applying the sRGB transfer to RePixel's
linear source is an explicitly named RePixel protocol choice, not a claim
that LPIPS infers color encoding or validates a rendering pipeline.

`transformation_applied` is false until a provider has loaded. A requested
clipping policy and count of values requiring clipping can therefore be
reported even when actual clipped count remains zero because the provider is
unavailable. Inputs always remain unchanged.

## Bounds, records, and interpretation

Each original image is limited to 65,536 spatial pixels and 512 pixels on
either axis; the retained image must be at least 32 by 32. These are adapter
resource/geometry limits, not quality recommendations. Oversized inputs and
smaller retained images return explicit unavailable reasons. The CPU thread
count must be at most four; the worker tests use one. The adapter changes no
global thread, default-dtype, or determinism setting. There is no GPU path,
training mode, batching, automatic retry, or implicit data aggregation. The
finite per-call limits do not impose a hard wall timeout; callers still bound
invocation counts and supervising process duration.

Every result contains `available`, `status`, `reason`, `value`, `metric`,
`protocol`, `dependencies`, `missing_dependencies`, `weights`, `contracts`,
`preprocessing`, and `observed_values`, plus schema/implementation identifiers.
Input-specific fields are null for an availability-only query or a rejection
before image validation. Provider-load/evaluation exceptions are reported by
failure category and exception type, without returning a partial score.
Nonfinite, non-scalar, non-FP32, or non-CPU outputs are unavailable. Missing measurement
is never substituted with zero. Records serialize with
`json.dumps(record, allow_nan=False)`.

Malformed image types, incompatible `ImageContract` values, nonfinite inputs,
reference range errors, shape mismatches, invalid crops and unknown overshoot
policies raise `TypeError` or `ValueError`. Missing/invalid weights, missing
dependencies, unreviewed runtimes, integrity failures and provider failures
return unavailable records. These distinctions are part of the API contract.

The author's interpretation is that lower LPIPS distances indicate greater
similarity for that metric. It is not a percentage, a bounded quality score,
a PSNR substitute, or proof of human preference on RePixel/game imagery.
Never compare records without matching metric/network/package versions, exact
weight and manifest hashes, dependency versions, transfer/range conventions,
overshoot policy, crop extent, and aggregation. Explicit clipping suppresses
overshoot error and cannot be silently compared with unclipped A035 PSNR/SSIM.
Different reference datasets or viewing conditions require separate evidence.

The [LPIPS repository license](https://github.com/richzhang/PerceptualSimilarity/blob/master/LICENSE)
has BSD two-clause software terms; the
[torchvision license](https://github.com/pytorch/vision/blob/main/LICENSE) has
BSD three-clause software terms. These observations do not resolve rights or
provenance for an exact backbone checkpoint, calibration checkpoint, training
dataset, converted bundle, or transitive package. No license register entry
is added and no asset is acquired by this assignment.

## Focused evidence

The tests in [test_perceptual_metrics.py](../tests/test_perceptual_metrics.py)
use original modular patterns, scalar values, malformed local containers,
and a one-element dummy provider. The dummy returns the constant sentinel
`0.375` solely to verify result plumbing; that value is **not LPIPS** and has
no perceptual interpretation. Tests temporarily patch the approval gate,
provider source-check boundary, package metadata, and expected weight shapes
for that labeled dummy. They do not approve or execute a real pretrained
provider. Source-hash checks and strict real-container key rejection are also
tested independently of that patch.

A 60-digit Decimal scalar oracle checks the conversion of original stored
FP32 values at zero, the transfer breakpoint, 0.18, 0.5 and one against the
captured provider input. Further tests cover whole-input validation,
readonly/strided arrays, explicit clipping and crop accounting, unavailable
dimensions, dependency failures, repository approval rejection, corruption,
malicious headers, CPU/FP32 placement, disabled gradients, RNG restoration,
and nonfinite/provider failures. The standard-library-only subprocess checks
that the unavailable path imports no optional packages. The author report
records actual focused commands/results; independent acceptance is separate.
