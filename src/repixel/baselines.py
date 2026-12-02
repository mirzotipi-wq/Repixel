"""Bounded NumPy interpolation for ReplicateResidual-SDR-v1.

The caller supplies stored CHW linear-light sRGB/D65 float32 RGB in [0, 1].
An array cannot identify its own color encoding; the caller must validate its
manifest. No transfer function, quantization, antialias prefilter, or output
clamp is applied. See evaluation/baselines.md for equations and fixed fixtures.
"""

from __future__ import annotations

import platform

import numpy as np

from repixel import __version__

PROTOCOL_ID = "ReplicateResidual-SDR-v1"
METHOD_ID = "repixel_separable_interpolation_v1"
COLOR_PROFILE = "linear_srgb_d65_sdr_v1"
MODES = ("bilinear", "bicubic", "lanczos3")
MAX_OUTPUT_PIXELS = 16_777_216
MAX_OUTPUT_SIDE = 16_384
_CHUNK_PIXELS = 131_072
_RADII = {"bilinear": 1, "bicubic": 2, "lanczos3": 3}


def _settings(scale, mode):
    if isinstance(scale, (bool, np.bool_)) or not isinstance(scale, (int, np.integer)):
        raise TypeError("scale must be an integer (not bool)")
    scale = int(scale)
    if scale not in (2, 4):
        raise ValueError("scale must be exactly 2 or 4")
    if not isinstance(mode, str):
        raise TypeError("mode must be a string")
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    return scale, mode


def protocol_metadata(*, scale, mode="bicubic"):
    """Return a fresh JSON-safe description of the actual interpolation protocol.

    Persist this alongside input/target identities, shapes and the source commit
    in evaluation records. Versions describe this process; no optional library
    is imported or used as an interpolation backend.
    """
    scale, mode = _settings(scale, mode)
    return {
        "protocol_id": PROTOCOL_ID,
        "method_id": METHOD_ID,
        "mode": mode,
        "scale": scale,
        "color_profile": COLOR_PROFILE,
        "exposure": 1.0,
        "layout": "CHW",
        "channels": ["R", "G", "B"],
        "input_dtype": "little_endian_float32",
        "input_range": [0.0, 1.0],
        "output_dtype": "little_endian_float32",
        "output_range": "unclipped",
        "preprocessing": {
            "color_conversion": "none",
            "transfer_function": "identity_linear_light",
            "quantization": "none",
            "antialias_prefilter": False,
            "clipping": "none",
        },
        "coordinates": {
            "mapping": "(output_index + 0.5) / scale - 0.5",
            "integer_indices": "sample_centers",
            "align_corners": False,
        },
        "kernel": {
            "name": {"bilinear": "triangle", "bicubic": "keys_cubic", "lanczos3": "lanczos"}[mode],
            "radius": _RADII[mode],
            "taps_per_axis": 2 * _RADII[mode],
            "cubic_coefficient": -0.5 if mode == "bicubic" else None,
            "lanczos_lobes": 3 if mode == "lanczos3" else None,
            "normalization": "per_output_axis_sum_before_index_clamping",
        },
        "border": "edge_clamp_each_tap_keep_all_weights",
        "axis_pass_order": ["x", "y"],
        "precision": {
            "coordinates": "float64",
            "weights": "float64",
            "accumulator": "float64",
            "intermediate": "float64",
            "output_narrowing": "once_after_both_axes",
            "tap_sum_order": "ascending_unclamped_source_index",
        },
        "backend": "numpy_cpu",
        "versions": {
            "repixel": __version__,
            "python": platform.python_version(),
            "numpy": np.__version__,
        },
        "limits": {
            "max_output_pixels": MAX_OUTPUT_PIXELS,
            "max_output_side": MAX_OUTPUT_SIDE,
            "work_chunk_pixels": _CHUNK_PIXELS,
        },
    }


def _kernel(distance, mode):
    distance = np.abs(distance)
    if mode == "bilinear":
        return np.maximum(1.0 - distance, 0.0)
    if mode == "bicubic":
        # Independently written Keys polynomial, a = -1/2; not a library wrapper.
        inner = (1.5 * distance - 2.5) * distance * distance + 1.0
        outer = ((-0.5 * distance + 2.5) * distance - 4.0) * distance + 2.0
        return np.where(distance < 1.0, inner, np.where(distance < 2.0, outer, 0.0))
    return np.where(distance < 3.0, np.sinc(distance) * np.sinc(distance / 3.0), 0.0)


