"""Bounded NumPy sampling for the accepted temporal coordinate contract.

Arrays are unbatched C,H,W; extents are (width, height), vectors are (x, y),
and integer array coordinates identify pixel centers. Motion always means
``backward_uv = previous_unjittered_uv - current_unjittered_uv``. Neither
frame duration nor a second jitter correction belongs in output-history
sampling. Forward flow needs inversion/visibility handling elsewhere.

Current color uses replicated bilinear borders. History never clamps, wraps,
snaps coordinates, or renormalizes partial support: every positive-weight tap
must exist and have a valid, finite color and an age in 1..8. Depth/identity
acceptance is deliberately left to the caller, using the individual taps.
The reference is capped at 1,048,576 pixels and 16,384 pixels per side on each
plane. It is a CPU correctness primitive, not a throughput implementation.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

import numpy as np

MAX_PIXELS = 1_048_576
MAX_SIDE = 16_384
MAX_HISTORY_AGE = 8

_AUXILIARY = {
    "backward_uv": (2, np.float32),
    "z_current_m": (1, np.float32),
    "z_pred_prev_m": (1, np.float32),
    "surface_id": (1, np.int64),
    "geometry_valid": (1, np.bool_),
    "correspondence_valid": (1, np.bool_),
    "photometric_compatible": (1, np.bool_),
    "reactive": (1, np.bool_),
    "visible_previous": (1, np.bool_),
    "disocclusion": (1, np.bool_),
}


class _HistoryLike(Protocol):
    """Structural view of A051 HistoryState; this module owns no history state."""

    color: np.ndarray
    valid: np.ndarray
    age: np.ndarray
    depth: np.ndarray
    surface_id: np.ndarray
    output_extent: tuple[int, int]


@dataclass(frozen=True)
class HistoryWarp:
    """Gathered history and support diagnostics, before depth/ID rejection.

    ``color`` is float32 [3,H,W]; ``support_valid`` and ``min_age`` are
    bool/uint8 [1,H,W]. Every tap array is [4,1,H,W], ordered top-left,
    top-right, bottom-left, bottom-right. ``tap_weights`` is float64.
    ``tap_active`` is the authoritative positive-factor footprint, evaluated
    before multiplying the x/y weights (their product can underflow).
    ``tap_in_bounds`` records only active taps actually available to read.
    ``tap_valid`` is the stored validity bit; ``tap_finite`` means finite RGB.

    Depths are never interpolated. ``tap_depth_valid`` means finite positive
    axial depth; ``tap_depth`` stores that depth or finite zero. Surface ID
    zero is valid. Missing/unread ID slots contain -1; other unread tap slots
    contain zero/False. Invalid output color and minimum age contain zero.
    Such sentinels never imply validity. ``support_valid`` does not accept
    depth or surface identity: A054 must inspect every ``tap_active`` tap.
    Returned arrays are newly allocated and do not alias history storage.
    """

    color: np.ndarray
    support_valid: np.ndarray
    min_age: np.ndarray
    tap_weights: np.ndarray
    tap_active: np.ndarray
    tap_in_bounds: np.ndarray
    tap_valid: np.ndarray
    tap_finite: np.ndarray
    tap_depth: np.ndarray
    tap_depth_valid: np.ndarray
    tap_surface_id: np.ndarray
    tap_age: np.ndarray
    reason_masks: dict[str, np.ndarray]


def _extent(value, name):
    if (
        not isinstance(value, (list, tuple, np.ndarray))
        or (isinstance(value, np.ndarray) and value.ndim != 1)
        or len(value) != 2
    ):
        raise ValueError(f"{name} must be (width, height)")
    result = []
    for item in value:
        if isinstance(item, (bool, np.bool_)) or not isinstance(item, (int, np.integer)):
            raise ValueError(f"{name} dimensions must be integers")
        if not 1 <= item <= MAX_SIDE:
            raise ValueError(f"{name} dimensions must be in 1..{MAX_SIDE}")
        result.append(int(item))
    if result[0] * result[1] > MAX_PIXELS:
        raise ValueError(f"{name} exceeds the {MAX_PIXELS} pixel budget")
    return tuple(result)


def _jitter(value, name):
    if (
        not isinstance(value, (list, tuple, np.ndarray))
        or (isinstance(value, np.ndarray) and value.ndim != 1)
        or len(value) != 2
    ):
        raise ValueError(f"{name} must be (x, y)")
    result = []
    for item in value:
        if isinstance(item, (bool, np.bool_)) or not isinstance(
            item, (int, float, np.integer, np.floating)
        ):
            raise ValueError(f"{name} must contain finite numbers")
        try:
            item = float(item)
        except OverflowError as exc:
            raise ValueError(f"{name} must contain bounded finite numbers") from exc
        if not np.isfinite(item) or not -0.5 <= item < 0.5:
            raise ValueError(f"{name} must be finite and in [-0.5, 0.5)")
        result.append(float(item))
    return tuple(result)


def _array(value, name, channels, *, dtype=None, extent=None):
    if not isinstance(value, np.ndarray) or value.ndim != 3 or value.shape[0] != channels:
        raise ValueError(f"{name} must be an unbatched [{channels},H,W] NumPy array")
    actual = _extent((value.shape[2], value.shape[1]), name)
    if extent is not None and actual != extent:
        raise ValueError(f"{name} shape does not match the declared extent")
    if dtype is not None and value.dtype != np.dtype(dtype):
        raise ValueError(f"{name} must have dtype {np.dtype(dtype)}")
    if dtype is None and value.dtype not in (np.dtype(np.float32), np.dtype(np.float64)):
        raise ValueError(f"{name} must have dtype float32 or float64")
    return value


def _coordinates(value):
    value = _array(value, "coordinates", 2)
    if not np.isfinite(value).all():
        raise ValueError("current coordinates must be finite")
    return value.astype(np.float64, copy=False)


def _grid(extent):
    width, height = extent
    return np.meshgrid(np.arange(width, dtype=np.float64), np.arange(height, dtype=np.float64))


def current_coordinates(render_extent, output_extent, jitter_xy):
    """Return float64 [2,OH,OW] raw coordinates ``R*(p+.5)/O-J-.5``.

    Jitter is a sample offset in raw-pixel units, x right/y down. This helper
    performs no sampling and no border extension. It permits non-native
    ratios for numerical diagnostics; frame compatibility/scale policy is
    the state manager's responsibility.
    """
    render = _extent(render_extent, "render_extent")
    output = _extent(output_extent, "output_extent")
    jitter = _jitter(jitter_xy, "jitter_xy")
    grid = _grid(output)
    return np.stack([(grid[i] + 0.5) * (render[i] / output[i]) - jitter[i] - 0.5 for i in range(2)])


def reconstruct_current(current_chw, coordinates):
    """Bilinearly sample finite float32 RGB with replicated current borders.

    This numerical helper does not clip RGB. FrameRecord/profile/range
    validation belongs to A051. All coordinates must be finite. Source and
    output arrays are independent even for identity/singleton lookups.
    """
    current = _array(current_chw, "current_chw", 3, dtype=np.float32)
    coords = _coordinates(coordinates)
    if not np.isfinite(current).all():
        raise ValueError("current_chw must be finite")
    height, width = current.shape[1:]
    # Clamping before integer conversion is exactly replicated extension and
    # also avoids converting arbitrarily large finite coordinates to integers.
    x, y = np.clip(coords[0], 0, width - 1), np.clip(coords[1], 0, height - 1)
    x0, y0 = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    x1, y1 = np.minimum(x0 + 1, width - 1), np.minimum(y0 + 1, height - 1)
    tx, ty = x - x0, y - y0
    top = current[:, y0, x0].astype(np.float64) * (1 - tx) + current[:, y0, x1] * tx
    bottom = current[:, y1, x0].astype(np.float64) * (1 - tx) + current[:, y1, x1] * tx
    return np.ascontiguousarray(top * (1 - ty) + bottom * ty, dtype=np.float32)


def select_current_auxiliary(frame, coordinates):
    """Select all present auxiliary fields from the same nearest raw owner.

    ``owner_xy = clamp(floor(q+.5), 0, R-1)``; ties choose the larger index.
    The return value is a dictionary with int64 [2,OH,OW] ``owner_xy`` and
    the original auxiliary names/dtypes. Absent fields stay absent and explicit
    None remains None, matching A051's missing-buffer contract for spatial
    fallback. Present malformed arrays raise ValueError; nonfinite motion/depth
    values are preserved for per-pixel rejection.
    """
    if not isinstance(frame, Mapping) or "render_extent" not in frame:
        raise ValueError("frame must be a mapping with render_extent")
    render = _extent(frame["render_extent"], "render_extent")
    coords = _coordinates(coordinates)
    if "output_extent" in frame:
        output = _extent(frame["output_extent"], "output_extent")
        if coords.shape[1:] != (output[1], output[0]):
            raise ValueError("coordinates do not match frame output_extent")
    owner = np.stack(
        [np.floor(np.clip(coords[i], 0, render[i] - 1) + 0.5) for i in range(2)]
    ).astype(np.int64)
    result = {"owner_xy": owner}
    for key, (channels, dtype) in _AUXILIARY.items():
        if key in frame:
            if frame[key] is None:
                result[key] = None
                continue
            source = _array(frame[key], key, channels, dtype=dtype, extent=render)
            result[key] = source[:, owner[1], owner[0]].copy()
    return result


def _history_arrays(history):
    if history is None:
        raise ValueError("history must be a HistoryState-like object")
    names = ("color", "valid", "age", "depth", "surface_id", "output_extent")
    if any(not hasattr(history, name) for name in names):
        raise ValueError("history is missing required HistoryState attributes")
    extent = _extent(history.output_extent, "history.output_extent")
    for name, channels, dtype in (
        ("color", 3, np.float32),
        ("valid", 1, np.bool_),
        ("age", 1, np.uint8),
        ("depth", 1, np.float32),
        ("surface_id", 1, np.int64),
    ):
        _array(getattr(history, name), f"history.{name}", channels, dtype=dtype, extent=extent)
    return extent


def reproject_history(history: _HistoryLike, backward_uv_output, output_extent):
    """Gather output-grid history using backward jitter-free normalized UV.

    ``q = O_previous*((p+.5)/O_current + backward_uv_output)-.5``.
    Algebraically combining the extent ratio preserves exact identity
    coordinates on equal grids, including odd sizes. No epsilon expands
    support and no nonzero vector is snapped. Quantization of stored float32
    vectors can therefore reject a boundary whose ideal motion was exact.

    The caller checks history/frame compatibility before calling and applies
    current-owner masks, all-tap depth and identity rejection afterwards.
    Different extents are mathematically supported here only for diagnostics;
    the baseline state manager resets across resolution changes.
    """
    previous = _history_arrays(history)
    output = _extent(output_extent, "output_extent")
    motion = _array(backward_uv_output, "backward_uv_output", 2, extent=output)
    height, width = output[1], output[0]
    grid = _grid(output)
    motion_finite = np.isfinite(motion).all(axis=0)
    with np.errstate(over="ignore", invalid="ignore"):
        coordinates = np.stack(
            [
                (grid[i] + 0.5) * (previous[i] / output[i])
                - 0.5
                + previous[i] * motion[i].astype(np.float64)
                for i in range(2)
            ]
        )
    coordinate_finite = np.isfinite(coordinates).all(axis=0)
    usable_coordinates = motion_finite & coordinate_finite
    safe = np.where(usable_coordinates[None], coordinates, 0.0)
    lower = np.floor(safe)
    fraction = safe - lower
    # An explicit hull test rejects even a subnormal excursion whose
    # subtraction from the lower integer could round a tiny weight to zero.
    inside_hull = usable_coordinates & (
        (coordinates[0] >= 0)
        & (coordinates[0] <= previous[0] - 1)
        & (coordinates[1] >= 0)
        & (coordinates[1] <= previous[1] - 1)
    )
    shape = (4, 1, height, width)
    weights = np.zeros(shape, dtype=np.float64)
    active = np.zeros(shape, dtype=bool)
    in_bounds = np.zeros(shape, dtype=bool)
    valid = np.zeros(shape, dtype=bool)
    finite = np.zeros(shape, dtype=bool)
    depth = np.zeros(shape, dtype=np.float32)
    depth_valid = np.zeros(shape, dtype=bool)
    surface_id = np.full(shape, -1, dtype=np.int64)
    age = np.zeros(shape, dtype=np.uint8)
    accumulated = np.zeros((3, height, width), dtype=np.float64)
    for tap, (dx, dy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        wx = fraction[0] if dx else 1 - fraction[0]
        wy = fraction[1] if dy else 1 - fraction[1]
        weights[tap, 0] = np.where(usable_coordinates, wx * wy, 0)
        active[tap, 0] = usable_coordinates & (wx > 0) & (wy > 0)
        x, y = lower[0] + dx, lower[1] + dy
        available = active[tap, 0] & (x >= 0) & (x < previous[0]) & (y >= 0) & (y < previous[1])
        in_bounds[tap, 0] = available
        # Only positive, in-bounds taps are converted to indices or read.
        # Neither huge finite motion nor invalid/zero-weight neighbors can
        # trigger an out-of-range gather followed by masking.
        xi, yi = x[available].astype(np.int64), y[available].astype(np.int64)
        samples = history.color[:, yi, xi]
        color_ok = np.isfinite(samples).all(axis=0)
        valid[tap, 0, available] = history.valid[0, yi, xi]
        finite[tap, 0, available] = color_ok
        age[tap, 0, available] = history.age[0, yi, xi]
        old_depth = history.depth[0, yi, xi]
        depth_ok = np.isfinite(old_depth) & (old_depth > 0)
        depth_valid[tap, 0, available] = depth_ok
        depth[tap, 0, available] = np.where(depth_ok, old_depth, 0)
        surface_id[tap, 0, available] = history.surface_id[0, yi, xi]
        # Sanitize before multiplication; zero times NaN is still NaN.
        clean_samples = np.where(color_ok[None], samples, 0).astype(np.float64)
        accumulated[:, available] += clean_samples * weights[tap, 0, available]
    age_ok = (age >= 1) & (age <= MAX_HISTORY_AGE)
    support = inside_hull[None] & np.all(~active | (in_bounds & valid & finite & age_ok), axis=0)
    min_age = np.min(np.where(active, age, MAX_HISTORY_AGE + 1), axis=0)
    min_age = np.where(support, min_age, 0).astype(np.uint8)
    color = np.where(support, accumulated, 0).astype(np.float32)
    reason_masks = {
        "nonfinite_motion": ~motion_finite[None],
        "nonfinite_coordinates": (motion_finite & ~coordinate_finite)[None],
        "out_of_bounds": (usable_coordinates & ~inside_hull)[None]
        | np.any(active & ~in_bounds, axis=0),
        "invalid_history": np.any(active & in_bounds & ~valid, axis=0),
        "nonfinite_history_color": np.any(active & in_bounds & ~finite, axis=0),
        "invalid_history_age": np.any(active & in_bounds & ~age_ok, axis=0),
    }
    return HistoryWarp(
        color=color,
        support_valid=support,
        min_age=min_age,
        tap_weights=weights,
        tap_active=active,
        tap_in_bounds=in_bounds,
        tap_valid=valid,
        tap_finite=finite,
        tap_depth=depth,
        tap_depth_valid=depth_valid,
        tap_surface_id=surface_id,
        tap_age=age,
        reason_masks=reason_masks,
    )


def backward_pixel_motion_to_uv(backward_pixels, producer_extent):
    """Normalize jitter-free backward pixel displacement by declared units.

    The producer extent defines pixel units and need not equal the array's
    storage extent (for example output-pixel vectors stored on a raw grid).
    This does not convert raw endpoint differences across changing extents.
    The float64 result preserves calculation precision; FrameRecord storage
    may narrow it explicitly to float32. Nonfinite vectors remain invalid.
    """
    pixels = _array(backward_pixels, "backward_pixels", 2)
    extent = _extent(producer_extent, "producer_extent")
    return pixels.astype(np.float64) / np.asarray(extent)[:, None, None]


def observed_backward_flow_to_uv(
    observed_backward_pixels, render_extent, jitter_xy, previous_jitter_xy
):
    """Convert equal-extent raw backward flow to jitter-free UV (float64).

    ``d = (observed_backward_pixels - J_current + J_previous) / R``.
    Observed flow must be defined on the current raw grid. Changing extent
    requires separately normalized endpoints, not this equal-extent adapter.
    """
    extent = _extent(render_extent, "render_extent")
    flow = _array(observed_backward_pixels, "observed_backward_pixels", 2, extent=extent)
    current_jitter = np.asarray(_jitter(jitter_xy, "jitter_xy"))[:, None, None]
    previous_jitter = np.asarray(_jitter(previous_jitter_xy, "previous_jitter_xy"))[:, None, None]
    with np.errstate(over="ignore", invalid="ignore"):
        displacement = flow.astype(np.float64) - current_jitter + previous_jitter
    return displacement / np.asarray(extent)[:, None, None]


def raw_previous_coordinates(
    backward_uv, render_extent, previous_render_extent, jitter_xy, previous_jitter_xy
):
    """Return float64 raw-previous coordinates for a diagnostic lookup.

    ``R_previous*((p+.5+J_current)/R_current+d)-J_previous-.5``.
    This path includes both jitters because raw images are jittered, unlike
    accumulated output history. Nonfinite input produces nonfinite coordinates
    which a sampler must reject; this helper never clamps or samples them.
    """
    current = _extent(render_extent, "render_extent")
    previous = _extent(previous_render_extent, "previous_render_extent")
    motion = _array(backward_uv, "backward_uv", 2, extent=current)
    current_jitter = _jitter(jitter_xy, "jitter_xy")
    previous_jitter = _jitter(previous_jitter_xy, "previous_jitter_xy")
    grid = _grid(current)
    with np.errstate(over="ignore", invalid="ignore"):
        return np.stack(
            [
                (grid[i] + 0.5) * (previous[i] / current[i])
                - 0.5
                + current_jitter[i] * (previous[i] / current[i])
                - previous_jitter[i]
                + previous[i] * motion[i].astype(np.float64)
                for i in range(2)
            ]
        )
