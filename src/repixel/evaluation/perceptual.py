"""Optional, explicitly provisioned LPIPS adapter; never acquires any assets.

Import and unavailable reporting need only the standard library. Real use needs
an approved local complete state NPZ, exact provider source/runtime bindings,
and all optional dependencies. See ``evaluation/perceptual_protocol.md``.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import importlib
from importlib import metadata
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import zipfile

PROTOCOL = "LPIPS-Alex-v0.1-LinearSDR-to-sRGB-v1"
CONSTRUCTION = "lpips014-alex-random-shell-strict-npz-v1"
WEIGHT_FORMAT = "lpips-alex-v0.1-full-state-npz-v1"
MAX_WEIGHT_BYTES = 16 * 1024 * 1024
MAX_PIXELS = 65_536
MAX_DIMENSION = 512
MIN_DIMENSION = 32
MAX_CPU_THREADS = 4
# The reviewed repository register has no acquired/approved pretrained assets.
# A caller's approval field cannot activate an artifact. Adding a digest here
# requires a reviewed register change as well as independent adapter acceptance.
LICENSE_REGISTER_SHA256 = "a928de76ebe95532073af998a25f01076562eae09206836489a531dfeabcb3f7"
_APPROVED_MANIFEST_SHA256 = frozenset()
_PACKAGES = ("numpy", "torch", "torchvision", "lpips", "scipy", "tqdm")
_SOURCE_FILES = {
    "lpips/lpips.py": "lpips",
    "lpips/pretrained_networks.py": "lpips",
    "torchvision/models/alexnet.py": "torchvision",
    "torchvision/models/_utils.py": "torchvision",
}
_STATE_SHAPES = {
    "scaling_layer.shift": (1, 3, 1, 1),
    "scaling_layer.scale": (1, 3, 1, 1),
}
for _slice, _layer, _out, _in, _kernel in (
    (1, 0, 64, 3, 11),
    (2, 3, 192, 64, 5),
    (3, 6, 384, 192, 3),
    (4, 8, 256, 384, 3),
    (5, 10, 256, 256, 3),
):
    _STATE_SHAPES[f"net.slice{_slice}.{_layer}.weight"] = (_out, _in, _kernel, _kernel)
    _STATE_SHAPES[f"net.slice{_slice}.{_layer}.bias"] = (_out,)
for _index, _channels in enumerate((64, 192, 384, 256, 256)):
    for _prefix in (f"lin{_index}", f"lins.{_index}"):
        _STATE_SHAPES[f"{_prefix}.model.1.weight"] = (1, _channels, 1, 1)


@dataclass(frozen=True)
class LocalLPIPSWeights:
    """A local full-state NPZ and its artifact-specific reviewed declaration.

    No declaration or file is supplied by default. A caller declaration cannot
    override the repository's approved-manifest digest allowlist (currently
    empty). The manifest is copied and validated at use, then returned with its
    digest. The independently reviewed source allowlist is the trust boundary.
    """

    path: str | Path
    provenance: dict


class _Unavailable(Exception):
    pass


def _versions():
    result = {}
    for name in _PACKAGES:
        try:
            result[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            result[name] = None
    return result


def _record():
    versions = _versions()
    missing = [name for name, version in versions.items() if version is None]
    return {
        "schema_version": 1,
        "implementation": "repixel.optional.lpips.v1",
        "available": False,
        "status": "unavailable",
        "reason": "approved_weights_missing",
        "value": None,
        "metric": {
            "name": "LPIPS",
            "version": "0.1",
            "network": "alex",
            "package": "lpips",
            "required_package_version": "0.1.4",
            "spatial": False,
            "unit": "distance",
            "direction": "lower_is_more_similar",
            "interpretation": "diagnostic_only_not_perceptual_validity_or_quality_evidence",
        },
        "protocol": {
            "id": PROTOCOL,
            "device": "cpu",
            "precision": "float32",
            "batch_size": 1,
            "aggregation": "single_image_provider_scalar_no_dataset_aggregation",
            "construction": CONSTRUCTION,
            "network_access": "none",
            "weight_selection": "explicit_complete_local_state_only",
            "repository_weight_policy": "no_approved_pretrained_artifacts",
            "license_register_sha256": LICENSE_REGISTER_SHA256,
            "provider_input": "NCHW_encoded_sRGB_RGB_minus_one_to_one",
            "provider_normalize_argument": False,
            "provider_scaling": "LPIPS_v0.1_internal_scaling_layer_retained",
            "resize": "none",
            "quantization": "none",
            "max_input_pixels": MAX_PIXELS,
            "max_input_dimension": MAX_DIMENSION,
            "min_retained_dimension": MIN_DIMENSION,
            "max_cpu_threads": MAX_CPU_THREADS,
        },
        "dependencies": versions,
        "missing_dependencies": missing,
        "weights": None,
        "contracts": None,
        "preprocessing": None,
        "observed_values": None,
    }


def _unavailable(record, reason):
    record.update(available=False, status="unavailable", reason=reason, value=None)
    return record


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 4096


def _digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def _artifact(item, *, maximum):
    if not isinstance(item, dict):
        return False
    return (
        all(
            _text(item.get(key))
            for key in ("artifact_id", "source_url", "license", "license_evidence", "attribution")
        )
        and _digest(item.get("sha256"))
        and type(item.get("byte_size")) is int
        and 0 < item["byte_size"] <= maximum
    )


def _manifest(weights):
    if type(weights) is not LocalLPIPSWeights or not isinstance(weights.provenance, dict):
        raise _Unavailable("invalid_weights_provenance")
    try:
        body = json.dumps(
            weights.provenance, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        manifest = json.loads(body)
    except (TypeError, ValueError, RecursionError):
        raise _Unavailable("invalid_weights_provenance") from None
    if len(body.encode()) > 32_768 or not _artifact(manifest, maximum=MAX_WEIGHT_BYTES):
        raise _Unavailable("invalid_weights_provenance")
    if type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1:
        raise _Unavailable("invalid_weights_provenance")
    if manifest.get("format") != WEIGHT_FORMAT:
        raise _Unavailable("unsupported_weight_format")
    approval = manifest.get("approval")
    if (
        not isinstance(approval, dict)
        or approval.get("status") != "approved"
        or approval.get("intended_use") != "local_perceptual_evaluation"
        or approval.get("artifact_sha256") != manifest["sha256"]
        or not all(_text(approval.get(key)) for key in ("reviewer", "review_reference"))
    ):
        raise _Unavailable("weights_not_approved_for_evaluation")
    sources = manifest.get("sources")
    expected = {"backbone": "torchvision.alexnet.IMAGENET1K_V1", "calibration": "lpips.alex.v0.1"}
    if (
        not isinstance(sources, list)
        or len(sources) != 2
        or not all(_artifact(source, maximum=2**63 - 1) for source in sources)
        or not all(isinstance(source.get("role"), str) for source in sources)
        or {source.get("role"): source["artifact_id"] for source in sources} != expected
    ):
        raise _Unavailable("incomplete_weight_source_provenance")
    construction = manifest.get("construction")
    if (
        not isinstance(construction, dict)
        or construction.get("recipe") != CONSTRUCTION
        or not _text(construction.get("review_reference"))
        or not isinstance(construction.get("runtime_versions"), dict)
        or set(construction["runtime_versions"]) != set(_PACKAGES)
        or not all(_text(value) for value in construction["runtime_versions"].values())
        or not isinstance(construction.get("source_sha256"), dict)
        or set(construction["source_sha256"]) != set(_SOURCE_FILES)
        or not all(_digest(value) for value in construction["source_sha256"].values())
    ):
        raise _Unavailable("missing_no_download_construction_review")
    return manifest, hashlib.sha256(body.encode()).hexdigest()


def _local_bytes(path, maximum):
    """Read one bounded regular local file once, rejecting symlinks and FIFOs."""
    if not isinstance(path, (str, Path)) or "://" in str(path):
        raise _Unavailable("local_file_required")
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= maximum:
                raise _Unavailable("local_file_outside_size_or_type_limit")
            body = source.read(maximum + 1)
    except (OSError, ValueError):
        raise _Unavailable("local_file_unavailable") from None
    if not 0 < len(body) <= maximum:
        raise _Unavailable("local_file_outside_size_or_type_limit")
    return body


def _verify_provider_sources(manifest, versions):
    construction = manifest["construction"]
    if construction["runtime_versions"] != versions:
        raise _Unavailable("unreviewed_runtime_versions")
    for relative_path, package in _SOURCE_FILES.items():
        path = metadata.distribution(package).locate_file(relative_path)
        source = _local_bytes(path, 2 * 1024 * 1024)
        if hashlib.sha256(source).hexdigest() != construction["source_sha256"][relative_path]:
            raise _Unavailable("provider_source_hash_mismatch")


def _npz_state(body, np):
    """Decode bounded uncompressed NPY members; never deserialize pickle."""
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            members = archive.infolist()
            names = [member.filename for member in members]
            if (
                not 0 < len(members) <= 64
                or len(set(names)) != len(names)
                or set(names) != {key + ".npy" for key in _STATE_SHAPES}
                or sum(member.file_size for member in members) > MAX_WEIGHT_BYTES
                or any(
                    member.compress_type != zipfile.ZIP_STORED
                    or member.flag_bits & 1
                    or re.fullmatch(r"[A-Za-z0-9_.]+\.npy", member.filename) is None
                    for member in members
                )
            ):
                raise _Unavailable("invalid_weight_archive")
            state = {}
            for member in members:
                # Check the NPY header before np.load can allocate its declared shape.
                member_body = archive.read(member)
                stream = io.BytesIO(member_body)
                if np.lib.format.read_magic(stream) != (1, 0):
                    raise _Unavailable("unsupported_weight_array_format")
                shape, fortran, dtype = np.lib.format.read_array_header_1_0(stream)
                if (
                    dtype != np.dtype("<f4")
                    or fortran
                    or shape != _STATE_SHAPES[member.filename[:-4]]
                    or any(type(size) is not int for size in shape)
                    or math.prod(shape) * 4 != len(member_body) - stream.tell()
                ):
                    raise _Unavailable("invalid_weight_array")
                array = np.load(io.BytesIO(member_body), allow_pickle=False)
                if not np.isfinite(array).all():
                    raise _Unavailable("nonfinite_weight_array")
                state[member.filename[:-4]] = array
            return state
    except (ValueError, OSError, EOFError, zipfile.BadZipFile):
        raise _Unavailable("invalid_weight_archive") from None


def _construct(provider, torch, arrays):
    # Both flags matter. No provider checkpoint path or cache is consulted.
    if torch.get_default_dtype() != torch.float32:
        raise _Unavailable("global_default_dtype_not_float32")
    with torch.random.fork_rng(devices=[]), torch.device("cpu"):
        model = provider.LPIPS(
            pretrained=False,
            net="alex",
            version="0.1",
            lpips=True,
            spatial=False,
            pnet_rand=True,
            pnet_tune=False,
            use_dropout=True,
            model_path=None,
            eval_mode=True,
            verbose=False,
        ).to(device="cpu", dtype=torch.float32)
    expected = model.state_dict()
    if set(arrays) != set(expected) or any(
        tuple(arrays[key].shape) != tuple(tensor.shape) for key, tensor in expected.items()
    ):
        raise _Unavailable("incomplete_or_incompatible_model_state")
    state = {key: torch.from_numpy(value.copy()) for key, value in arrays.items()}
    model.load_state_dict(state, strict=True)
    # Alias keys (lin0 and lins.0) must not overwrite differing declared values.
    actual = model.state_dict()
    if any(not torch.equal(actual[key], value) for key, value in state.items()):
        raise _Unavailable("conflicting_or_modified_model_state")
    model.eval().requires_grad_(False)
    return model


def _load(record, weights):
    if weights is None:
        return _unavailable(record, "approved_weights_missing"), None, None
    try:
        manifest, digest = _manifest(weights)
        record["weights"] = {"manifest": manifest, "manifest_sha256": digest, "verified": False}
        if digest not in _APPROVED_MANIFEST_SHA256:
            raise _Unavailable("artifact_not_approved_in_repository_register")
        if record["missing_dependencies"]:
            raise _Unavailable("missing_optional_dependencies")
        if record["dependencies"]["lpips"] != "0.1.4":
            raise _Unavailable("unsupported_lpips_package_version")
        body = _local_bytes(weights.path, MAX_WEIGHT_BYTES)
        if (
            len(body) != manifest["byte_size"]
            or hashlib.sha256(body).hexdigest() != manifest["sha256"]
        ):
            raise _Unavailable("weight_size_or_hash_mismatch")
        _verify_provider_sources(manifest, record["dependencies"])
        np = importlib.import_module("numpy")
        arrays = _npz_state(body, np)
        torch = importlib.import_module("torch")
        record["protocol"]["observed_cpu_threads"] = torch.get_num_threads()
        if torch.get_num_threads() > MAX_CPU_THREADS:
            raise _Unavailable("cpu_thread_limit_exceeded")
        provider = importlib.import_module("lpips")
        model = _construct(provider, torch, arrays)
        record["weights"]["verified"] = True
    except _Unavailable as exc:
        return _unavailable(record, str(exc)), None, None
    except (ImportError, OSError, RuntimeError, TypeError, ValueError, AttributeError) as exc:
        record["provider_error_type"] = type(exc).__name__
        return _unavailable(record, "provider_load_failed"), None, None
    record.update(available=True, status="available", reason="measurement_not_requested")
    return record, model, torch


def perceptual_availability(*, weights=None):
    """Return JSON-safe readiness; validate/load only explicitly approved weights.

    Missing dependencies/weights never download or install anything. Successful
    readiness includes a strict loaded-state check, but ``value`` remains null
    with ``reason='measurement_not_requested'``. No global model cache exists.
    """
    record, _, _ = _load(_record(), weights)
    return record


def _encoded_tensor(image, np, *, clip):
    values = np.clip(image, 0.0, 1.0) if clip else image
    encoded = np.empty_like(values, dtype=np.float64)
    linear_part = values <= 0.0031308
    encoded[linear_part] = 12.92 * values[linear_part]
    encoded[~linear_part] = 1.055 * values[~linear_part] ** (1.0 / 2.4) - 0.055
    return np.ascontiguousarray((2.0 * encoded - 1.0)[None], dtype=np.float32)


def measure_lpips(
    reference,
    prediction,
    *,
    reference_contract,
    prediction_contract,
    weights=None,
    crop_border=0,
    overshoot="reject",
):
    """Measure one bounded pair with explicit A035 ImageContract declarations.

    Predictions remain unchanged. ``overshoot='reject'`` returns unavailable
    for retained values outside [0,1]; explicit ``'clip'`` records its different
    protocol setting. Linear RGB becomes encoded sRGB, then 2*x-1, on CPU.
    No resize or 8-bit quantization. Invalid image contracts raise TypeError or
    ValueError; unavailable providers/geometry yield a null value and reason.
    """
    if type(overshoot) is not str or overshoot not in ("reject", "clip"):
        raise ValueError("overshoot must be 'reject' or explicitly 'clip'")
    record = _record()
    try:
        np = importlib.import_module("numpy")
        from repixel.evaluation.spatial_metrics import _prepare
    except ImportError:
        return _unavailable(record, "missing_numpy")
    for value in (reference, prediction):
        if type(value) is np.ndarray and (
            value.size > 3 * MAX_PIXELS or any(size > MAX_DIMENSION for size in value.shape)
        ):
            return _unavailable(record, "input_exceeds_resource_limit")
    reference, prediction, spatial = _prepare(
        reference, prediction, reference_contract, prediction_contract, crop_border
    )
    record["contracts"] = spatial["contracts"]
    record["observed_values"] = spatial["observed_values"]
    record["preprocessing"] = spatial["preprocessing"]
    prep = record["preprocessing"]
    prep.pop("accumulation_dtype")
    observed = record["observed_values"]["evaluated_prediction"]
    outside = observed["below_range_count"] + observed["above_range_count"]
    prep.update(
        transformation_applied=False,
        transformation_dtype="float64_then_float32",
        provider_dtype="float32",
        color_conversion="linear_sRGB_to_encoded_sRGB_piecewise_then_2x_minus_1",
        normalization={"source_interval": [0.0, 1.0], "provider_interval": [-1.0, 1.0]},
        prediction_range_policy=overshoot,
        clipping="retained_prediction_to_0_1" if overshoot == "clip" else "none",
        prediction_values_requiring_clipping=outside,
        actual_clipped_value_count=0,
    )
    if min(reference.shape[1:]) < MIN_DIMENSION:
        return _unavailable(record, "retained_image_smaller_than_32x32")
    if outside and overshoot == "reject":
        return _unavailable(record, "prediction_outside_provider_range")
    record, model, torch = _load(record, weights)
    if model is None:
        return record
    tensor_reference = torch.from_numpy(_encoded_tensor(reference, np, clip=False))
    tensor_prediction = torch.from_numpy(_encoded_tensor(prediction, np, clip=overshoot == "clip"))
    prep.update(
        transformation_applied=True,
        actual_clipped_value_count=outside if overshoot == "clip" else 0,
    )
    try:
        with torch.inference_mode(), torch.autocast(device_type="cpu", enabled=False):
            result = model(tensor_reference, tensor_prediction, normalize=False)
        if (
            not isinstance(result, torch.Tensor)
            or result.numel() != 1
            or result.device.type != "cpu"
            or result.dtype != torch.float32
        ):
            return _unavailable(record, "invalid_provider_output")
        value = float(result.item())
        if not math.isfinite(value):
            return _unavailable(record, "nonfinite_provider_output")
    except (RuntimeError, TypeError, ValueError, AttributeError) as exc:
        record["provider_error_type"] = type(exc).__name__
        return _unavailable(record, "provider_evaluation_failed")
    record.update(available=True, status="ok", reason=None, value=value)
    return record
