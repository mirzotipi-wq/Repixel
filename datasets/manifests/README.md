# Original dataset manifests

`repixel.data.manifests` implements the A019 `SampleRecord-v1` metadata contract
using only the Python standard library. It performs no acquisition, file loading,
array conversion, training or legal approval. The checked-in example is three
original constant-color samples, with one sample in each split and six raw arrays
totalling 648 bytes. These fixtures test provenance and validation only.

## Public interfaces

```python
validate_manifest(document)  # Returns the same document; never modifies it.
content_digest(payload: bytes, *, dtype: str, shape: tuple[int, ...]) -> str
```

Both functions raise `ValueError` with a field location for invalid input.
Validation is fail-closed for missing fields, rights, array descriptors, schema
versions and unregistered protocols. The manifest is a JSON object:

```json
{
  "schema_version": 1,
  "schema_id": "SampleRecord-v1",
  "records": []
}
```

The `records` array must actually be nonempty. `schema_id` is optional, but any
supplied value must be `SampleRecord-v1`. Each record requires the following:

| Field | Meaning |
| --- | --- |
| `schema_version` | Integer `1`; booleans and unknown versions reject. |
| `sample_id`, `source_id` | Unique sample name and stable original scene identity before cropping or augmentation. |
| `split` | Exactly `train`, `validation` or `test`. |
| `scale` | Integer `2` or `4`. |
| `protocol_id` | `ReplicateResidual-SDR-v1`, or the explicitly separate temporal protocol below. |
| `lr`, `hr` | References `{path, dtype, shape, sha256}`; canonical `<f4`, CHW RGB, HR dimensions exactly scale times LR. |
| `color_profile`, `exposure` | `linear_srgb_d65_sdr_v1` and finite numeric `1.0`. |
| `seed` | Integer identifying generation; no RNG is used by this validator. |
| `generator` | `{formula_id, code_sha256, version, parameters}`; nonempty formula/version strings, SHA256 and JSON parameter object. |
| `provenance` | `{origin, license, attribution, no_external_assets, source_manifest_sha256}` as below. |
| `degradation` | Exact generation/acquisition model and geometry as below. |
| `lineage` | `{parent_ids: [], augmentation: {type: "identity"}}` for original unchanged samples; derived samples retain their source and declare parents and transformations. |

All SHA256 fields use exactly 64 lowercase hexadecimal characters. A sample may
also contain `schema_id` and an arbitrary JSON `metadata` object. Unknown sample
keys reject instead of silently discarding potentially misspelled contract fields.
JSON extension/parameter values cannot contain NaN, infinity, Python objects or
non-string object keys. The validator does not create defaults or infer rights.

`provenance.origin` must be `original_generated`, `license` must be `Apache-2.0`,
`no_external_assets` must be the boolean `true`, and attribution must name the
original synthetic author. Source manifests describe the original formula, code,
parameters, rights and scene/split identities; hash their exact UTF-8 file bytes.
Changing a source manifest creates a new hash and requires a new reviewed version.
The fixture's complete source record is `original_synthetic_v1.source.json`.

## Canonical array hashes and paths

An array hash includes its meaning as well as its data:

```text
SHA256(sorted_compact_UTF8_JSON({"dtype": dtype, "shape": list(shape)}) + LF + payload)
```

For example, a three-channel 1 by 1 float32 array starts with the exact bytes
`{"dtype":"<f4","shape":[3,1,1]}\n`. The payload must already be contiguous C-order
little-endian bytes. Supported dtypes are `<f4`, `<i8` and `|b1` with respective
element sizes 4, 8 and 1. Shapes are nonempty tuples of positive Python integers;
the byte length must equal the element count times the element size. Boolean
payload bytes must be zero or one. The function neither imports NumPy nor coerces
endianness, strides or values. Numerical pixel/depth validity remains a loader or
generator check; hashing float32 bytes does not establish their finiteness.

References use safe relative POSIX paths, with no absolute path, `..`, `.`, empty
component, backslash, URL scheme or control character. Resolve them against the
dataset's declared root. Lexical validation does not inspect symlinks; the file
loader must enforce its own root containment. A manifest cannot bind one path to
incompatible dtype, shape or checksum descriptors.

`validate_manifest` checks hashes syntactically and compares declared identities.
It cannot prove they describe the actual files. Callers must read each allowed
file and compare `content_digest(payload, dtype=ref["dtype"],
shape=tuple(ref["shape"]))` against `ref["sha256"]` before using it, and verify
the actual generator/source-manifest hashes. A021's acquisition SHA256 hashes a
whole artifact file; that hash is different from this header-prefixed array hash.

## Split and lineage invariants

Validate the **combined train, validation and test records** in one call to
establish partition disjointness. A single-split/subset manifest is accepted but
cannot establish disjointness against records that were not supplied.

