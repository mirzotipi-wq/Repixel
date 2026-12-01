# Original synthetic fixtures

`repixel.data.synthetic` generates small original NumPy arrays in memory. It
loads no textures, photographs, game captures, meshes, weights, or other external
assets. Generated source descriptors declare Apache-2.0 and attribution to
“RePixel original synthetic author”. These fixtures test selected numerical
contracts; they are **not equivalent to real game footage**, a renderer, or
evidence of reconstruction quality or real-time performance.

## Spatial API

```python
from repixel.data.synthetic import generate_spatial

hr, metadata = generate_spatial({
    "family": "checkerboard", "height": 32, "width": 32, "seed": 11,
    "split": "train",
    "parameters": {"background": 0.125, "amplitude": 0.5, "cell_size": 1},
})
```

The result is a contiguous little-endian float32 `[3,H,W]` array with finite
linear-light RGB values in `[0,1]`, sRGB primaries/D65, and exposure1. Defaults
are a 32×32 checkerboard, seed0, and the train split. `source_id` may be supplied;
otherwise a content/recipe identity is generated. `exposure` may only be 1.
Unknown keys are rejected. Generation never modifies the input specification or
NumPy's global random state.

| Family | Parameters | Original formula |
| --- | --- | --- |
| `constant` | `color` | A scalar or RGB constant |
| `ramp` | `axis`: x/y/diagonal; `low`, `high` | Linear interpolation at normalized half-pixel centers |
| `edge` | `orientation`: vertical/horizontal/diagonal; `position` in [0,1]; `low`, `high` | A binary half-plane using the normalized center coordinate |
| `impulse` | `position_xy`: integer center indices; `background`, `color` | Exactly one changed pixel |
| `sinusoid` | `cycles_xy`, `phase` in radians, `offset`, `amplitude` | Offset plus amplitude times sine of the two-dimensional phase |
| `geometric` | `shape`: rectangle/disk; `rect_xywh` or `center_xy`/`radius`; `background`, `color` | Analytic half-open rectangle or closed disk, sampled at centers |
| `checkerboard` | `cell_size`, `phase_xy`, `background`, `amplitude` | Background plus amplitude times parity of cell coordinates |
| `texture` | None | Local explicit PCG64 uniform RGB values |

Colors accept a scalar or three values. Omitted colors/phases are resolved using
the local seeded PCG64 generator. Fully specified constants need not change
when the seed changes: content hashes, rather than seed uniqueness, detect
duplicate arrays. The six S1 families are constant/ramp/edge/impulse/sinusoid/
geometric; checkerboard additionally supports the original P0 fixture recipe.
This module does not freeze or execute the P0/S1 training splits or runs.

The metadata bundle contains `source_id`, `split`, `seed`, `protocol_id`,
`color_profile`, `exposure`, `generator`, `provenance`, `lineage`,
`content_sha256`, and `source_manifest`. Generator metadata records formula ID,
version, the SHA256 of the loaded generator source file, and all resolved
parameters. Canonical array SHA256 hashes sorted compact JSON containing dtype
and shape, a newline, then C-order bytes. The source manifest is hashed as sorted
compact UTF-8 JSON without a trailing newline. Its digest is carried in
`provenance.source_manifest_sha256`. Split is excluded from source identity so
relabeling a scene cannot conceal source leakage.

Compose the HR with A023 `make_pair` to obtain exact box-mean LR and degradation
metadata, then add sample ID/scale and preserve this metadata in SampleRecord-v1.
The returned metadata is a bundle, not a finished persisted SampleRecord.

## Temporal API

```python
from repixel.data.synthetic import generate_sequence

frames = generate_sequence({
    "render_extent": [12, 8],  # width, height
    "scale": 2, "frames": 4, "seed": 23,
    "jitter_sequence": [[0, 0], [-0.25, 0.25], [0.25, -0.25], [0, 0]],
    "objects": [{
        "surface_id": 7, "rect_xywh": [4, 4, 8, 8],
        "velocity_xy": [2, 0], "depth_m": 2, "color": [0.8, 0.4, 0.1],
    }],
    "reset_frames": {3: "explicit"},
})
```

The result is an ordered list of flat in-memory FrameRecord-v1 dictionaries.
One immutable sequence source manifest binds the generator/scene and every
frame's array hashes. All frames share its source ID and manifest SHA256;
per-frame content hashes remain separate. Validate the combined sequence when
establishing a dataset so conflicting scene manifests and split leakage fail.
Top-level arrays are supplied directly; a persistence/composition adapter must
write arrays and replace them with `{path,dtype,shape,sha256}` references before
calling A022's JSON manifest validator. Retain/persist the source manifests and
move non-schema diagnostics such as `source_manifest`/`content_sha256` into
adapter metadata, or omit them after preserving their evidence. This generator
does not write files, acquire assets, import the manifest/degradation modules,
or silently add a batch dimension.

