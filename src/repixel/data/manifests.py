"""Standard-library validation for the frozen original-synthetic sample contract.

This module validates metadata, without reading array files, downloading assets,
or deciding legal rights. A loader must verify each referenced payload with
``content_digest`` before using it. See ``datasets/manifests/README.md`` for the
JSON envelope and the concrete spelling of the A019 metadata fields.
"""

import hashlib
import json
import math
import re
from pathlib import PurePosixPath


_PROTOCOL = "ReplicateResidual-SDR-v1"
_TEMPORAL_PROTOCOL = "SyntheticTemporal-LinearSDR-v1"
_PROFILE = "linear_srgb_d65_sdr_v1"
_ITEM_SIZES = {"<f4": 4, "|b1": 1, "<i8": 8}
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_SAMPLE_FIELDS = {
    "schema_version",
    "sample_id",
    "source_id",
    "split",
    "scale",
    "protocol_id",
    "lr",
    "hr",
    "color_profile",
    "exposure",
    "seed",
    "generator",
    "provenance",
    "degradation",
    "lineage",
}
_FRAME_FIELDS = {
    "sequence_id",
    "frame_id",
    "timestamp",
    "render_extent",
    "output_extent",
    "viewport",
    "jitter_xy",
    "backward_uv",
    "geometry_valid",
    "correspondence_valid",
    "photometric_compatible",
    "reactive",
    "z_current_m",
    "z_pred_prev_m",
    "surface_id",
    "projection",
    "reset_reason",
}
_ORACLE_MASK_FIELDS = {"visible_previous", "disocclusion"}


def _fail(path, message):
    raise ValueError(f"{path}: {message}")


def _mapping(value, path):
    if not isinstance(value, dict):
        _fail(path, "expected a JSON object")
    return value


def _required(value, keys, path):
    _mapping(value, path)
    missing = sorted(set(keys) - value.keys())
    if missing:
        _fail(path, f"missing fields: {', '.join(missing)}")


def _text(value, path):
    if not isinstance(value, str) or not value or value != value.strip():
        _fail(path, "expected a nonempty string without surrounding whitespace")
    if any(ord(char) < 32 for char in value):
        _fail(path, "control characters are not allowed")
    return value


def _integer(value, path, minimum=None):
    if type(value) is not int or (minimum is not None and value < minimum):
        _fail(path, f"expected an integer{f' >= {minimum}' if minimum is not None else ''}")
    return value


def _number(value, path):
    if type(value) not in (int, float):
        _fail(path, "expected a finite number")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        _fail(path, "expected a finite number")
    return value


def _digest(value, path):
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        _fail(path, "expected a lowercase 64-character SHA256")
    return value


def _pair(value, path, minimum=0):
    if not isinstance(value, list) or len(value) != 2:
        _fail(path, "expected a two-element JSON array")
    return tuple(_integer(item, f"{path}[{i}]", minimum) for i, item in enumerate(value))


def _version(value, path):
    if type(value) is not int or value != 1:
        _fail(path, "unsupported schema version; expected integer 1")


def _schema_id(value, expected, path):
    if value != expected:
        _fail(path, f"unsupported schema; expected {expected}")


