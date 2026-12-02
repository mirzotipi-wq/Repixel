"""Owned CPU temporal history and the in-memory FrameRecord-v1 boundary.

Frames use CHW float32 linear-SDR RGB, (width, height) extents, (x, y)
jitter, and backward jitter-free normalized UV. This is numerical validation,
not a replacement for manifest/provenance validation. Missing correspondence
fields remain missing: downstream rejection must choose spatial fallback.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import math
from types import MappingProxyType

import numpy as np


FRAME_SCHEMA = "FrameRecord-v1"
TEMPORAL_PROTOCOL = "SyntheticTemporal-LinearSDR-v1"
COLOR_PROFILE = "linear_srgb_d65_sdr_v1"
HISTORY_FORMAT = "TemporalHistory-v1"
MAX_HISTORY_AGE = 8
MAX_SIDE = 16_384
MAX_PIXELS = 1_048_576
_MASKS = (
    "geometry_valid",
    "correspondence_valid",
    "photometric_compatible",
    "reactive",
    "visible_previous",
    "disocclusion",
)


def _integer(value, name, low=0, high=2**63 - 1):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer")
    if not low <= value <= high:
        raise ValueError(f"{name} must be in [{low}, {high}]")
    return int(value)


def _number(value, name):
    if isinstance(value, (bool, np.bool_)) or not isinstance(
        value, (int, float, np.integer, np.floating)
    ):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


def _text(value, name):
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > 256
        or any(ord(char) < 32 for char in value)
    ):
        raise ValueError(f"{name} must be a clean nonempty string")
    return value


def _required(value, keys, name):
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be a mapping")
    missing = set(keys) - set(value)
    if missing:
        raise ValueError(f"{name} missing fields: {sorted(missing)}")


def _pair(value, name, *, extent=False):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{name} must have two integer components")
    result = tuple(
        _integer(v, name, 1 if extent else 0, MAX_SIDE if extent else 2**31 - 1) for v in value
    )
    if extent and result[0] * result[1] > MAX_PIXELS:
        raise ValueError(f"{name} exceeds the {MAX_PIXELS}-pixel CPU plane budget")
    return result


def _owned(array):
    """A C-order snapshot backed by immutable bytes, with no caller alias."""
    return np.frombuffer(array.tobytes(order="C"), dtype=array.dtype).reshape(array.shape)


def _freeze(value):
    if isinstance(value, np.ndarray):
        return _owned(value)
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, (str, int, float, bool, type(None), np.generic)):
        return value
    raise ValueError("frame metadata must contain arrays or JSON-like values")


def _array(value, name, shape, dtype):
    if not isinstance(value, np.ndarray) or value.dtype != np.dtype(dtype):
        raise ValueError(f"{name} must be a {np.dtype(dtype)} NumPy array")
    if value.shape != shape:
        raise ValueError(f"{name} must have shape {shape}")
    return value


def _projection(value):
    _required(
        value,
        (
            "type",
            "near_m",
            "far_m",
            "infinite_far",
            "meters_per_unit",
            "forward_axis_sign",
            "ndc_interval",
            "viewport_depth",
            "reversed",
        ),
        "projection",
    )

    def finite_metadata(item):
        if isinstance(item, Mapping):
            if any(not isinstance(key, str) for key in item):
                raise ValueError("projection metadata keys must be strings")
            return MappingProxyType({key: finite_metadata(child) for key, child in item.items()})
        if isinstance(item, (tuple, list)):
            return tuple(finite_metadata(child) for child in item)
        if isinstance(item, (float, np.floating)):
            return _number(item, "projection metadata")
        if isinstance(item, (bool, np.bool_)):
            return bool(item)
        if isinstance(item, (int, np.integer)):
            return int(item)
        if isinstance(item, str) or item is None:
            return item
        raise ValueError("projection metadata must contain finite JSON-like values, not arrays")

    # Normalize optional nested identity before comparisons. NumPy arrays are
    # not projection declarations: their equality has ambiguous truth values.
    value = finite_metadata(value)
    if value["type"] not in ("orthographic", "perspective"):
        raise ValueError("projection.type is unsupported")
    near = _number(value["near_m"], "projection.near_m")
    if near <= 0 or _number(value["meters_per_unit"], "projection.meters_per_unit") <= 0:
        raise ValueError("projection near depth and units must be positive")
    if type(value["infinite_far"]) is not bool or type(value["reversed"]) is not bool:
        raise ValueError("projection infinite_far and reversed must be booleans")
    if value["infinite_far"]:
        if value["type"] != "perspective" or value["far_m"] is not None:
            raise ValueError("infinite far requires perspective and null far_m")
    elif _number(value["far_m"], "projection.far_m") <= near:
        raise ValueError("projection far_m must exceed near_m")
    if _integer(value["forward_axis_sign"], "projection.forward_axis_sign", -1, 1) == 0:
        raise ValueError("projection forward_axis_sign must be -1 or 1")
    if value["ndc_interval"] not in ("zero_to_one", "negative_one_to_one"):
        raise ValueError("projection.ndc_interval is unsupported")
    endpoints = value["viewport_depth"]
    if not isinstance(endpoints, (tuple, list)) or len(endpoints) != 2:
        raise ValueError("projection.viewport_depth requires two endpoints")
    a, b = (_number(v, "projection.viewport_depth") for v in endpoints)
    if a == b:
        raise ValueError("projection.viewport_depth must be invertible")

    return value


def _metadata(frame, *, supported):
    _required(
        frame,
        (
            "frame_schema_id",
            "sequence_id",
            "frame_id",
            "timestamp",
            "protocol_id",
            "color_profile",
            "exposure",
            "render_extent",
            "output_extent",
            "viewport",
            "projection",
            "scale",
            "jitter_xy",
            "reset_reason",
        ),
        "frame",
    )
    if frame["frame_schema_id"] != FRAME_SCHEMA:
        raise ValueError("frame_schema_id must be FrameRecord-v1")
    for key in ("sequence_id", "protocol_id", "color_profile"):
        _text(frame[key], key)
    _integer(frame["frame_id"], "frame_id")
    if _number(frame["timestamp"], "timestamp") < 0:
        raise ValueError("timestamp must be nonnegative")
    exposure = _number(frame["exposure"], "exposure")
    if exposure <= 0:
        raise ValueError("exposure must be positive")
    if supported and (
        frame["protocol_id"] != TEMPORAL_PROTOCOL
        or frame["color_profile"] != COLOR_PROFILE
        or exposure != 1.0
    ):
        raise ValueError(
            "requires SyntheticTemporal-LinearSDR-v1, linear SDR profile and exposure1"
        )
    render = _pair(frame["render_extent"], "render_extent", extent=True)
    output = _pair(frame["output_extent"], "output_extent", extent=True)
    scale = _integer(frame["scale"], "scale", 2, 4)
    if scale not in (2, 4) or output != tuple(v * scale for v in render):
        raise ValueError("output_extent must be exactly native 2x or 4x render_extent")
    _required(frame["viewport"], ("origin", "size"), "viewport")
    origin = _pair(frame["viewport"]["origin"], "viewport.origin")
    if _pair(frame["viewport"]["size"], "viewport.size", extent=True) != output:
        raise ValueError("viewport.size must equal output_extent")
    jitter = frame["jitter_xy"]
    if not isinstance(jitter, (tuple, list)) or len(jitter) != 2:
        raise ValueError("jitter_xy requires two raw-pixel components")
    if any(not -0.5 <= _number(v, "jitter_xy") < 0.5 for v in jitter):
        raise ValueError("jitter_xy must lie in [-0.5, 0.5)")
    if frame["reset_reason"] is not None:
        _text(frame["reset_reason"], "reset_reason")
    projection = _projection(frame["projection"])
    return {
        "render_extent": render,
        "output_extent": output,
        "scale": scale,
        "viewport": _freeze({"origin": origin, "size": output}),
        "projection": projection,
    }


def validate_frame(frame):
    """Return an owned, read-only mapping; reject malformed current RGB/metadata.

    Optional ``hr`` is a finite SDR reference. Optional correspondence arrays
    have strict shapes/dtypes, but may contain invalid numerical values for
    per-pixel downstream rejection. Missing/None auxiliary data is preserved;
    it must never be inferred to mean valid zero motion. No transforms are
    required when explicit correspondence data is supplied.
    """
    meta = _metadata(frame, supported=True)
    width, height = meta["render_extent"]
    output_width, output_height = meta["output_extent"]
    _required(frame, ("lr",), "frame")
    for key, shape in (("lr", (3, height, width)), ("hr", (3, output_height, output_width))):
        if key not in frame:
            continue
        value = _array(frame[key], key, shape, np.float32)
        if not np.isfinite(value).all() or np.any((value < 0) | (value > 1)):
            raise ValueError(f"{key} must contain finite linear SDR values in [0, 1]")
    shapes = {"backward_uv": (2, height, width), "surface_id": (1, height, width)}
    shapes.update({key: (1, height, width) for key in (*_MASKS, "z_current_m", "z_pred_prev_m")})
    for key, shape in shapes.items():
        if key in frame and frame[key] is not None:
            dtype = np.bool_ if key in _MASKS else np.int64 if key == "surface_id" else np.float32
            _array(frame[key], key, shape, dtype)
    result = dict(frame)
    result.update(meta)
    return _freeze(result)


@dataclass(frozen=True, eq=False)
class HistoryState:
    """An isolated output-grid snapshot. Invalid geometry uses 0/-1/0 sentinels.

    ``color`` is finite float32 and is never clamped to SDR. ``valid`` means a
    geometry-bearing sample can be considered for reuse; it does not replace
    correspondence/depth rejection. ``age`` is uint8, 1..8 where valid and 0
    elsewhere. Arrays and nested metadata cannot be mutated in place.
    """

    color: np.ndarray
    valid: np.ndarray
    age: np.ndarray
    depth: np.ndarray
    surface_id: np.ndarray
    sequence_id: str
    frame_index: int
    protocol_id: str
    color_profile: str
    exposure: float
    render_extent: tuple[int, int]
    output_extent: tuple[int, int]
    viewport: Mapping
    projection: Mapping
    scale: int
    timestamp: float
    history_format: str = HISTORY_FORMAT

    def __post_init__(self):
        meta = _metadata(
            {
                "frame_schema_id": FRAME_SCHEMA,
                "sequence_id": self.sequence_id,
                "frame_id": self.frame_index,
                "timestamp": self.timestamp,
                "protocol_id": self.protocol_id,
                "color_profile": self.color_profile,
                "exposure": self.exposure,
                "render_extent": self.render_extent,
                "output_extent": self.output_extent,
                "viewport": self.viewport,
                "projection": self.projection,
                "scale": self.scale,
                "jitter_xy": (0.0, 0.0),
                "reset_reason": None,
            },
            supported=False,
        )
        _text(self.history_format, "history_format")
        width, height = meta["output_extent"]
        shape = (1, height, width)
        color = _array(self.color, "history.color", (3, height, width), np.float32)
        valid = _array(self.valid, "history.valid", shape, np.bool_)
        depth = _array(self.depth, "history.depth", shape, np.float32)
        surface = _array(self.surface_id, "history.surface_id", shape, np.int64)
        if (
            not isinstance(self.age, np.ndarray)
            or self.age.shape != shape
            or self.age.dtype.kind not in "iu"
        ):
            raise ValueError("history.age must be an integer array of shape [1, OH, OW]")
        if not np.isfinite(color).all():
            raise ValueError("history.color must be finite, including invalid pixels")
        if np.any(valid & (~np.isfinite(depth) | (depth <= 0))) or np.any(valid & (surface < 0)):
            raise ValueError(
                "valid history requires positive finite depth and nonnegative surface_id"
            )
        if np.any(valid & ((self.age < 1) | (self.age > MAX_HISTORY_AGE))):
            raise ValueError("valid history age must be in [1, 8]")
        arrays = {
            "color": color,
            "valid": valid,
            "age": np.where(valid, self.age, 0).astype(np.uint8),
            "depth": np.where(valid, depth, np.float32(0)),
            "surface_id": np.where(valid, surface, np.int64(-1)),
        }
        for key, value in {**meta, **{key: _owned(value) for key, value in arrays.items()}}.items():
            object.__setattr__(self, key, value)

    @property
    def frame_id(self):
        """FrameRecord spelling of the stored frame index."""
        return self.frame_index

    @property
    def metadata(self):
        """Read-only identity mapping for diagnostics (contains no pixel arrays)."""
        return MappingProxyType(
            {
                key: getattr(self, key)
                for key in (
                    "sequence_id",
                    "frame_index",
                    "timestamp",
                    "protocol_id",
                    "color_profile",
                    "exposure",
                    "render_extent",
                    "output_extent",
                    "viewport",
                    "projection",
                    "scale",
                    "history_format",
                )
            }
        )


def history_compatibility(history, frame):
    """List every reset reason, in stable order; an empty list permits consideration.

    This identity check accepts structurally valid unsupported profile/exposure
    declarations so incompatibility can be diagnosed. ``validate_frame`` and
    ``commit_history`` still reject unsupported current-frame conventions.
    Ordinary jitter and continuous motion do not participate in identity.
    """
    meta = _metadata(frame, supported=False)
    reasons = []
    if history is None:
        reasons.append("first_frame")
    elif not isinstance(history, HistoryState):
        reasons.append("invalid_history")
    if frame["reset_reason"] is not None and frame["reset_reason"] not in reasons:
        reasons.append(frame["reset_reason"])
    if not isinstance(history, HistoryState):
        return reasons
    checks = (
        (history.history_format != HISTORY_FORMAT, "history_format_changed"),
        (history.sequence_id != frame["sequence_id"], "sequence_changed"),
        (frame["frame_id"] != history.frame_index + 1, "frame_discontinuity"),
        (frame["timestamp"] <= history.timestamp, "timestamp_discontinuity"),
        (history.render_extent != meta["render_extent"], "render_extent_changed"),
        (history.output_extent != meta["output_extent"], "output_extent_changed"),
        (history.viewport != meta["viewport"], "viewport_changed"),
        (history.scale != meta["scale"], "scale_changed"),
        (history.projection != meta["projection"], "projection_changed"),
        (history.protocol_id != frame["protocol_id"], "protocol_changed"),
        (history.color_profile != frame["color_profile"], "color_profile_changed"),
        (history.exposure != frame["exposure"], "exposure_changed"),
    )
    reasons.extend(reason for condition, reason in checks if condition)
    return reasons


def commit_history(frame, color, valid, age, depth, surface_id):
    """Validate then create a new owned snapshot; never modify a prior state.

    The caller selects current depth/ID on the output grid, without temporal
    averaging. Invalid geometry is sanitized, but nonfinite prediction color
    always fails. Assignment to the caller's previous state occurs only after
    this function returns successfully, making failure atomic.
    """
    checked = validate_frame(frame)
    return HistoryState(
        color=color,
        valid=valid,
        age=age,
        depth=depth,
        surface_id=surface_id,
        sequence_id=checked["sequence_id"],
        frame_index=checked["frame_id"],
        timestamp=checked["timestamp"],
        protocol_id=checked["protocol_id"],
        color_profile=checked["color_profile"],
        exposure=checked["exposure"],
        render_extent=checked["render_extent"],
        output_extent=checked["output_extent"],
        viewport=checked["viewport"],
        projection=checked["projection"],
        scale=checked["scale"],
    )
