"""Deterministic, aligned NumPy transforms for loaded CHW sample pairs.

``transform_spec`` is None/{} for identity, or a mapping with ``crop`` in LR
``[y, x, height, width]`` pixels and boolean ``hflip``, ``vflip``, ``transpose``.
The operation order is crop, horizontal flip, vertical flip, transpose. For a
temporal crop the caller must additionally declare ``previous_crop`` (identical
to crop) and ``previous_render_extent`` (identical to the current [W,H]). This
restricted contract makes the normalized backward-UV conversion unambiguous.
The same transform must be applied to the predecessor; arbitrary rotations,
different previous crops and changing temporal crop extents are unsupported.

Inputs/outputs are either flat loaded records or {lr, hr, metadata, ...auxiliary
arrays}. Acquisition metadata and source array hashes remain source provenance;
``runtime_augmentation`` describes the derived view and its geometry. A derived
view is not a new persisted SampleRecord. Arrays and metadata never alias input.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy

import numpy as np

MASK_FIELDS = (
    "geometry_valid",
    "correspondence_valid",
    "photometric_compatible",
    "reactive",
    "visible_previous",
    "disocclusion",
)
TEMPORAL_ARRAY_FIELDS = (
    "backward_uv",
    "geometry_valid",
    "correspondence_valid",
    "photometric_compatible",
    "reactive",
    "z_current_m",
    "z_pred_prev_m",
    "surface_id",
)
ARRAY_FIELDS = ("lr", "hr", *TEMPORAL_ARRAY_FIELDS, "visible_previous", "disocclusion")
FRAME_METADATA_FIELDS = (
    "sequence_id",
    "frame_id",
    "timestamp",
    "render_extent",
    "output_extent",
    "viewport",
    "jitter_xy",
    "projection",
    "reset_reason",
)
_PROFILE = "linear_srgb_d65_sdr_v1"
_PROTOCOLS = {"ReplicateResidual-SDR-v1", "SyntheticTemporal-LinearSDR-v1"}


def _integer(value, name, minimum=0):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return int(value)


def _unpack_sample(sample):
    if not isinstance(sample, Mapping):
        raise ValueError("sample must be a mapping")
    packed = "scale" not in sample and isinstance(sample.get("metadata"), Mapping)
    arrays = {key: sample[key] for key in ARRAY_FIELDS if key in sample}
    if packed:
        unexpected = set(sample) - set(ARRAY_FIELDS) - {"metadata"}
        if unexpected:
            raise ValueError(f"unexpected packed sample fields: {sorted(unexpected)}")
        metadata = deepcopy(dict(sample["metadata"]))
    else:
        metadata = deepcopy(
            {key: value for key, value in sample.items() if key not in ARRAY_FIELDS}
        )
    return arrays, metadata, packed


def _validate_arrays(arrays, metadata):
    """Validate actual numerical buffers; manifest validation owns stored metadata."""
    scale = _integer(metadata.get("scale"), "scale", 1)
    if scale not in (2, 4):
        raise ValueError("scale must be exactly 2 or 4")
    if metadata.get("color_profile") != _PROFILE or metadata.get("protocol_id") not in _PROTOCOLS:
        raise ValueError("unsupported color_profile or protocol_id")
    if type(metadata.get("exposure")) not in (int, float) or metadata["exposure"] != 1:
        raise ValueError("selected SDR exposure must be 1")
    for key in ("lr", "hr"):
        array = arrays.get(key)
        if type(array) is not np.ndarray or array.dtype != np.dtype("<f4"):
            raise ValueError(f"{key} must be a NumPy little-endian float32 array")
        if array.ndim != 3 or array.shape[0] != 3 or min(array.shape) < 1:
            raise ValueError(f"{key} must have positive CHW RGB dimensions")
        if not np.isfinite(array).all() or np.any(array < 0) or np.any(array > 1):
            raise ValueError(f"{key} must be finite linear SDR in [0,1]")
    height, width = arrays["lr"].shape[1:]
    if arrays["hr"].shape != (3, scale * height, scale * width):
        raise ValueError("HR/LR dimensions must agree exactly with scale")
    has_temporal = any(key in arrays for key in TEMPORAL_ARRAY_FIELDS) or any(
        key in metadata for key in FRAME_METADATA_FIELDS
    )
    if not has_temporal:
        if any(key in arrays for key in ("visible_previous", "disocclusion")):
            raise ValueError("oracle masks require a complete temporal group")
        if metadata["protocol_id"] == "SyntheticTemporal-LinearSDR-v1":
            raise ValueError("temporal protocol requires a complete temporal group")
        return False
    if any(key not in arrays for key in TEMPORAL_ARRAY_FIELDS) or any(
        key not in metadata for key in FRAME_METADATA_FIELDS
    ):
        raise ValueError("temporal fields must be supplied as a complete group")
    for key, array in arrays.items():
        if key in ("lr", "hr"):
            continue
        dtype = "|b1" if key in MASK_FIELDS else "<i8" if key == "surface_id" else "<f4"
        channels = 2 if key == "backward_uv" else 1
        if type(array) is not np.ndarray or array.dtype != np.dtype(dtype):
            raise ValueError(f"{key} has invalid canonical dtype; expected {dtype}")
        if array.shape != (channels, height, width):
            raise ValueError(f"{key} must share the current LR grid")
        if dtype == "<f4" and not np.isfinite(array).all():
            raise ValueError(f"{key} must be finite")
    valid = arrays["geometry_valid"]
    for key in ("z_current_m", "z_pred_prev_m"):
        if np.any(arrays[key][valid] <= 0):
            raise ValueError(f"{key} must be positive on valid geometry")
    if np.any(arrays["surface_id"] < 0):
        raise ValueError("surface_id must be nonnegative")
    if metadata["render_extent"] != [width, height]:
        raise ValueError("render_extent must match LR [width,height]")
    if metadata["output_extent"] != [scale * width, scale * height]:
        raise ValueError("output_extent must match HR [width,height]")
    viewport = metadata["viewport"]
    if not isinstance(viewport, dict) or viewport.get("size") != metadata["output_extent"]:
        raise ValueError("viewport size must match output_extent")
    origin = viewport.get("origin")
    if not isinstance(origin, (list, tuple)) or len(origin) != 2:
        raise ValueError("viewport origin must be [x,y]")
    for value in origin:
        _integer(value, "viewport origin")
    jitter = metadata["jitter_xy"]
    if not isinstance(jitter, (list, tuple)) or len(jitter) != 2:
        raise ValueError("jitter_xy must contain two raw-pixel offsets")
    if any(type(value) not in (int, float) or not -0.5 <= value < 0.5 for value in jitter):
        raise ValueError("jitter_xy must be finite and within [-0.5,0.5)")
    return True


def _parse_spec(spec, height, width):
    if spec is None:
        spec = {}
    if not isinstance(spec, Mapping):
        raise ValueError("transform_spec must be a mapping or None")
    supported = {
        "type",
        "crop",
        "hflip",
        "vflip",
        "transpose",
        "previous_crop",
        "previous_render_extent",
    }
    if set(spec) - supported:
        raise ValueError(
            "unsupported transform: only crop, hflip, vflip and transpose are supported; rotations reject"
        )
    if spec.get("type", "aligned") not in ("identity", "aligned"):
        raise ValueError("unsupported transform type")
    switches = {}
    for key in ("hflip", "vflip", "transpose"):
        value = spec.get(key, False)
        if type(value) is not bool:
            raise ValueError(f"{key} must be boolean")
        switches[key] = value
    crop = spec.get("crop", [0, 0, height, width])
    if not isinstance(crop, (list, tuple)) or len(crop) != 4:
        raise ValueError("crop must be LR [y,x,height,width]")
    crop = [_integer(value, "crop", 0 if i < 2 else 1) for i, value in enumerate(crop)]
    y, x, h, w = crop
    if y + h > height or x + w > width:
        raise ValueError("crop exceeds current LR dimensions")
    changed = crop != [0, 0, height, width] or any(switches.values())
    if spec.get("type") == "identity" and changed:
        raise ValueError("identity cannot contain an active transform")
    return dict(spec), crop, switches, changed


def transform_sample(sample, transform_spec):
    """Apply one declared aligned transform and return independent NumPy storage.

    A second nonidentity transform on the same runtime sample is rejected: compose
    operations in one spec so source crop provenance cannot become ambiguous.
    Source acquisition metadata, hashes and lineage are retained verbatim.
    """
    arrays, metadata, packed = _unpack_sample(sample)
    temporal = _validate_arrays(arrays, metadata)
    height, width = arrays["lr"].shape[1:]
    spec, crop, switches, changed = _parse_spec(transform_spec, height, width)
    if changed and "runtime_augmentation" in metadata:
        raise ValueError(
            "compose transforms in one spec; repeated runtime augmentation is unsupported"
        )
    y, x, h, w = crop
    cropped = crop != [0, 0, height, width]
    if temporal and cropped:
        if spec.get("previous_crop") != crop or spec.get("previous_render_extent") != [
            width,
            height,
        ]:
            raise ValueError(
                "temporal crop requires matching previous_crop and previous_render_extent"
            )
    elif "previous_crop" in spec or "previous_render_extent" in spec:
        raise ValueError("previous crop declarations are valid only for an active temporal crop")
    scale = metadata["scale"]
    output = {}
    for key, array in arrays.items():
        factor = scale if key == "hr" else 1
        view = array[:, factor * y : factor * (y + h), factor * x : factor * (x + w)]
        if switches["hflip"]:
            view = view[:, :, ::-1]
        if switches["vflip"]:
            view = view[:, ::-1, :]
        if switches["transpose"]:
            view = view.transpose(0, 2, 1)
        output[key] = np.array(view, order="C", copy=True)
    if temporal:
        vectors = output["backward_uv"]
        if cropped:
            vectors[0] *= width / w
            vectors[1] *= height / h
        jitter = list(metadata["jitter_xy"])
        if switches["hflip"]:
            vectors[0] *= -1
            jitter[0] *= -1
        if switches["vflip"]:
            vectors[1] *= -1
            jitter[1] *= -1
        origin = [
            metadata["viewport"]["origin"][0] + scale * x,
            metadata["viewport"]["origin"][1] + scale * y,
        ]
        out_h, out_w = (w, h) if switches["transpose"] else (h, w)
        if switches["transpose"]:
            output["backward_uv"] = vectors[[1, 0]].copy(order="C")
            jitter.reverse()
            origin.reverse()
        metadata["jitter_xy"] = jitter
        metadata["render_extent"] = [out_w, out_h]
        metadata["output_extent"] = [scale * out_w, scale * out_h]
        metadata["viewport"] = {
            **metadata["viewport"],
            "origin": origin,
            "size": list(metadata["output_extent"]),
        }
        if cropped:
            yy, xx = np.indices((out_h, out_w), dtype=np.float64)
            previous_u = (xx + 0.5 + jitter[0]) / out_w + output["backward_uv"][0]
            previous_v = (yy + 0.5 + jitter[1]) / out_h + output["backward_uv"][1]
            inside = ((previous_u >= 0) & (previous_u < 1) & (previous_v >= 0) & (previous_v < 1))[
                None
            ]
            output["correspondence_valid"] &= inside
            if "visible_previous" in output:
                output["visible_previous"] &= inside
            if "disocclusion" in output:
                output["disocclusion"] |= ~inside & output["geometry_valid"]
        # UV coverage is necessary but does not validate a history interpolation
        # footprint. The consumer must still reject every invalid/outside tap.
    if changed:
        base_origin = metadata.get("degradation", {}).get("crop_origin", [0, 0])
        metadata["runtime_augmentation"] = {
            "type": "aligned_v1",
            "order": ["crop", "hflip", "vflip", "transpose"],
            "crop_lr_yxhw": crop,
            "crop_hr_yxhw": [value * scale for value in crop],
            "source_hr_crop_origin_yx": [base_origin[0] + scale * y, base_origin[1] + scale * x],
            **switches,
            "lr_shape": list(output["lr"].shape),
            "hr_shape": list(output["hr"].shape),
            "input_sample_id": metadata.get("sample_id"),
            "shared_previous_crop": crop if temporal and cropped else None,
            "previous_render_extent": [width, height] if temporal and cropped else None,
        }
    _validate_arrays(output, metadata)
    return {**output, "metadata": metadata} if packed else {**metadata, **output}