`SyntheticTemporal-LinearSDR-v1` is an explicitly distinct registered protocol.
`lr` is an analytic point sample at each jittered raw center; `hr` is the
unjittered reference at output centers. Its degradation method is
`analytic_point_sample_v1`. Jittered point samples cannot be described as the
selected spatial protocol's `exact_box_mean_v1` acquisition.

Supported specification keys are `render_extent` (default [16,16]), `scale`
(2 or4; default2), `frames` (default4), `seed`, `split`, `source_id`,
`sequence_id`, `exposure` (only1), `objects`, `background`,
`background_depth_m` (default8), `jitter_xy` (a constant [x,y]) or
`jitter_sequence` (one [x,y] per frame), `reset_frames`, `fps` (default60), and
`viewport_origin` (default [0,0]). Jitter lies in `[-0.5,0.5)` raw-pixel units.
Viewport origins are metadata for an active image in an atlas; fixture arrays
contain the active image, so origins are already removed in UV normalization.

Each opaque object is a half-open rectangle with `rect_xywh`, `velocity_xy`
(output pixels/frame), `surface_id` (unique positive integer), `depth_m`,
optional `depth_velocity_m` (meters/frame), and constant `color`. Background is
surface0 with positive axial depth. Nearer surfaces occlude farther surfaces;
lower ID breaks equal-depth ties. Depths remain in front of the background and
inside the declared finite orthographic projection for every frame. Translations
may be fractional or negative. Axial motion is independent of projected x/y
motion for this orthographic fixture.

| Field | Meaning |
| --- | --- |
| `lr`, `hr` | Float32 `[3,H,W]` and `[3,sH,sW]`, canonical linear SDR, exposure1 |
| `render_extent`, `output_extent` | `[W,H]`, `[sW,sH]`; viewport origin/size are x/y and width/height |
| `frame_id`, `timestamp` | Contiguous zero-based index and index/fps |
| `backward_uv` | Float32 `[2,H,W]`, same-material `u_previous - u_current`, jitter-free |
| `geometry_valid` | Boolean `[1,H,W]`; previous material endpoint lies in the previous viewport and the frame has a usable predecessor |
| `correspondence_valid` | Previous endpoint is geometrically valid and the same surface is visible there |
| `photometric_compatible` | Same as correspondence for these opaque fixed-radiance surfaces and exposure1 |
| `reactive` | All false; transparent/animated radiance fixtures are unsupported |
| `visible_previous` | Independent analytic visibility oracle, identical to correspondence here |
| `disocclusion` | Current sample has no visible previous correspondence, including newly entering surfaces; false on resets |
| `z_current_m`, `z_pred_prev_m` | Positive float32 axial depth of the current material point in the current and previous view; `[1,H,W]` |
| `surface_id` | Little-endian int64 `[1,H,W]` |
| `projection` | Complete finite orthographic projection/depth convention metadata |
| `reset_reason` | `first_frame`, supplied reset reason, or null |

For an object moving by `(vx,vy)` in an output of `(Ow,Oh)`, backward motion is
`(-vx/Ow,-vy/Oh)`, with only the unavoidable float32 storage rounding. The
analytic visibility query uses its full-precision previous material endpoint,
not a rounded or nearest-pixel lookup into an old image. Background motion is
valid zero when visible. Nonzero viewport origins and jitter do not enter this
jitter-free displacement. Raw previous sampling instead uses
`q_raw = R_previous*((p+0.5+J_current)/R_current+d)-J_previous-0.5`.

On first frame and explicit resets, geometry/correspondence/photometric/visibility
masks are false, disocclusion is false (no compared pair), motion is zero with
invalid correspondence, and predicted depth is a positive current-depth
placeholder. The frame has no valid history bridge. `reset_frames` invalidates
history; it does not itself change object positions or simulate a new camera.
Subsequent ordinary frames again carry exact pairwise correspondences.

Analytic point visibility is separate from the strict discrete history footprint
test: later temporal code must still inspect **every nonzero-weight bilinear
tap** for bounds, surface ID, positive depth, and history validity. A visible
analytic point does not guarantee all such taps lie on that surface.

## Bounds and evidence limits

Spatial generation permits at most1,048,576 pixels, each dimension at most4096.
Sequences permit at most256frames,16objects, and1,048,576 aggregate raw plus
output pixels. Validation occurs before allocation/rendering. This is a finite
in-memory fixture API, not a stream/checkpoint service or an unbounded dataset
builder. Generation returns no partial sequence after an error.

Same specification and loaded code in the same NumPy environment produce equal
arrays and metadata. Sine/library floating arithmetic and NumPy versions are
not promised bitwise portable; the texture recipe explicitly records its NumPy
version, and all arrays carry actual canonical content hashes. Code edits
change generator/source identity. No training, GPU work, external acquisition,
natural-image comparison, latency measurement, HDR, non-unit exposure protocol,
camera rotation, perspective deformation, dynamic resolution, or transparent
multilayer reconstruction is implemented or claimed here.
