"""Bounded checkpoint-backed CPU inference for the selected spatial models.

The caller supplies trusted full configuration, training manifest, protocol
SHA256 and A027 checkpoint BODY SHA256 identities. Checksums bind bytes; they
do not authenticate a source or certify training quality. A single bounded
checkpoint read is hashed and decoded through a private immutable snapshot, so
replacement of the source path cannot change the state whose identity is used.
No pickle, acquired weights, executable training imports or automatic fallback
are involved. Only Plain24-R/Res16x3-R native 2x/4x CPU FP32 are supported.

Input color, exposure and CHW/NCHW layout must be declared explicitly. A
separate, trusted SampleRecord-v1 input manifest binds every input sample's
actual canonical FP32 bytes. It may describe unseen validation/test originals;
it is never relabeled as the checkpoint's training data. Values must already be
linear-sRGB/D65 RGB in [0, 1]. Predictions stay unclipped in the same domain.

Tiling preserves the global LR grid, native shuffle phase and per-layer global
replication borders. Each core is read with exactly the model's receptive-field
halo (4 LR pixels for Plain24-R, 8 for Res16x3-R), truncated only at global edges.
Matching global HR coordinates select and place the core. This is the same
mathematical computation as full inference; CPU FP32 convolution implementation
or operation-order differences need not be bit identical across tile shapes.

Allocation/work bounds are checked before copying input or allocating output:
at most 16 samples, 1,048,576 LR pixels, 4,194,304 output pixels, 65,536 input
pixels in any model call, 262,144 summed halo-expanded pixels and 1,024 tiles.
These are bounded research limits, not a full-resolution production service.
The caller must serialize mutations of input tensors and this predictor. Model
construction preserves CPU RNG using fork_rng(devices=[]); inference changes no
thread, determinism, precision or default-device settings. No GPU is probed.
"""

from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
import hashlib
import hmac
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile

import numpy as np

from repixel.data.manifests import content_digest, validate_manifest
from repixel.training.checkpoint import MAX_CHECKPOINT_BYTES, load_checkpoint


PROTOCOL_ID = "ReplicateResidual-SDR-v1"
COLOR_PROFILE = "linear_srgb_d65_sdr_v1"
RECIPE_ID = "spatial-mse-plumbing-v1"
MAX_JSON_BYTES = 4 * 1024 * 1024
MAX_BATCH_SIZE = 16
MAX_INPUT_PIXELS = 1_048_576
MAX_OUTPUT_PIXELS = 4_194_304
MAX_PATCH_PIXELS = 65_536
MAX_WORK_PIXELS = 262_144
MAX_TILES = 1024
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_MAGIC = b"REPIXEL-CKPT-1\n"
_HEADER_SIZE = len(_MAGIC) + 65
_HALOS = {"Plain24-R": 4, "Res16x3-R": 8}

__all__ = [
    "SpatialPredictor",
    "canonical_json_hash",
    "load_json_document",
    "load_raw_input",
    "load_spatial_checkpoint",
    "validate_config",
    "write_prediction",
]


def _fail(message):
    raise ValueError(f"spatial inference: {message}")


def _torch():
    try:
        import torch
    except ModuleNotFoundError as error:
        if error.name != "torch":
            raise
        raise ImportError(
            "spatial inference requires optional PyTorch; install repixel[train]"
        ) from error
    return torch


def _keys(value, expected, name):
    if type(value) is not dict or set(value) != set(expected):
        _fail(f"{name} must contain exactly {sorted(expected)}")


def _integer(value, name, minimum=1, maximum=(1 << 63) - 1):
    if type(value) is not int or not minimum <= value <= maximum:
        _fail(f"{name} must be an integer in [{minimum}, {maximum}]")
    return value


def _number(value, name, minimum=0, *, positive=False):
    if type(value) not in (int, float):
        _fail(f"{name} must be a finite number")
    try:
        valid = math.isfinite(value) and value >= minimum and (not positive or value > 0)
    except OverflowError:
        valid = False
    if not valid:
        _fail(f"{name} must be finite and {'positive' if positive else f'>= {minimum}'}")
    return value