def _axis_table(length, scale, mode):
    radius = _RADII[mode]
    coordinates = (np.arange(length * scale, dtype=np.float64) + 0.5) / scale - 0.5
    offsets = np.arange(1 - radius, radius + 1, dtype=np.int64)
    indices = np.floor(coordinates).astype(np.int64)[:, None] + offsets
    weights = _kernel(coordinates[:, None] - indices, mode)
    weights /= weights.sum(axis=1, keepdims=True, dtype=np.float64)
    # Clamp tap indices only. Clamping the coordinate first changes negative-lobe borders.
    np.clip(indices, 0, length - 1, out=indices)
    return indices, weights


def upscale(image, *, scale, mode="bicubic"):
    """Upscale one linear-SDR RGB image by native integer 2x or native integer 4x.

    ``image`` must be an ordinary NumPy ndarray with shape [3, H, W], positive
    dimensions, little-endian float32 dtype, and finite samples in [0, 1].
    Strided and read-only arrays are accepted without modification. Returns new
    C-contiguous little-endian float32 [3, scale*H, scale*W] storage. Predictions
    remain unclipped, including negative/above-one bicubic or Lanczos overshoot.

    Modes: ``bilinear``, Keys ``bicubic`` (a=-0.5), and normalized ``lanczos3``.
    All use half-pixel centers, edge-clamped taps and separable x-then-y passes.
    Weights, sums and the intermediate are float64; narrowing occurs once.
    Native 4x computes the direct 4x geometry, never a cascade of 2x operations.

    Output is limited to MAX_OUTPUT_PIXELS spatial pixels and MAX_OUTPUT_SIDE
    per side, checked before scanning input or allocating working arrays. The
    full intermediate has 3*H*(scale*W) float64 elements; temporary strips have
    at most 3*_CHUNK_PIXELS elements. There is no global cache or worker thread.
    Invalid types raise TypeError; invalid settings, pixels, or extents raise
    ValueError. No input conversion or color guessing is performed.
    """
    scale, mode = _settings(scale, mode)
    if type(image) is not np.ndarray:
        raise TypeError("image must be an ordinary NumPy ndarray (CHW float32 RGB)")
    if image.dtype != np.dtype("<f4"):
        raise TypeError("image must have little-endian float32 dtype; no implicit conversion")
    if image.ndim != 3 or image.shape[0] != 3:
        raise ValueError("image must have CHW shape [3, H, W]")
    height, width = image.shape[1:]
    if height < 1 or width < 1:
        raise ValueError("image spatial dimensions must be positive")
    output_height, output_width = scale * height, scale * width
    if (
        max(output_height, output_width) > MAX_OUTPUT_SIDE
        or output_height * output_width > MAX_OUTPUT_PIXELS
    ):
        raise ValueError("requested output exceeds the interpolation size limit")
    if not np.isfinite(image).all():
        raise ValueError("image must contain only finite linear SDR values")
    if np.any(image < 0) or np.any(image > 1):
        raise ValueError("image linear SDR values must lie in [0, 1]; no clipping is applied")

    x_indices, x_weights = _axis_table(width, scale, mode)
    y_indices, y_weights = _axis_table(height, scale, mode)
    rows_per_chunk = max(1, _CHUNK_PIXELS // output_width)
    horizontal = np.zeros((3, height, output_width), dtype=np.float64)
    for start in range(0, height, rows_per_chunk):
        stop = min(height, start + rows_per_chunk)
        source = image[:, start:stop, :]
        target = horizontal[:, start:stop, :]
        for tap in range(x_indices.shape[1]):
            values = np.take(source, x_indices[:, tap], axis=2)
            target += np.multiply(values, x_weights[:, tap], dtype=np.float64)

    output = np.empty((3, output_height, output_width), dtype="<f4")
    for start in range(0, output_height, rows_per_chunk):
        stop = min(output_height, start + rows_per_chunk)
        target = np.zeros((3, stop - start, output_width), dtype=np.float64)
        for tap in range(y_indices.shape[1]):
            values = np.take(horizontal, y_indices[start:stop, tap], axis=1)
            values *= y_weights[start:stop, tap][None, :, None]
            target += values
        output[:, start:stop, :] = target
    return output
