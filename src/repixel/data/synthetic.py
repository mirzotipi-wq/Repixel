"""Bounded original NumPy fixtures; no external assets or renderer claims.

Spatial sizes are height/width. Frame extents are width/height and vectors are
x/y, as in the accepted temporal research contract. See datasets/synthetic for
the public spec keys and the distinction between arrays and persisted records.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

import numpy as np

SPATIAL_PROTOCOL = "ReplicateResidual-SDR-v1"
TEMPORAL_PROTOCOL = "SyntheticTemporal-LinearSDR-v1"
COLOR_PROFILE = "linear_srgb_d65_sdr_v1"
GENERATOR_VERSION = "1.0.0"
MAX_SPATIAL_PIXELS = 1_048_576
MAX_SEQUENCE_PIXELS = 1_048_576
MAX_FRAMES = 256
MAX_OBJECTS = 16
_CODE_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def _json_digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def _array_digest(value):
    header = json.dumps(
        {"dtype": value.dtype.str, "shape": list(value.shape)},
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(header + b"\n" + value.tobytes(order="C")).hexdigest()


def _mapping(value, name, allowed):
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be a mapping")
    unknown = set(value) - set(allowed)
    if unknown:
        raise ValueError(f"unknown {name} keys: {sorted(map(str, unknown))}")
    return dict(value)


def _integer(value, name, low, high):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer")
    if not low <= value <= high:
        raise ValueError(f"{name} must be in [{low}, {high}]")
    return int(value)


def _number(value, name, low=-1e6, high=1e6):
    if isinstance(value, (bool, np.bool_)) or not isinstance(
        value, (float, int, np.integer, np.floating)
    ):
        raise ValueError(f"{name} must be a finite number")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be a bounded finite number") from exc
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be finite and in [{low}, {high}]")
    return value


def _vector(value, size, name, low=-1e6, high=1e6):
    if not isinstance(value, (list, tuple)) or len(value) != size:
        raise ValueError(f"{name} must have {size} components")
    return [_number(v, name, low, high) for v in value]


def _rgb(value, name):
    if not isinstance(value, (list, tuple)):
        value = [value] * 3
    return _vector(value, 3, name, 0.0, 1.0)


def _string(value, name):
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > 256
        or any(ord(char) < 32 for char in value)
    ):
        raise ValueError(f"{name} must be a clean nonempty string of at most 256 characters")
    return value


def _common(spec):
    seed = _integer(spec.get("seed", 0), "seed", 0, 2**63 - 1)
    split = spec.get("split", "train")
    if split not in ("train", "validation", "test"):
        raise ValueError("split must be train, validation or test")
    exposure = _number(spec.get("exposure", 1.0), "exposure", 0, 1e6)
    if exposure != 1.0:
        raise ValueError("this linear-SDR fixture protocol requires exposure 1.0")
    if "source_id" in spec:
        _string(spec["source_id"], "source_id")
    return seed, split


def _metadata(spec, seed, split, formula, parameters, arrays, protocol):
    generator = {
        "formula_id": formula,
        "version": GENERATOR_VERSION,
        "code_sha256": _CODE_SHA256,
        "parameters": parameters,
    }
    descriptor = {
        "generator": generator,
        "seed": seed,
        "color_profile": COLOR_PROFILE,
        "exposure": 1.0,
        "content_sha256": {key: _array_digest(value) for key, value in arrays.items()},
    }
    source_id = spec.get("source_id", "synthetic:" + _json_digest(descriptor))
    source_manifest = {
        "schema_version": 1,
        "source_id": source_id,
        "origin": "original_generated",
        "license": "Apache-2.0",
        "attribution": "RePixel original synthetic author",
        "no_external_assets": True,
        **descriptor,
    }
    return {
        "schema_version": 1,
        "source_id": source_id,
        "split": split,
        "seed": seed,
        "protocol_id": protocol,
        "color_profile": COLOR_PROFILE,
        "exposure": 1.0,
        "generator": generator,
        "provenance": {
            key: source_manifest[key]
            for key in ("origin", "license", "attribution", "no_external_assets")
        }
        | {"source_manifest_sha256": _json_digest(source_manifest)},
        "source_manifest": source_manifest,
        "content_sha256": descriptor["content_sha256"],
        "lineage": {"parent_ids": [], "augmentation": {"type": "identity"}},
    }


def generate_spatial(spec):
    """Return ``(hr, metadata)`` for one original CHW little-endian float32 image.

    ``spec`` has family, height, width, seed, parameters, split and optional
    source_id/exposure keys. Defaults: checkerboard, 32x32, seed0, train, E1.
    Accepted families: constant, ramp, edge, impulse, sinusoid, geometric,
    checkerboard, texture. Metadata includes the immutable source descriptor;
    callers retain it when composing/persisting SampleRecord-v1 pairs.
    """
    spec = _mapping(
        spec,
        "spec",
        ("family", "height", "width", "seed", "parameters", "split", "source_id", "exposure"),
    )
    seed, split = _common(spec)
    height = _integer(spec.get("height", 32), "height", 1, 4096)
    width = _integer(spec.get("width", 32), "width", 1, 4096)
    if height * width > MAX_SPATIAL_PIXELS:
        raise ValueError("spatial pixel budget exceeded")
    family = spec.get("family", "checkerboard")
    allowed = {
        "constant": ("color",),
        "ramp": ("axis", "low", "high"),
        "edge": ("orientation", "position", "low", "high"),
        "impulse": ("position_xy", "background", "color"),
        "sinusoid": ("cycles_xy", "phase", "offset", "amplitude"),
        "geometric": ("shape", "rect_xywh", "center_xy", "radius", "background", "color"),
        "checkerboard": ("cell_size", "phase_xy", "background", "amplitude"),
        "texture": (),
    }
    if not isinstance(family, str) or family not in allowed:
        raise ValueError("unknown spatial family")
    p = _mapping(spec.get("parameters", {}), "parameters", allowed[family])
    rng = np.random.Generator(np.random.PCG64(seed))
    x, y = np.meshgrid(np.arange(width, dtype=np.float64), np.arange(height, dtype=np.float64))

    def low():
        return rng.uniform(0.05, 0.35, 3).tolist()

    def high():
        return rng.uniform(0.65, 0.95, 3).tolist()

    if family == "constant":
        p = {"color": _rgb(p.get("color", rng.uniform(0.1, 0.9, 3).tolist()), "color")}
        value = np.broadcast_to(np.array(p["color"])[:, None, None], (3, height, width))
    elif family in ("ramp", "edge"):
        axis_key = "axis" if family == "ramp" else "orientation"
        axis = p.get(axis_key, "x" if family == "ramp" else "vertical")
        axis_lookup = (
            {"x": "x", "y": "y", "diagonal": "diagonal"}
            if family == "ramp"
            else {"vertical": "x", "horizontal": "y", "diagonal": "diagonal"}
        )
        if not isinstance(axis, str) or axis not in axis_lookup:
            raise ValueError(f"invalid {axis_key}")
        p = {
            axis_key: axis,
            "low": _rgb(p.get("low", low()), "low"),
            "high": _rgb(p.get("high", high()), "high"),
            **(
                {"position": _number(p.get("position", 0.5), "position", 0, 1)}
                if family == "edge"
                else {}
            ),
        }
        axis = axis_lookup[axis]
        field = (x + 0.5) / width if axis == "x" else (y + 0.5) / height
        if axis == "diagonal":
            field = ((x + 0.5) / width + (y + 0.5) / height) / 2
        if family == "edge":
            field = field >= p["position"]
        a, b = np.array(p["low"])[:, None, None], np.array(p["high"])[:, None, None]
        value = a + (b - a) * field
    elif family == "impulse":
        pos = p.get("position_xy", [width // 2, height // 2])
        if not isinstance(pos, (list, tuple)) or len(pos) != 2:
            raise ValueError("position_xy must be a pair")
        p = {
            "position_xy": [
                _integer(pos[0], "impulse x", 0, width - 1),
                _integer(pos[1], "impulse y", 0, height - 1),
            ],
            "background": _rgb(p.get("background", 0), "background"),
            "color": _rgb(p.get("color", 1), "color"),
        }
        value = np.broadcast_to(np.array(p["background"])[:, None, None], (3, height, width)).copy()
        value[:, p["position_xy"][1], p["position_xy"][0]] = p["color"]
    elif family == "sinusoid":
        p = {
            "cycles_xy": _vector(p.get("cycles_xy", [3, 2]), 2, "cycles_xy", -4096, 4096),
            "phase": _number(p.get("phase", rng.uniform(0, 2 * np.pi)), "phase"),
            "offset": _number(p.get("offset", 0.5), "offset", 0, 1),
            "amplitude": _number(p.get("amplitude", 0.4), "amplitude", 0, 0.5),
        }
        if p["offset"] - p["amplitude"] < 0 or p["offset"] + p["amplitude"] > 1:
            raise ValueError("sinusoid offset/amplitude exceeds SDR range")
        phase = (
            2
            * np.pi
            * (p["cycles_xy"][0] * (x + 0.5) / width + p["cycles_xy"][1] * (y + 0.5) / height)
            + p["phase"]
        )
        value = np.broadcast_to(p["offset"] + p["amplitude"] * np.sin(phase), (3, height, width))
    elif family == "geometric":
        shape = p.get("shape", "rectangle")
        background, color = (
            _rgb(p.get("background", low()), "background"),
            _rgb(p.get("color", high()), "color"),
        )
        if shape == "rectangle":
            if "center_xy" in p or "radius" in p:
                raise ValueError("rectangle does not use center_xy/radius")
            rect = _vector(
                p.get("rect_xywh", [width / 4, height / 4, width / 2, height / 2]), 4, "rect_xywh"
            )
            if rect[2] <= 0 or rect[3] <= 0:
                raise ValueError("rectangle dimensions must be positive")
            mask = (
                (x + 0.5 >= rect[0])
                & (x + 0.5 < rect[0] + rect[2])
                & (y + 0.5 >= rect[1])
                & (y + 0.5 < rect[1] + rect[3])
            )
            p = {"shape": shape, "rect_xywh": rect, "background": background, "color": color}
        elif shape == "disk":
            if "rect_xywh" in p:
                raise ValueError("disk does not use rect_xywh")
            center = _vector(p.get("center_xy", [width / 2, height / 2]), 2, "center_xy")
            radius = _number(p.get("radius", min(width, height) / 4), "radius", 1e-9, 1e6)
            mask = (x + 0.5 - center[0]) ** 2 + (y + 0.5 - center[1]) ** 2 <= radius**2
            p = {
                "shape": shape,
                "center_xy": center,
                "radius": radius,
                "background": background,
                "color": color,
            }
        else:
            raise ValueError("geometric shape must be rectangle or disk")
        value = np.where(
            mask[None], np.array(color)[:, None, None], np.array(background)[:, None, None]
        )
    elif family == "checkerboard":
        p = {
            "cell_size": _integer(p.get("cell_size", 1), "cell_size", 1, 4096),
            "phase_xy": _vector(p.get("phase_xy", [0, 0]), 2, "phase_xy"),
            "background": _rgb(p.get("background", low()), "background"),
            "amplitude": _rgb(p.get("amplitude", 0.4), "amplitude"),
        }
        if any(a + b > 1 for a, b in zip(p["background"], p["amplitude"])):
            raise ValueError("checkerboard background plus amplitude exceeds SDR range")
        phase = (
            np.floor((x + p["phase_xy"][0]) / p["cell_size"])
            + np.floor((y + p["phase_xy"][1]) / p["cell_size"])
        ) % 2
        value = (
            np.array(p["background"])[:, None, None]
            + np.array(p["amplitude"])[:, None, None] * phase
        )
    else:
        p = {"rng": "PCG64", "distribution": "uniform_0_1", "numpy_version": np.__version__}
        value = rng.random((3, height, width))
    hr = np.array(value, dtype="<f4", order="C", copy=True)
    metadata = _metadata(
        spec,
        seed,
        split,
        f"repixel_original_{family}_v1",
        {"height": height, "width": width, **p},
        {"hr": hr},
        SPATIAL_PROTOCOL,
    )
    return hr, metadata


def _objects(spec, width, height, frames, rng, background_depth):
    default = [
        {
            "rect_xywh": [width / 4, height / 4, width / 4, height / 2],
            "velocity_xy": [1, 0],
            "depth_m": 2.0,
        }
    ]
    objects = spec.get("objects", default)
    if not isinstance(objects, (list, tuple)) or len(objects) > MAX_OBJECTS:
        raise ValueError(f"objects must be a list of at most {MAX_OBJECTS} rectangles")
    result, ids = [], set()
    for index, raw in enumerate(objects):
        p = _mapping(
            raw,
            "object",
            ("surface_id", "rect_xywh", "velocity_xy", "depth_m", "depth_velocity_m", "color"),
        )
        ident = _integer(p.get("surface_id", index + 1), "surface_id", 1, 2**63 - 1)
        if ident in ids:
            raise ValueError("duplicate surface_id")
        ids.add(ident)
        rect = _vector(
            p.get("rect_xywh", [width / 4, height / 4, width / 4, height / 2]), 4, "rect_xywh"
        )
        if rect[2] <= 0 or rect[3] <= 0:
            raise ValueError("object rectangle dimensions must be positive")
        depth = _number(p.get("depth_m", 2.0), "depth_m", 0.01, 999.0)
        dz = _number(p.get("depth_velocity_m", 0), "depth_velocity_m", -999, 999)
        if not 0.01 <= depth + (frames - 1) * dz < background_depth or depth >= background_depth:
            raise ValueError(
                "objects must remain positive and in front of background for all frames"
            )
        result.append(
            {
                "surface_id": ident,
                "rect_xywh": rect,
                "velocity_xy": _vector(p.get("velocity_xy", [0, 0]), 2, "velocity_xy"),
                "depth_m": depth,
                "depth_velocity_m": dz,
                "color": _rgb(p.get("color", rng.uniform(0.15, 0.9, 3).tolist()), "color"),
            }
        )
    return result


def _render(x, y, frame, objects, background, background_depth):
    color = np.broadcast_to(np.array(background)[:, None, None], (3, *x.shape)).copy()
    surface = np.zeros(x.shape, dtype="<i8")
    depth = np.full(x.shape, background_depth, dtype="<f4")
    # Far first, then lower ID wins ties: all visibility is analytic, not sampled from an image.
    for obj in sorted(
        objects,
        key=lambda o: (o["depth_m"] + frame * o["depth_velocity_m"], o["surface_id"]),
        reverse=True,
    ):
        left, top, width, height = obj["rect_xywh"]
        left += frame * obj["velocity_xy"][0]
        top += frame * obj["velocity_xy"][1]
        mask = (x >= left) & (x < left + width) & (y >= top) & (y < top + height)
        color[:, mask] = np.array(obj["color"])[:, None]
        surface[mask] = obj["surface_id"]
        depth[mask] = obj["depth_m"] + frame * obj["depth_velocity_m"]
    return np.ascontiguousarray(color, dtype="<f4"), surface[None], depth[None]


def generate_sequence(spec):
    """Return an ordered list of in-memory FrameRecord-v1 dictionaries.

    The registered distinct temporal protocol uses analytic raw point samples,
    not box degradation. Rectangles translate in output-pixel edge coordinates.
    Ground truth describes the material point at each jittered raw sample.
    Visibility is analytic at that point; it does not promise that every tap of
    a later discrete bilinear history footprint is valid.
    """
    spec = _mapping(
        spec,
        "spec",
        (
            "render_extent",
            "scale",
            "frames",
            "seed",
            "split",
            "source_id",
            "sequence_id",
            "exposure",
            "objects",
            "background",
            "background_depth_m",
            "jitter_xy",
            "jitter_sequence",
            "reset_frames",
            "fps",
            "viewport_origin",
        ),
    )
    seed, split = _common(spec)
    extent = spec.get("render_extent", [16, 16])
    if not isinstance(extent, (list, tuple)) or len(extent) != 2:
        raise ValueError("render_extent must be [width, height]")
    width = _integer(extent[0], "render width", 1, 4096)
    height = _integer(extent[1], "render height", 1, 4096)
    scale = _integer(spec.get("scale", 2), "scale", 2, 4)
    if scale not in (2, 4):
        raise ValueError("scale must be 2 or 4")
    count = _integer(spec.get("frames", 4), "frames", 1, MAX_FRAMES)
    if count * height * width * (1 + scale * scale) > MAX_SEQUENCE_PIXELS:
        raise ValueError("sequence pixel budget exceeded")
    output_width, output_height = width * scale, height * scale
    fps = _number(spec.get("fps", 60), "fps", 1e-6, 1e6)
    origin = spec.get("viewport_origin", [0, 0])
    if not isinstance(origin, (list, tuple)) or len(origin) != 2:
        raise ValueError("viewport_origin must be [x, y]")
    origin = [_integer(v, "viewport origin", 0, 2**31 - 1) for v in origin]
    if "jitter_xy" in spec and "jitter_sequence" in spec:
        raise ValueError("use jitter_xy or jitter_sequence, not both")
    jitters = spec.get("jitter_sequence", [spec.get("jitter_xy", [0, 0])] * count)
    if not isinstance(jitters, (list, tuple)) or len(jitters) != count:
        raise ValueError("jitter_sequence length must equal frames")
    jitters = [_vector(jitter, 2, "jitter_xy", -0.5, 0.5) for jitter in jitters]
    if any(value >= 0.5 for jitter in jitters for value in jitter):
        raise ValueError("jitter must lie in [-0.5, 0.5)")
    resets = spec.get("reset_frames", {})
    if not isinstance(resets, Mapping):
        raise ValueError("reset_frames must map frame indices to reasons")
    reset_map = {0: "first_frame"}
    for index, reason in resets.items():
        if isinstance(index, str) and index.isdecimal():
            index = int(index)
        index = _integer(index, "reset frame", 1, count - 1)
        reset_map[index] = _string(reason, "reset reason")
    background = _rgb(spec.get("background", [0.1, 0.2, 0.3]), "background")
    background_depth = _number(spec.get("background_depth_m", 8), "background_depth_m", 0.02, 999)
    rng = np.random.Generator(np.random.PCG64(seed))
    objects = _objects(spec, output_width, output_height, count, rng, background_depth)
    parameters = {
        "render_extent": [width, height],
        "scale": scale,
        "frames": count,
        "objects": objects,
        "background": background,
        "background_depth_m": background_depth,
        "jitter_sequence": jitters,
        "reset_frames": {str(k): v for k, v in reset_map.items()},
        "fps": fps,
        "viewport_origin": origin,
    }
    scene_identity = {
        "formula_id": "repixel_original_translating_rectangles_v1",
        "version": GENERATOR_VERSION,
        "code_sha256": _CODE_SHA256,
        "parameters": parameters,
        "seed": seed,
    }
    sequence_id = _string(
        spec.get("sequence_id", "sequence:" + _json_digest(scene_identity)), "sequence_id"
    )
    source_id = spec.get("source_id", "synthetic:" + _json_digest(scene_identity))
    projection = {
        "type": "orthographic",
        "near_m": 0.01,
        "far_m": 1000.0,
        "infinite_far": False,
        "meters_per_unit": 1.0,
        "forward_axis_sign": 1,
        "ndc_interval": "zero_to_one",
        "viewport_depth": [0.0, 1.0],
        "reversed": False,
    }
    x, y = np.meshgrid(np.arange(width, dtype=np.float64), np.arange(height, dtype=np.float64))
    hx, hy = np.meshgrid(
        np.arange(output_width, dtype=np.float64) + 0.5,
        np.arange(output_height, dtype=np.float64) + 0.5,
    )
    frames = []
    for frame in range(count):
        px, py = (x + 0.5 + jitters[frame][0]) * scale, (y + 0.5 + jitters[frame][1]) * scale
        lr, surface, depth = _render(px, py, frame, objects, background, background_depth)
        hr, _, _ = _render(hx, hy, frame, objects, background, background_depth)
        backward = np.zeros((2, height, width), dtype="<f4")
        predicted = depth.copy()
        # Compute the analytic previous endpoint in float64 before narrowing flow storage.
        qx, qy = px.copy(), py.copy()
        for obj in objects:
            mask = surface[0] == obj["surface_id"]
            vx, vy = obj["velocity_xy"]
            backward[0, mask], backward[1, mask] = -vx / output_width, -vy / output_height
            qx[mask], qy[mask] = px[mask] - vx, py[mask] - vy
            predicted[0, mask] = (
                obj["depth_m"] + (frame - 1) * obj["depth_velocity_m"] if frame else obj["depth_m"]
            )
        reset_reason = reset_map.get(frame)
        geometry = ((qx >= 0) & (qx < output_width) & (qy >= 0) & (qy < output_height))[None]
        if reset_reason is not None:
            geometry[:] = False
            backward[:] = 0
            predicted = depth.copy()
            visible = np.zeros_like(geometry)
            disocclusion = np.zeros_like(geometry)
        else:
            _, previous_surface, _ = _render(
                qx, qy, frame - 1, objects, background, background_depth
            )
            visible = geometry & (previous_surface == surface)
            disocclusion = ~visible
        arrays = {
            "lr": lr,
            "hr": hr,
            "backward_uv": backward,
            "geometry_valid": np.ascontiguousarray(geometry),
            "correspondence_valid": visible.copy(),
            "photometric_compatible": visible.copy(),
            "reactive": np.zeros_like(geometry),
            "z_current_m": depth,
            "z_pred_prev_m": predicted,
            "surface_id": surface,
            "visible_previous": visible,
            "disocclusion": disocclusion,
        }
        metadata = _metadata(
            {"source_id": source_id},
            seed,
            split,
            scene_identity["formula_id"],
            parameters,
            arrays,
            TEMPORAL_PROTOCOL,
        )
        metadata.update(
            {
                "sample_id": f"{sequence_id}:{frame}",
                "frame_schema_id": "FrameRecord-v1",
                "sequence_id": sequence_id,
                "frame_id": frame,
                "timestamp": frame / fps,
                "scale": scale,
                "render_extent": [width, height],
                "output_extent": [output_width, output_height],
                "viewport": {"origin": list(origin), "size": [output_width, output_height]},
                "jitter_xy": list(jitters[frame]),
                "projection": dict(projection),
                "reset_reason": reset_reason,
                "degradation": {
                    "method": "analytic_point_sample_v1",
                    "scale": scale,
                    "source_id": source_id,
                    "seed": seed,
                    "original_hr_size": [output_height, output_width],
                    "retained_hr_size": [output_height, output_width],
                    "crop_origin": [0, 0],
                    "discarded_bottom": 0,
                    "discarded_right": 0,
                    "parameters": {"sampling": "analytic_point", "jitter_xy": list(jitters[frame])},
                },
            }
        )
        frames.append({**deepcopy(metadata), **arrays})
    # One immutable source descriptor covers the complete scene. Per-frame
    # hashes remain on their frames, but cannot redefine the same source_id.
    source_manifest = deepcopy(frames[0]["source_manifest"])
    source_manifest.pop("content_sha256")
    source_manifest["frames"] = [
        {"frame_id": frame["frame_id"], "content_sha256": deepcopy(frame["content_sha256"])}
        for frame in frames
    ]
    source_manifest_sha256 = _json_digest(source_manifest)
    for frame in frames:
        frame["source_manifest"] = deepcopy(source_manifest)
        frame["provenance"]["source_manifest_sha256"] = source_manifest_sha256
    return frames
