"""Deterministic original-data pairs for the selected linear SDR protocol.

The caller supplies linear-light sRGB/D65 RGB, not encoded sRGB values. A raw
array cannot identify its own color encoding: source/color/license validation
belongs to the sample manifest. This module never decodes, clips, adds noise,
or applies an additional blur. A different acquisition model needs a distinct,
reviewed protocol rather than an option that silently changes this one.
"""

from __future__ import annotations

import numpy as np

PROTOCOL_ID = "ReplicateResidual-SDR-v1"
COLOR_PROFILE = "linear_srgb_d65_sdr_v1"
METHOD = "exact_box_mean_v1"


def _integer(value, name: str) -> int:
    """Accept Python/NumPy integers without silently rounding or accepting bool."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise TypeError(f"{name} must be an integer (not bool)")
    return int(value)


def make_pair(hr, *, scale, source_id, seed, crop_origin=(0, 0)):
    """Return ``(lr, cropped_hr, degradation_metadata)`` under the frozen contract.

    ``hr`` must be an ordinary NumPy CHW array of little-endian float32 with
    three RGB channels and finite values in [0, 1]. Strided/read-only arrays are
    supported; returned arrays are independent, C-contiguous float32 storage.
    ``scale`` is exactly integer 2 or 4. Only bottom/right remainders are
    removed, leaving ``scale * floor(size / scale)`` in each dimension.

    ``crop_origin=(y, x)`` records the supplied HR patch's origin within its
    original source, in HR pixels. It does not index/slice ``hr`` again. Both
    coordinates must be nonnegative multiples of ``scale`` so the corresponding
    LR origin is exactly ``(y / scale, x / scale)``. ``original_hr_size`` records
    the supplied patch's size before the bottom/right trim, not an unknown
    parent image's size. Callers that take a patch must keep its parent
    ``source_id`` and record the earlier crop in their sample lineage.

    ``seed`` is required integer provenance. This protocol uses no randomness;
    changing only the seed changes metadata, not pixels, and consumes no RNG
    state. All means accumulate float64 from the returned float32 HR target,
    then narrow once to float32. No manifest or optional ML module is imported.

    Raises TypeError for invalid types and ValueError for invalid values,
    geometry, or sampling phase. Validation includes pixels later discarded.
    """
    scale = _integer(scale, "scale")
    if scale not in (2, 4):
        raise ValueError("scale must be exactly 2 or 4")
    seed = _integer(seed, "seed")
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source_id must be a nonempty source identity string")
    if not isinstance(crop_origin, (tuple, list)) or len(crop_origin) != 2:
        raise TypeError("crop_origin must be a (y, x) tuple or list in HR pixels")
    origin = tuple(_integer(value, "crop_origin coordinate") for value in crop_origin)
    if any(value < 0 or value % scale for value in origin):
        raise ValueError("crop_origin coordinates must be nonnegative multiples of scale")
    if type(hr) is not np.ndarray:
        raise TypeError("hr must be an ordinary NumPy ndarray (CHW float32 RGB)")
    if hr.dtype != np.dtype("<f4"):
        raise TypeError("hr must have little-endian float32 dtype; no implicit conversion")
    if hr.ndim != 3 or hr.shape[0] != 3:
        raise ValueError("hr must have CHW shape [3, H, W]")
    height, width = hr.shape[1:]
    retained_height = height - height % scale
    retained_width = width - width % scale
    if retained_height == 0 or retained_width == 0:
        raise ValueError("hr must retain at least one complete scale-by-scale block")
    if not np.isfinite(hr).all():
        raise ValueError("hr must contain only finite linear SDR values")
    if np.any(hr < 0) or np.any(hr > 1):
        raise ValueError("hr linear SDR values must lie in [0, 1]; no clipping is applied")

    # Copy even an already divisible source so neither output aliases the input.
    cropped_hr = np.array(
        hr[:, :retained_height, :retained_width], dtype="<f4", order="C", copy=True
    )
    lr_height, lr_width = retained_height // scale, retained_width // scale
    blocks = cropped_hr.reshape(3, lr_height, scale, lr_width, scale)
    lr = blocks.mean(axis=(2, 4), dtype=np.float64).astype("<f4", order="C")
    metadata = {
        "method": METHOD,
        "protocol_id": PROTOCOL_ID,
        "color_profile": COLOR_PROFILE,
        "exposure": 1.0,
        "source_id": source_id,
        "seed": seed,
        "scale": scale,
        "original_hr_size": [height, width],
        "retained_hr_size": [retained_height, retained_width],
        "lr_size": [lr_height, lr_width],
        "crop_origin": list(origin),
        "crop_origin_units": "hr_pixels_yx",
        "lr_crop_origin": [value // scale for value in origin],
        "discarded_bottom": height - retained_height,
        "discarded_right": width - retained_width,
        "parameters": {
            "kernel": "box",
            "kernel_size": [scale, scale],
            "stride": [scale, scale],
            "accumulation_dtype": "float64",
            "output_dtype": "float32",
            "blur": None,
            "noise": None,
        },
    }
    return lr, cropped_hr, metadata