def _digest(value, name):
    if type(value) is not str or not _SHA256.fullmatch(value):
        _fail(f"{name} must be a lowercase SHA256 digest")
    return value


def _scale(value):
    if type(value) is not int or value not in (2, 4):
        _fail("unsupported scale: only native integer 2 or 4 is supported")
    return value


def _device(value):
    if type(value) is not str or value != "cpu":
        _fail("unsupported device: CPU only; no automatic fallback")


def _equal(actual, expected, name):
    """Compare complete JSON trees, including bool/int and int/float types."""
    if type(actual) is not type(expected):
        _fail(f"{name} has the wrong JSON type")
    if type(expected) is dict:
        _keys(actual, expected, name)
        for key in expected:
            _equal(actual[key], expected[key], f"{name}.{key}")
    elif type(expected) is list:
        if len(actual) != len(expected):
            _fail(f"{name} has the wrong length")
        for index, (left, right) in enumerate(zip(actual, expected, strict=True)):
            _equal(left, right, f"{name}[{index}]")
    elif actual != expected:
        _fail(f"{name} differs from the supported/trusted identity")


def _json_bytes(document):
    nodes = 0

    def visit(value, depth):
        nonlocal nodes
        nodes += 1
        if depth > 32 or nodes > 50_000:
            _fail("JSON structure budget exceeded")
        if value is None or type(value) is bool:
            return
        if type(value) is str:
            if len(value) > 65_536:
                _fail("JSON string budget exceeded")
        elif type(value) is int:
            if abs(value).bit_length() > 64:
                _fail("JSON integer exceeds 64-bit magnitude")
        elif type(value) is float:
            if not math.isfinite(value):
                _fail("JSON requires finite numbers")
        elif type(value) is list:
            for item in value:
                visit(item, depth + 1)
        elif type(value) is dict:
            for key, item in value.items():
                if type(key) is not str:
                    _fail("JSON object keys must be strings")
                visit(key, depth + 1)
                visit(item, depth + 1)
        else:
            _fail("metadata must contain only JSON values")

    visit(document, 0)
    raw = json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    if len(raw) > MAX_JSON_BYTES:
        _fail("JSON byte budget exceeded")
    return raw


def canonical_json_hash(document):
    """Hash bounded sorted compact UTF-8 JSON with no final newline."""
    return hashlib.sha256(_json_bytes(document)).hexdigest()


def _local_path(path):
    if not isinstance(path, (str, os.PathLike)):
        _fail("expected an explicit local path")
    path = Path(path)
    if "://" in str(path) or any(ord(char) < 32 for char in str(path)):
        _fail("expected a local path without control characters")
    return path


def _read_fd(fd, *, maximum, expected=None):
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            _fail("input must be a regular file, not a link or special file")
        if not 0 < info.st_size <= maximum:
            _fail("input file exceeds its size bound or is empty")
        if expected is not None and info.st_size != expected:
            _fail("raw FP32 file size differs from its declared shape")
        raw = stream.read(maximum + 1)
    if len(raw) > maximum or (expected is not None and len(raw) != expected):
        _fail("input file changed size or exceeds its size bound")
    return raw