Sample IDs are unique. Source IDs, parent sample/source IDs and sequence IDs stay
in one split. Sample, source and parent identifiers share a stable identity
namespace so renamed crops, a parent absent from the manifest, and transitive
parent chains cannot bypass the split check. A derived sample referencing a
present parent must retain that parent's original `source_id`. Source IDs cannot
bind conflicting source-manifest hashes within one document.

Any repeated LR or HR canonical digest across splits rejects, even when filenames
and source IDs differ. Repetition within a split is permitted for declared crops
and derived views; it does not bypass unique sample IDs. Auxiliary masks and
constant depth/ID fields are allowed to share values across independent sources:
an all-valid mask alone does not identify image content. Parent/source/sequence
checks still cover every complete temporal sample. This is exact identity
checking, not perceptual duplicate detection or a guarantee that an author
truthfully described an undeclared ancestor.

## Degradation metadata

The selected spatial protocol uses `method: "exact_box_mean_v1"`, `scale`,
`original_hr_size: [H0,W0]`, `retained_hr_size: [H,W]`, `crop_origin: [y,x]`,
`discarded_bottom` and `discarded_right`. Retained dimensions must match the
referenced HR and equal `scale * floor(original_dimension / scale)`. Crop origins
are nonnegative HR coordinates divisible by the scale; only bottom/right pixels
are discarded. A023's optional `source_id`, `seed`, `protocol_id`, `lr_size`,
`lr_crop_origin`, `crop_origin_units: "hr_pixels_yx"`, `color_profile`, `exposure`
and numerical `parameters` are checked for consistency when supplied. Declared
box parameters cannot substitute blur, noise, an alternate kernel/stride or a
different accumulation/output dtype.

## Complete temporal groups

The following fields are an all-or-none top-level group. Missing motion is never
silently converted into valid zero motion. The optional `frame_schema_id` must
equal `FrameRecord-v1` when supplied.

| Field | Representation |
| --- | --- |
| `sequence_id`, `frame_id`, `timestamp` | Stable nonempty sequence, nonnegative integer frame ID, finite nonnegative time. |
| `render_extent`, `output_extent` | `[width,height]`, matching LR and HR respectively, as in A015's `R=(W,H)`. |
| `viewport` | `{origin:[x,y], size:[width,height]}`; size matches output extent. |
| `jitter_xy` | Two finite raw-pixel components in `[-0.5,0.5)`. |
| `backward_uv` | `<f4` reference with shape `[2,H,W]`; backward jitter-free normalized UV. |
| `geometry_valid`, `correspondence_valid`, `photometric_compatible`, `reactive` | Separate `|b1` references with shape `[1,H,W]`. |
| `z_current_m`, `z_pred_prev_m` | `<f4` references with shape `[1,H,W]`; positive axial view depth in meters on valid geometry. |
| `surface_id` | `<i8` reference with shape `[1,H,W]`. |
| `reset_reason` | Explicit nonempty reason or JSON `null`. |
| `projection` | Complete known projection metadata below. |

`visible_previous` and `disocclusion` are supported optional oracle `|b1` mask
references with shape `[1,H,W]`; either requires a complete temporal group. They
remain separate from a reconstruction method's own history-acceptance mask.

Projection requires `type` (`perspective` or `orthographic`), positive finite
`near_m`, `far_m` exceeding near or null with `infinite_far: true`, positive finite
`meters_per_unit`, integer `forward_axis_sign` of -1 or 1, `ndc_interval`
(`zero_to_one` or `negative_one_to_one`), two distinct finite `viewport_depth`
endpoints and boolean `reversed`. Infinite far is supported only with perspective.
This validates declarations; it does not linearize depth or reconstruct history.

A024's explicitly separate `SyntheticTemporal-LinearSDR-v1` protocol describes
jittered analytic raw point samples with unjittered output targets. It requires a
complete temporal group, exposure 1, `method: "analytic_point_sample_v1"`, no
crop/discard and identical original/retained HR dimensions. Its degradation
parameters require `sampling: "analytic_point"` and `jitter_xy` matching the frame.
These samples cannot be labeled as the selected box-mean spatial protocol. Other
protocols, HDR profiles and unknown projection conventions remain unsupported.
Generators may return in-memory arrays; composition code must persist/hash them
and replace array values with references before passing this JSON validator.

## Reproduction

From the repository root:

```bash
PYTHONPATH=src python datasets/manifests/build_original_fixture.py
PYTHONPATH=src python -m unittest discover -s tests -p test_data_manifests.py -v
```

The generator records its own exact source-file hash. The tests verify all six
actual payloads, source hash and generator hash, and check schema/right failures,
shape/dtype/path corruption, duplicate image content, parent-source leakage,
temporal group integrity and standard-library-only import. No external dataset,
pretrained weights or quality/performance measurements are included.