def _json_value(value, path):
    """Reject non-JSON and nonfinite extension/generator parameter values."""
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        _number(value, path)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            _json_value(item, f"{path}[{i}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                _fail(path, "JSON object keys must be strings")
            _json_value(item, f"{path}.{key}")
    else:
        _fail(path, "expected JSON-compatible metadata")


def content_digest(payload: bytes, *, dtype: str, shape: tuple[int, ...]) -> str:
    """Hash canonical array bytes plus their sorted compact UTF-8 JSON header.

    Only the frozen little-endian float32/int64 and byte-bool representations
    are supported. No array conversion or byte-order inference occurs here.
    The exact hashed bytes are ``header + b'\\n' + payload``.
    """
    if not isinstance(payload, bytes):
        _fail("payload", "expected bytes already in canonical C order")
    if not isinstance(dtype, str) or dtype not in _ITEM_SIZES:
        _fail("dtype", "expected <f4, |b1 or <i8")
    if not isinstance(shape, tuple) or not shape:
        _fail("shape", "expected a nonempty tuple of positive integer dimensions")
    for i, dimension in enumerate(shape):
        _integer(dimension, f"shape[{i}]", 1)
    expected = math.prod(shape) * _ITEM_SIZES[dtype]
    if len(payload) != expected:
        _fail("payload", f"byte length {len(payload)} does not match expected {expected}")
    if dtype == "|b1" and any(value not in (0, 1) for value in payload):
        _fail("payload", "canonical boolean bytes must be 0 or 1")
    header = json.dumps(
        {"dtype": dtype, "shape": list(shape)},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    digest = hashlib.sha256(header + b"\n")
    digest.update(payload)
    return digest.hexdigest()


def _array(value, path, *, dtype="<f4", shape=None):
    _required(value, {"path", "dtype", "shape", "sha256"}, path)
    filename = _text(value["path"], f"{path}.path")
    candidate = PurePosixPath(filename)
    if (
        candidate.is_absolute()
        or "\\" in filename
        or ":" in filename
        or any(part in ("", ".", "..") for part in filename.split("/"))
    ):
        _fail(f"{path}.path", "expected a safe relative POSIX array path")
    if value["dtype"] != dtype:
        _fail(f"{path}.dtype", f"expected canonical {dtype}")
    dimensions = value["shape"]
    if not isinstance(dimensions, list) or len(dimensions) != 3:
        _fail(f"{path}.shape", "expected unbatched CHW dimensions")
    actual = tuple(_integer(d, f"{path}.shape[{i}]", 1) for i, d in enumerate(dimensions))
    if shape is not None and actual != shape:
        _fail(f"{path}.shape", f"expected {shape}, received {actual}")
    _digest(value["sha256"], f"{path}.sha256")
    return actual


def _degradation(record, path, lr_shape, hr_shape):
    value = record["degradation"]
    _required(
        value,
        {
            "method",
            "scale",
            "original_hr_size",
            "retained_hr_size",
            "crop_origin",
            "discarded_bottom",
            "discarded_right",
        },
        path,
    )
    temporal = record["protocol_id"] == _TEMPORAL_PROTOCOL
    method = "analytic_point_sample_v1" if temporal else "exact_box_mean_v1"
    if value["method"] != method:
        _fail(f"{path}.method", f"declared protocol requires {method}")
    scale = _integer(value["scale"], f"{path}.scale", 1)
    if scale != record["scale"]:
        _fail(f"{path}.scale", "must match sample scale")
    original = _pair(value["original_hr_size"], f"{path}.original_hr_size", 1)
    retained = _pair(value["retained_hr_size"], f"{path}.retained_hr_size", 1)
    origin = _pair(value["crop_origin"], f"{path}.crop_origin")
    if retained != hr_shape[1:] or retained != tuple(size // scale * scale for size in original):
        _fail(path, "retained size must match HR and top-left bottom/right-only trimming")
    if any(coordinate % scale for coordinate in origin):
        _fail(f"{path}.crop_origin", "HR crop coordinates must be divisible by scale")
    if temporal and (original != retained or origin != (0, 0)):
        _fail(path, "analytic temporal fixtures have no crop or bottom/right discard")
    for field, expected in (
        ("discarded_bottom", original[0] - retained[0]),
        ("discarded_right", original[1] - retained[1]),
    ):
        if _integer(value[field], f"{path}.{field}", 0) != expected:
            _fail(f"{path}.{field}", "does not match the original and retained sizes")
    expected_optional = {
        "source_id": record["source_id"],
        "seed": record["seed"],
        "protocol_id": record["protocol_id"],
        "color_profile": _PROFILE,
        "exposure": 1.0,
        "lr_size": list(lr_shape[1:]),
        "lr_crop_origin": [v // scale for v in origin],
        "crop_origin_units": "hr_pixels_yx",
    }
    for key, expected in expected_optional.items():
        if key in value and value[key] != expected:
            _fail(f"{path}.{key}", "does not match sample metadata")
    if temporal:
        params = value.get("parameters")
        _required(params, {"sampling", "jitter_xy"}, f"{path}.parameters")
        if params["sampling"] != "analytic_point" or params["jitter_xy"] != record.get("jitter_xy"):
            _fail(
                f"{path}.parameters",
                "analytic sampling and frame jitter must be explicit and match",
            )
    elif "parameters" in value:
        params = _mapping(value["parameters"], f"{path}.parameters")
        expected_params = {
            "kernel_size": [scale, scale],
            "stride": [scale, scale],
            "accumulation_dtype": "float64",
            "output_dtype": "float32",
            "blur": None,
            "noise": None,
        }
        for key, expected in expected_params.items():
            if key in params and params[key] != expected:
                _fail(f"{path}.parameters.{key}", "incompatible with exact_box_mean_v1")


def _projection(value, path):
    _required(
        value,
        {
            "type",
            "near_m",
            "far_m",
            "infinite_far",
            "meters_per_unit",
            "forward_axis_sign",
            "ndc_interval",
            "viewport_depth",
            "reversed",
        },
        path,
    )
    if value["type"] not in ("perspective", "orthographic"):
        _fail(f"{path}.type", "unknown projection")
    near = _number(value["near_m"], f"{path}.near_m")
    units = _number(value["meters_per_unit"], f"{path}.meters_per_unit")
    if near <= 0 or units <= 0:
        _fail(path, "near depth and units must be positive")
    if type(value["infinite_far"]) is not bool or type(value["reversed"]) is not bool:
        _fail(path, "infinite_far and reversed must be booleans")
    if value["infinite_far"]:
        if value["type"] != "perspective" or value["far_m"] is not None:
            _fail(path, "infinite far requires perspective and null far_m")
    elif _number(value["far_m"], f"{path}.far_m") <= near:
        _fail(f"{path}.far_m", "finite far must exceed near")
    sign = _integer(value["forward_axis_sign"], f"{path}.forward_axis_sign")
    if sign not in (-1, 1):
        _fail(f"{path}.forward_axis_sign", "expected -1 or 1")
    if value["ndc_interval"] not in ("zero_to_one", "negative_one_to_one"):
        _fail(f"{path}.ndc_interval", "unknown NDC convention")
    endpoints = value["viewport_depth"]
    if not isinstance(endpoints, list) or len(endpoints) != 2:
        _fail(f"{path}.viewport_depth", "expected two depth endpoints")
    endpoints = [_number(v, f"{path}.viewport_depth") for v in endpoints]
    if endpoints[0] == endpoints[1]:
        _fail(f"{path}.viewport_depth", "depth mapping must be invertible")


def _frame(record, path, lr_shape, hr_shape):
    present = _FRAME_FIELDS.intersection(record)
    if (
        not present
        and not _ORACLE_MASK_FIELDS.intersection(record)
        and "frame_schema_id" not in record
    ):
        return
    _required(record, _FRAME_FIELDS, path)
    if "frame_schema_id" in record:
        _schema_id(record["frame_schema_id"], "FrameRecord-v1", f"{path}.frame_schema_id")
    _text(record["sequence_id"], f"{path}.sequence_id")
    _integer(record["frame_id"], f"{path}.frame_id", 0)
    if _number(record["timestamp"], f"{path}.timestamp") < 0:
        _fail(f"{path}.timestamp", "must be nonnegative")
    if _pair(record["render_extent"], f"{path}.render_extent", 1) != lr_shape[:0:-1]:
        _fail(f"{path}.render_extent", "must match the LR grid (width, height)")
    if _pair(record["output_extent"], f"{path}.output_extent", 1) != hr_shape[:0:-1]:
        _fail(f"{path}.output_extent", "must match the HR grid (width, height)")
    viewport = record["viewport"]
    _required(viewport, {"origin", "size"}, f"{path}.viewport")
    _pair(viewport["origin"], f"{path}.viewport.origin")
    if _pair(viewport["size"], f"{path}.viewport.size", 1) != hr_shape[:0:-1]:
        _fail(f"{path}.viewport.size", "must match the output extent")
    jitter = record["jitter_xy"]
    if not isinstance(jitter, list) or len(jitter) != 2:
        _fail(f"{path}.jitter_xy", "expected two raw-pixel jitter components")
    if any(not -0.5 <= _number(v, f"{path}.jitter_xy") < 0.5 for v in jitter):
        _fail(f"{path}.jitter_xy", "jitter must be in [-0.5, 0.5)")
    height, width = lr_shape[1:]
    _array(record["backward_uv"], f"{path}.backward_uv", shape=(2, height, width))
    for key in ("geometry_valid", "correspondence_valid", "photometric_compatible", "reactive"):
        _array(record[key], f"{path}.{key}", dtype="|b1", shape=(1, height, width))
    for key in sorted(_ORACLE_MASK_FIELDS.intersection(record)):
        _array(record[key], f"{path}.{key}", dtype="|b1", shape=(1, height, width))
    for key in ("z_current_m", "z_pred_prev_m"):
        _array(record[key], f"{path}.{key}", shape=(1, height, width))
    _array(record["surface_id"], f"{path}.surface_id", dtype="<i8", shape=(1, height, width))
    _projection(record["projection"], f"{path}.projection")
    if record["reset_reason"] is not None:
        _text(record["reset_reason"], f"{path}.reset_reason")


def _sample(record, path):
    _required(record, _SAMPLE_FIELDS, path)
    allowed = (
        _SAMPLE_FIELDS
        | _FRAME_FIELDS
        | _ORACLE_MASK_FIELDS
        | {"schema_id", "frame_schema_id", "metadata"}
    )
    unknown = sorted(record.keys() - allowed)
    if unknown:
        _fail(path, f"unknown sample fields: {', '.join(unknown)}")
    _version(record["schema_version"], f"{path}.schema_version")
    if "schema_id" in record:
        _schema_id(record["schema_id"], "SampleRecord-v1", f"{path}.schema_id")
    for key in ("sample_id", "source_id"):
        _text(record[key], f"{path}.{key}")
    if record["split"] not in ("train", "validation", "test"):
        _fail(f"{path}.split", "expected train, validation or test")
    if _integer(record["scale"], f"{path}.scale") not in (2, 4):
        _fail(f"{path}.scale", "only native 2x/4x are supported")
    if (
        record["protocol_id"] not in (_PROTOCOL, _TEMPORAL_PROTOCOL)
        or record["color_profile"] != _PROFILE
    ):
        _fail(path, "unregistered protocol or color profile")
    if record["protocol_id"] == _TEMPORAL_PROTOCOL:
        _required(record, _FRAME_FIELDS, path)
    if _number(record["exposure"], f"{path}.exposure") != 1:
        _fail(f"{path}.exposure", "selected SDR protocol requires exposure 1")
    _integer(record["seed"], f"{path}.seed")
    lr_shape = _array(record["lr"], f"{path}.lr")
    if lr_shape[0] != 3:
        _fail(f"{path}.lr.shape", "expected exactly three RGB channels")
    hr_shape = (3, lr_shape[1] * record["scale"], lr_shape[2] * record["scale"])
    _array(record["hr"], f"{path}.hr", shape=hr_shape)
    generator = record["generator"]
    _required(
        generator, {"formula_id", "code_sha256", "version", "parameters"}, f"{path}.generator"
    )
    _text(generator["formula_id"], f"{path}.generator.formula_id")
    _text(generator["version"], f"{path}.generator.version")
    _digest(generator["code_sha256"], f"{path}.generator.code_sha256")
    _mapping(generator["parameters"], f"{path}.generator.parameters")
    provenance = record["provenance"]
    _required(
        provenance,
        {"origin", "license", "attribution", "no_external_assets", "source_manifest_sha256"},
        f"{path}.provenance",
    )
    if (
        provenance["origin"] != "original_generated"
        or provenance["license"] != "Apache-2.0"
        or provenance["no_external_assets"] is not True
    ):
        _fail(
            f"{path}.provenance",
            "only declared Apache-2.0 originals without external assets are allowed",
        )
    _text(provenance["attribution"], f"{path}.provenance.attribution")
    _digest(provenance["source_manifest_sha256"], f"{path}.provenance.source_manifest_sha256")
    lineage = record["lineage"]
    _required(lineage, {"parent_ids", "augmentation"}, f"{path}.lineage")
    if not isinstance(lineage["parent_ids"], list):
        _fail(f"{path}.lineage.parent_ids", "expected a list of stable parent sample/source IDs")
    parents = [_text(p, f"{path}.lineage.parent_ids") for p in lineage["parent_ids"]]
    if len(set(parents)) != len(parents) or record["sample_id"] in parents:
        _fail(f"{path}.lineage.parent_ids", "duplicate or self parent identity")
    _required(lineage["augmentation"], {"type"}, f"{path}.lineage.augmentation")
    _text(lineage["augmentation"]["type"], f"{path}.lineage.augmentation.type")
    _degradation(record, f"{path}.degradation", lr_shape, hr_shape)
    _frame(record, path, lr_shape, hr_shape)


def validate_manifest(document):
    """Validate and return the unchanged ``{schema_version: 1, records: [...]}``.

    Fail closed on missing rights, unknown schema/protocol, malformed shape or
    temporal groups, and source/parent/sequence/image-content leakage between
    train, validation and test. Subset manifests are permitted: callers must
    validate the combined records when establishing a complete dataset split.
    """
    _required(document, {"schema_version", "records"}, "manifest")
    _json_value(document, "manifest")
    _version(document["schema_version"], "manifest.schema_version")
    if "schema_id" in document:
        _schema_id(document["schema_id"], "SampleRecord-v1", "manifest.schema_id")
    records = document["records"]
    if not isinstance(records, list) or not records:
        _fail("manifest.records", "expected a nonempty list of SampleRecord-v1 records")
    for index, record in enumerate(records):
        _sample(record, f"manifest.records[{index}]")
    samples, identities, images, sequences, sources, array_paths = {}, {}, {}, {}, {}, {}

    def claim(mapping, key, split, kind):
        if key in mapping and mapping[key] != split:
            _fail("manifest", f"{kind} split leakage for {key!r}: {mapping[key]} vs {split}")
        mapping[key] = split

    for record in records:
        sample_id, source_id, split = record["sample_id"], record["source_id"], record["split"]
        if sample_id in samples:
            _fail("manifest", f"duplicate sample_id {sample_id!r}")
        samples[sample_id] = record
        for identity in [sample_id, source_id, *record["lineage"]["parent_ids"]]:
            claim(identities, identity, split, "source/parent")
        for key in ("lr", "hr"):
            claim(images, record[key]["sha256"], split, "duplicate image content")
        if "sequence_id" in record:
            claim(sequences, record["sequence_id"], split, "sequence")
        source_hash = record["provenance"]["source_manifest_sha256"]
        if source_id in sources and sources[source_id] != source_hash:
            _fail("manifest", f"conflicting immutable source manifests for {source_id!r}")
        sources[source_id] = source_hash
        for key in (
            "lr",
            "hr",
            "backward_uv",
            "geometry_valid",
            "correspondence_valid",
            "photometric_compatible",
            "reactive",
            "z_current_m",
            "z_pred_prev_m",
            "surface_id",
            "visible_previous",
            "disocclusion",
        ):
            if key not in record:
                continue
            ref = record[key]
            descriptor = (ref["dtype"], tuple(ref["shape"]), ref["sha256"])
            if ref["path"] in array_paths and array_paths[ref["path"]] != descriptor:
                _fail("manifest", f"conflicting array descriptors for {ref['path']!r}")
            array_paths[ref["path"]] = descriptor
    for record in records:
        for parent in record["lineage"]["parent_ids"]:
            if parent in samples and samples[parent]["source_id"] != record["source_id"]:
                _fail("manifest", "derived samples must retain the known parent's source_id")
    return document