def _read_regular(path, maximum):
    fd = os.open(_local_path(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    return _read_fd(fd, maximum=maximum)


def load_json_document(path):
    """Read bounded local JSON, rejecting links, duplicates and excessive nesting.

    Paths to trusted configuration/manifest files may have caller-controlled
    parent directories. The final file must be regular and is opened NOFOLLOW.
    Raw array paths use the stricter root-relative, component-wise loader below.
    """
    raw = _read_regular(path, MAX_JSON_BYTES)
    depth = tokens = 0
    quoted = escaped = False
    for byte in raw:
        if quoted:
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 34:
                quoted = False
        elif byte == 34:
            quoted = True
        elif byte in (123, 91):
            depth += 1
            tokens += 1
        elif byte in (125, 93):
            depth -= 1
        elif byte in (44, 58):
            tokens += 1
        if not 0 <= depth <= 32 or tokens > 100_000:
            _fail("JSON structure budget exceeded before parsing")
    if quoted or depth:
        _fail("truncated JSON")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                _fail("duplicate JSON key")
            result[key] = value
        return result

    try:
        document = json.loads(raw, object_pairs_hook=pairs)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("spatial inference: invalid JSON") from error
    if type(document) is not dict:
        _fail("JSON document must be an object")
    _json_bytes(document)
    return document


def validate_config(config, *, expected_protocol_hash):
    """Independently validate the complete A037 MSE plumbing configuration.

    This function does not import executable training code, allocate model
    parameters or treat the MSE recipe as the deferred S1/L1 experiment.
    """
    _digest(expected_protocol_hash, "expected_protocol_hash")
    _json_bytes(config)
    _keys(
        config,
        {
            "schema_version",
            "recipe_id",
            "protocol",
            "model",
            "engine",
            "optimizer",
            "seed",
            "reproducibility",
            "data",
        },
        "config",
    )
    _equal(config["schema_version"], 1, "config.schema_version")
    _equal(config["recipe_id"], RECIPE_ID, "config.recipe_id")
    _equal(
        config["protocol"],
        {
            "id": PROTOCOL_ID,
            "sha256": expected_protocol_hash,
            "color_profile": COLOR_PROFILE,
            "exposure": 1.0,
        },
        "config.protocol",
    )
    model_config = config["model"]
    _keys(
        model_config,
        {"schema_version", "architecture", "protocol", "scale", "parameter_count", "settings"},
        "config.model",
    )
    architecture = model_config["architecture"]
    if type(architecture) is not str or architecture not in _HALOS:
        _fail("unsupported model architecture; expected Plain24-R or Res16x3-R")
    scale = _scale(model_config["scale"])
    if architecture == "Plain24-R":
        from repixel.models.spatial.cnn import default_config
    else:
        from repixel.models.spatial.residual import default_config
    _equal(model_config, default_config(scale), "config.model")
    engine = config["engine"]
    _keys(
        engine,
        {
            "device",
            "precision",
            "loss",
            "batch_size",
            "accumulation_steps",
            "max_steps",
            "max_wall_seconds",
        },
        "config.engine",
    )
    for key, value in {"device": "cpu", "precision": "fp32", "loss": "mse"}.items():
        _equal(engine[key], value, f"config.engine.{key}")
    for key in ("batch_size", "accumulation_steps"):
        _integer(engine[key], f"config.engine.{key}", 1, 16)
    _integer(engine["max_steps"], "config.engine.max_steps", 0, 512)
    if _number(engine["max_wall_seconds"], "config.engine.max_wall_seconds") > 3600:
        _fail("config.engine.max_wall_seconds exceeds the recipe bound")
    optimizer = config["optimizer"]
    _keys(optimizer, {"name", "lr", "betas", "eps", "weight_decay", "amsgrad"}, "config.optimizer")
    for key, value in {
        "name": "Adam",
        "betas": [0.9, 0.999],
        "weight_decay": 0.0,
        "amsgrad": False,
    }.items():
        _equal(optimizer[key], value, f"config.optimizer.{key}")
    for key, maximum in (("lr", 0.1), ("eps", 0.01)):
        if (
            type(optimizer[key]) is not float
            or _number(optimizer[key], f"config.optimizer.{key}", positive=True) > maximum
        ):
            _fail(f"config.optimizer.{key} is outside the float recipe bound")
    _integer(config["seed"], "config.seed", 0, 2**32 - 1)
    _equal(
        config["reproducibility"], {"threads": 1, "deterministic": True}, "config.reproducibility"
    )
    data = config["data"]
    _keys(data, {"split", "order", "epochs", "input_batch_size", "format"}, "config.data")
    for key, value in {
        "split": "train",
        "order": "sample_id_ascending",
        "format": "raw-c-order-v1",
    }.items():
        _equal(data[key], value, f"config.data.{key}")
    for key, maximum in (("epochs", 1024), ("input_batch_size", 64)):
        _integer(data[key], f"config.data.{key}", 1, maximum)
    return deepcopy(config)


def _manifest(document, expected_hash, scale, *, training=False):
    _digest(expected_hash, "expected_manifest_hash")
    if not hmac.compare_digest(canonical_json_hash(document), expected_hash):
        _fail("manifest differs from trusted expected manifest hash")
    validate_manifest(document)
    if training and not any(record["split"] == "train" for record in document["records"]):
        _fail("checkpoint manifest must include the configured train split")
    for record in document["records"]:
        if record["protocol_id"] != PROTOCOL_ID or record["scale"] != scale:
            _fail("manifest protocol/scale differs from the selected spatial model")
        # A024 descriptors are retained by A037, including the uncropped source
        # HR content identity. Inference never claims to have read that HR here.
        metadata = record.get("metadata")
        source = metadata.get("source_manifest") if type(metadata) is dict else None
        if type(source) is not dict:
            _fail("manifest must retain metadata.source_manifest provenance")
        if canonical_json_hash(source) != record["provenance"]["source_manifest_sha256"]:
            _fail("embedded source manifest hash mismatch")
        for key in ("source_id", "seed", "generator", "color_profile", "exposure"):
            _equal(source.get(key), record[key], f"source_manifest.{key}")
        _equal(source.get("schema_version"), 1, "source_manifest.schema_version")
        for key in ("origin", "license", "attribution", "no_external_assets"):
            _equal(source.get(key), record["provenance"][key], f"source_manifest.{key}")
        _keys(source.get("content_sha256"), {"hr"}, "source_manifest.content_sha256")
        _digest(source["content_sha256"]["hr"], "source_manifest.content_sha256.hr")
    return deepcopy(document)


def _shape(shape, layout, scale):
    if type(layout) is not str or layout not in ("CHW", "NCHW"):
        _fail("layout must be explicitly CHW or NCHW")
    if len(shape) != (3 if layout == "CHW" else 4) or any(d <= 0 for d in shape):
        _fail("shape must match the declared nonempty CHW/NCHW layout")
    batch, channels, height, width = (1, *shape) if layout == "CHW" else shape
    if channels != 3:
        _fail("input must have exactly three RGB channels")
    if batch > MAX_BATCH_SIZE or batch * height * width > MAX_INPUT_PIXELS:
        _fail("input shape exceeds the allocation budget")
    if batch * height * width * scale**2 > MAX_OUTPUT_PIXELS:
        _fail("output shape exceeds the allocation budget")
    return batch, height, width


def _geometry(batch, height, width, scale, halo, tile_size):
    if tile_size is None:
        core_height, core_width = height, width
    elif type(tile_size) is int:
        core_height = core_width = _integer(tile_size, "tile_size")
    elif type(tile_size) is tuple and len(tile_size) == 2:
        core_height, core_width = (_integer(v, "tile_size coordinate") for v in tile_size)
    else:
        _fail("tile_size must be None, a positive integer or a pair of positive integers")
    grid = ((height + core_height - 1) // core_height, (width + core_width - 1) // core_width)
    if math.prod(grid) > MAX_TILES:
        _fail("tiling exceeds the tile-count budget")
    tiles = []
    work_pixels = 0
    for y0 in range(0, height, core_height):
        y1 = min(y0 + core_height, height)
        for x0 in range(0, width, core_width):
            x1 = min(x0 + core_width, width)
            ry0, rx0 = max(0, y0 - halo), max(0, x0 - halo)
            ry1, rx1 = min(height, y1 + halo), min(width, x1 + halo)
            pixels = batch * (ry1 - ry0) * (rx1 - rx0)
            work_pixels += pixels
            if pixels > MAX_PATCH_PIXELS or work_pixels > MAX_WORK_PIXELS:
                _fail("halo-expanded model work exceeds its budget; use bounded input/tile sizes")
            tiles.append(
                {
                    "core_lr_yxyx": [y0, x0, y1, x1],
                    "read_lr_yxyx": [ry0, rx0, ry1, rx1],
                    "crop_patch_hr_yxyx": [
                        (y0 - ry0) * scale,
                        (x0 - rx0) * scale,
                        (y1 - ry0) * scale,
                        (x1 - rx0) * scale,
                    ],
                    "write_hr_yxyx": [y0 * scale, x0 * scale, y1 * scale, x1 * scale],
                }
            )
    return {
        "mode": "full" if tile_size is None else "tiles",
        "core_size_lr": [core_height, core_width],
        "required_halo_lr": halo,
        "grid": list(grid),
        "tile_count": len(tiles),
        "evaluated_lr_pixels_including_halos": work_pixels,
        "tiles": tiles,
    }


def _state_digest(model, state):
    torch = _torch()
    expected = model.state_dict()
    if type(state) not in (dict, OrderedDict) or state.keys() != expected.keys():
        _fail("checkpoint model state keys differ from the selected architecture")
    digest = hashlib.sha256()
    for key, reference in expected.items():
        value = state[key]
        if type(value) is not torch.Tensor or value.layout != torch.strided:
            _fail(f"model state {key} must be an ordinary dense tensor")
        if value.device.type != "cpu" or value.dtype != torch.float32:
            _fail(f"model state {key} must already be CPU FP32; casting is forbidden")
        if value.shape != reference.shape:
            _fail(f"model state {key} shape mismatch")
        if not bool(torch.isfinite(value).all()):
            _fail(f"model state {key} contains nonfinite weights")
        digest.update(_json_bytes({"name": key, "dtype": "<f4", "shape": list(value.shape)}))
        digest.update(b"\n")
        digest.update(value.detach().contiguous().numpy().tobytes(order="C"))
    metadata = getattr(state, "_metadata", None)
    if metadata is not None and metadata != getattr(expected, "_metadata", None):
        _fail("model state metadata differs from the selected architecture")
    return digest.hexdigest()


def load_spatial_checkpoint(
    path,
    *,
    expected_config,
    expected_manifest,
    expected_protocol_hash,
    expected_checkpoint_hash,
    device="cpu",
):
    """Load only the exact trusted A027 body/config/manifest/protocol identity.

    The returned predictor owns its evaluated model; no optimizer/RNG state is
    applied. Unsupported devices reject before checkpoint IO or construction.
    """
    _device(device)
    if sys.byteorder != "little":
        _fail("this FP32 raw/checkpoint inference path requires a little-endian host")
    _digest(expected_checkpoint_hash, "expected_checkpoint_hash")
    config = validate_config(expected_config, expected_protocol_hash=expected_protocol_hash)
    config_hash = canonical_json_hash(config)
    manifest_hash = canonical_json_hash(expected_manifest)
    manifest = _manifest(expected_manifest, manifest_hash, config["model"]["scale"], training=True)
    raw = _read_regular(path, MAX_CHECKPOINT_BYTES)
    if len(raw) <= _HEADER_SIZE or not raw.startswith(_MAGIC) or raw[_HEADER_SIZE - 1] != 10:
        _fail("unknown checkpoint format/version")
    actual_hash = hashlib.sha256(raw[_HEADER_SIZE:]).hexdigest()
    if not hmac.compare_digest(actual_hash, expected_checkpoint_hash):
        _fail("checkpoint body differs from trusted expected_checkpoint_hash")
    if not hmac.compare_digest(raw[len(_MAGIC) : _HEADER_SIZE - 1], actual_hash.encode("ascii")):
        _fail("checkpoint recorded checksum mismatch")
    with tempfile.TemporaryDirectory(prefix="repixel-inference-checkpoint-") as private:
        snapshot = Path(private) / "state.ckpt"
        with snapshot.open("xb") as stream:
            stream.write(raw)
        payload = load_checkpoint(
            snapshot, expected_config_hash=config_hash, expected_manifest_hash=manifest_hash
        )
    _equal(payload["config"], config, "checkpoint.config")
    _equal(payload["manifest"], manifest, "checkpoint.manifest")
    if payload["protocol_hash"] != expected_protocol_hash:
        _fail("checkpoint protocol hash differs from the trusted protocol")
    expected_sources = {
        r["source_id"]: r["provenance"]["source_manifest_sha256"] for r in manifest["records"]
    }
    _equal(payload["source_hashes"], expected_sources, "checkpoint.source_hashes")
    if payload["completed_steps"] > config["engine"]["max_steps"]:
        _fail("checkpoint completed_steps exceeds its declared configuration")
    torch = _torch()
    if config["model"]["architecture"] == "Plain24-R":
        from repixel.models.spatial.cnn import build_model
    else:
        from repixel.models.spatial.residual import build_model
    with torch.random.fork_rng(devices=[]):
        model = build_model(config["model"])
    state_hash = _state_digest(model, payload["model"])
    model.load_state_dict(payload["model"], strict=True)
    model.eval().requires_grad_(False)
    identity = {
        "body_sha256": actual_hash,
        "config_sha256": config_hash,
        "model_config_sha256": canonical_json_hash(config["model"]),
        "checkpoint_manifest_sha256": manifest_hash,
        "protocol_sha256": expected_protocol_hash,
        "checkpoint_source_hashes": expected_sources,
        "training_split": config["data"]["split"],
        "completed_steps": payload["completed_steps"],
        "lineage": deepcopy(payload["lineage"]),
        "model_state_sha256": state_hash,
    }
    return SpatialPredictor(model, config["model"], identity, device, state_hash)


class SpatialPredictor:
    """Use :func:`load_spatial_checkpoint` to construct a verified predictor.

    ``predict`` returns ``(CPU FP32 tensor, JSON record)`` in the declared input
    layout. A copied input snapshot is hashed and evaluated without autograd.
    Do not mutate private model state; changes are rejected before prediction.
    """

    def __init__(self, model, model_config, identity, device, state_hash):
        self._model = model
        self._model_config = deepcopy(model_config)
        self._identity = deepcopy(identity)
        self._device = device
        self._state_hash = state_hash

    @property
    def checkpoint_identity(self):
        return deepcopy(self._identity)

    @property
    def model_config(self):
        return deepcopy(self._model_config)

    def predict(
        self,
        rgb,
        *,
        layout,
        scale,
        color_profile,
        exposure,
        input_manifest,
        expected_input_manifest_hash,
        sample_ids,
        tile_size=None,
    ):
        """Predict exact-geometry tiles or a full image under explicit contracts.

        Each ``sample_ids`` entry identifies one CHW sample in the input
        manifest, in batch order. Both their shapes and canonical content hashes
        must match the tensor. No input/weight dtype conversion is permitted.
        """
        torch = _torch()
        if torch.is_autocast_enabled("cpu"):
            _fail("CPU autocast is unsupported; explicit FP32 execution is required")
        scale = _scale(scale)
        if scale != self._model_config["scale"]:
            _fail("requested scale differs from the checkpoint's native scale")
        if type(color_profile) is not str or color_profile != COLOR_PROFILE:
            _fail("unsupported color profile; explicit linear_srgb_d65_sdr_v1 is required")
        if _number(exposure, "exposure") != 1:
            _fail("exposure must already be 1.0; no exposure conversion is performed")
        if type(rgb) is not torch.Tensor or rgb.layout != torch.strided:
            _fail("input must be an ordinary dense PyTorch tensor")
        if rgb.device.type != "cpu" or rgb.dtype != torch.float32:
            _fail("input must already be CPU FP32; no implicit cast or device transfer")
        batch, height, width = _shape(tuple(rgb.shape), layout, scale)
        geometry = _geometry(
            batch, height, width, scale, _HALOS[self._model_config["architecture"]], tile_size
        )
        manifest = _manifest(input_manifest, expected_input_manifest_hash, scale)
        if (
            type(sample_ids) not in (list, tuple)
            or len(sample_ids) != batch
            or any(type(v) is not str for v in sample_ids)
        ):
            _fail("sample_ids must explicitly name every input in batch order")
        if len(set(sample_ids)) != len(sample_ids):
            _fail("sample_ids must be distinct within one input batch")
        records = {r["sample_id"]: r for r in manifest["records"]}
        if any(sample_id not in records for sample_id in sample_ids):
            _fail("input sample identity is absent from its manifest")
        selected = [records[sample_id] for sample_id in sample_ids]
        if any(r["lr"]["shape"] != [3, height, width] for r in selected):
            _fail("input shape differs from its sample manifest")
        if _state_digest(self._model, self._model.state_dict()) != self._state_hash:
            _fail("loaded model weights changed after checkpoint verification")
        with torch.inference_mode():
            value = rgb.detach().clone(memory_format=torch.contiguous_format)
            value = value.unsqueeze(0) if layout == "CHW" else value
            if not bool(torch.isfinite(value).all()) or bool(((value < 0) | (value > 1)).any()):
                _fail("input must contain finite linear SDR RGB values in [0, 1]")
            input_hashes = []
            for sample, record in zip(value, selected, strict=True):
                raw = sample.numpy().tobytes(order="C")
                digest = content_digest(raw, dtype="<f4", shape=tuple(sample.shape))
                if digest != record["lr"]["sha256"]:
                    _fail("input content hash differs from the declared sample identity")
                input_hashes.append(digest)
            self._model.eval()
            output = torch.empty(
                (batch, 3, height * scale, width * scale), device="cpu", dtype=torch.float32
            )
            for tile in geometry["tiles"]:
                ry0, rx0, ry1, rx1 = tile["read_lr_yxyx"]
                cy0, cx0, cy1, cx1 = tile["crop_patch_hr_yxyx"]
                wy0, wx0, wy1, wx1 = tile["write_hr_yxyx"]
                patch = self._model(value[:, :, ry0:ry1, rx0:rx1])
                if (
                    patch.dtype != torch.float32
                    or patch.device.type != "cpu"
                    or tuple(patch.shape) != (batch, 3, (ry1 - ry0) * scale, (rx1 - rx0) * scale)
                ):
                    _fail("model output violated its FP32 CPU native-scale contract")
                if not bool(torch.isfinite(patch).all()):
                    _fail("model prediction contains nonfinite values")
                output[:, :, wy0:wy1, wx0:wx1] = patch[:, :, cy0:cy1, cx0:cx1]
            if layout == "CHW":
                output = output[0]
            raw = output.numpy().tobytes(order="C")
        record = {
            "schema_version": 1,
            "checkpoint": deepcopy(self._identity),
            "model": deepcopy(self._model_config),
            "input": {
                "shape": list(rgb.shape),
                "layout": layout,
                "dtype": "<f4",
                "channel_order": "RGB",
                "color_profile": color_profile,
                "exposure": exposure,
                "range": [0.0, 1.0],
                "manifest_sha256": expected_input_manifest_hash,
                "sample_ids": list(sample_ids),
                "sample_content_sha256": input_hashes,
                "samples": [
                    {
                        "sample_id": r["sample_id"],
                        "source_id": r["source_id"],
                        "source_manifest_sha256": r["provenance"]["source_manifest_sha256"],
                        "split": r["split"],
                    }
                    for r in selected
                ],
            },
            "output": {
                "shape": list(output.shape),
                "layout": layout,
                "dtype": "<f4",
                "channel_order": "RGB",
                "color_profile": color_profile,
                "exposure": exposure,
                "range_policy": "unclipped",
                "format": "raw-c-order-v1",
                "raw_sha256": hashlib.sha256(raw).hexdigest(),
                "content_sha256": content_digest(raw, dtype="<f4", shape=tuple(output.shape)),
                "minimum": float(output.min()),
                "maximum": float(output.max()),
            },
            "execution": {
                "requested_device": self._device,
                "actual_device": "cpu",
                "fallback": None,
                "mode": "eval/inference_mode",
                "torch_version": str(torch.__version__),
                "threads": torch.get_num_threads(),
                "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
                "cpu_rng_preserved": True,
            },
            "tiling": geometry,
        }
        return output, record


def load_raw_input(root, manifest, *, expected_manifest_hash, sample_id, scale):
    """Read exactly one manifested raw little-endian CHW FP32 input.

    Every relative path component is opened NOFOLLOW beneath an already-open
    trusted root directory. No header, NumPy/Pickle decoder or guessed dtype is
    used. Shape/allocation bounds and exact byte length are checked first.
    """
    scale = _scale(scale)
    document = _manifest(manifest, expected_manifest_hash, scale)
    records = [r for r in document["records"] if r["sample_id"] == sample_id]
    if len(records) != 1:
        _fail("sample_id is absent from the input manifest")
    ref = records[0]["lr"]
    shape = tuple(ref["shape"])
    _shape(shape, "CHW", scale)
    expected = math.prod(shape) * 4
    parts = PurePosixPath(ref["path"]).parts
    directory = os.open(_local_path(root), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        raw = _read_fd(fd, maximum=expected, expected=expected)
    finally:
        os.close(directory)
    if content_digest(raw, dtype="<f4", shape=shape) != ref["sha256"]:
        _fail("raw input content hash mismatch")
    array = np.frombuffer(raw, dtype="<f4").reshape(shape)
    if not np.isfinite(array).all() or np.any(array < 0) or np.any(array > 1):
        _fail("raw input must contain finite linear SDR values in [0, 1]")
    return _torch().from_numpy(array.copy(order="C"))


def write_prediction(directory, prediction, record):
    """Create a new output directory with unclipped prediction.f32/result.json.

    An existing directory is never reused. The record is checked against the
    exact tensor before writing. An interrupted write may leave the newly
    created directory incomplete; no preexisting destination is overwritten.
    """
    torch = _torch()
    if (
        type(prediction) is not torch.Tensor
        or prediction.device.type != "cpu"
        or prediction.dtype != torch.float32
        or prediction.layout != torch.strided
    ):
        _fail("prediction must be a dense CPU FP32 tensor")
    if type(record) is not dict or type(record.get("output")) is not dict:
        _fail("prediction record is required")
    output = record["output"]
    layout = output.get("layout")
    if layout not in ("CHW", "NCHW") or prediction.ndim != (3 if layout == "CHW" else 4):
        _fail("prediction shape differs from its declared layout")
    shape = (1, *prediction.shape) if layout == "CHW" else tuple(prediction.shape)
    if (
        any(d <= 0 for d in shape)
        or shape[0] > MAX_BATCH_SIZE
        or shape[1] != 3
        or prediction.numel() // 3 > MAX_OUTPUT_PIXELS
    ):
        _fail("prediction exceeds the output allocation bound")
    if list(prediction.shape) != output.get("shape") or output.get("range_policy") != "unclipped":
        _fail("prediction differs from its output record")
    if not bool(torch.isfinite(prediction).all()):
        _fail("prediction must be finite")
    raw = prediction.detach().contiguous().numpy().tobytes(order="C")
    if hashlib.sha256(raw).hexdigest() != output.get("raw_sha256") or content_digest(
        raw, dtype="<f4", shape=tuple(prediction.shape)
    ) != output.get("content_sha256"):
        _fail("prediction content differs from its output record")
    encoded = _json_bytes(record) + b"\n"
    directory = _local_path(directory)
    directory.mkdir(mode=0o700)
    for name, content in (("prediction.f32", raw), ("result.json", encoded)):
        with (directory / name).open("xb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    return {
        "prediction": str(directory / "prediction.f32"),
        "record": str(directory / "result.json"),
    }
