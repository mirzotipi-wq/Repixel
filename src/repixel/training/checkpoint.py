"""Bounded, pickle-free CPU checkpoints for the A027 explicit-payload interface.

Required payload keys (unknown keys reject):

* ``checkpoint_version``: integer 1.
* ``model``, ``optimizer``: state dictionaries; ``scheduler``: dictionary or None.
* ``rng``: ``python=random.getstate()``, ``numpy=numpy.random.get_state()``,
  ``torch=torch.get_rng_state()``. Torch may be None only in tensor-free reference
  checkpoints. These are global Python/legacy NumPy/CPU Torch generators only.
* ``data_cursor``: nonnegative ``batch_index`` and ``sample_offset`` identifying
  the next sample within the original deterministic input-batch sequence.
* ``completed_steps``: nonnegative count of committed optimizer updates.
* ``config``: JSON object; ``config_hash``: SHA256 of its canonical JSON bytes.
* ``manifest``: complete approved A022 envelope; ``manifest_hash``: SHA256 of its
  canonical JSON bytes. Canonical means sorted keys, compact separators, UTF-8,
  ensure_ascii=False and allow_nan=False, without a trailing newline.
* ``source_hashes``: exactly the mapping from each manifest record's source_id
  to provenance.source_manifest_sha256. The embedded manifest is validated by
  A022, and its hash must equal the caller's trusted expected_manifest_hash.
* ``protocol_hash``: caller-supplied SHA256 identity of the approved protocol.
  The caller verifies this identity against the approved protocol; this API has
  no independent protocol document or expected-protocol argument.
* ``lineage``: ``run_id``, ``parent_run_id``, ``parent_checkpoint_hash``. Both
  parent fields are None for an initial run, or identify the previous run and
  the digest returned by save_checkpoint for a resumed run.

The on-disk format is a fixed magic line, SHA256 hex line, and a canonical JSON
typed tree. Numeric arrays/tensors carry explicit dtype, shape and base64 bytes.
Only builtin scalars, lists, tuples, dicts, OrderedDicts (including state_dict
_metadata), plain numeric NumPy arrays/scalars and dense CPU Torch tensors are
accepted. Torch bytes require a little-endian host. No pickle, Torch serialization,
class lookup or external reference is evaluated. Array values round-trip; strides,
storage aliases and autograd do not.

Files are limited to 32 MiB, aggregate binary data to 24 MiB, tree depth to 32,
tree nodes to 50,000, and metadata strings to 65,536 characters. JSON structure
is bounded before parsing; dimensions and byte lengths are checked before array
allocation. This is a small local research format, not an acquired-weight loader
or an authenticated format. Trusted expected config/manifest hashes are required.

A single writer writes a unique same-directory temporary file, fsyncs it,
atomically replaces the destination, then fsyncs the directory. A pre-replace
failure preserves the previous file. After replacement, even a directory-fsync
failure leaves the new complete valid file; durability across power loss depends
on the local POSIX filesystem. Uncatchable termination may leave an unused temp
file. Symbolic links and non-regular checkpoint files are rejected.

Loading never changes a model, optimizer, scheduler or global RNG. Construct
objects, load their state dictionaries, reconstruct the cursor, then restore the
three RNG states explicitly before continuing at completed_steps. Save only at a
committed optimizer boundary with no pending gradients. Worker-prefetch queues,
custom generators, partially accumulated gradients and sampler-specific state
are not captured. Exact resume requires deterministic CPU execution and a caller
that reconstructs the same next sample without consuming the restored RNG twice.
"""

import base64
import binascii
from collections import OrderedDict
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import random
import re
import stat
import sys
import tempfile

import numpy as np

from repixel.data.manifests import validate_manifest


CHECKPOINT_VERSION = 1
MAX_CHECKPOINT_BYTES = 32 * 1024 * 1024
_MAX_BINARY_BYTES = 24 * 1024 * 1024
_MAX_NODES = 50_000
_MAX_DEPTH = 32
_MAX_STRING = 65_536
_MAGIC = b"REPIXEL-CKPT-1\n"
_HEADER_SIZE = len(_MAGIC) + 65
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_FIELDS = {
    "checkpoint_version",
    "model",
    "optimizer",
    "scheduler",
    "rng",
    "data_cursor",
    "completed_steps",
    "config",
    "config_hash",
    "protocol_hash",
    "manifest",
    "manifest_hash",
    "source_hashes",
    "lineage",
}
_TORCH_SIZES = {
    "bool": 1,
    "uint8": 1,
    "int8": 1,
    "int16": 2,
    "int32": 4,
    "int64": 8,
    "float16": 2,
    "bfloat16": 2,
    "float32": 4,
    "float64": 8,
    "complex64": 8,
    "complex128": 16,
}
_NUMPY_DTYPES = {
    "|b1",
    "|u1",
    "|i1",
    "<u2",
    ">u2",
    "<u4",
    ">u4",
    "<u8",
    ">u8",
    "<i2",
    ">i2",
    "<i4",
    ">i4",
    "<i8",
    ">i8",
    "<f2",
    ">f2",
    "<f4",
    ">f4",
    "<f8",
    ">f8",
    "<c8",
    ">c8",
    "<c16",
    ">c16",
}


def _fail(message):
    raise ValueError(f"checkpoint: {message}")


def _keys(value, expected, name):
    if type(value) is not dict or set(value) != set(expected):
        _fail(f"{name} requires exactly {sorted(expected)}")


def _integer(value, name, maximum=(1 << 64) - 1):
    if type(value) is not int or not 0 <= value <= maximum:
        _fail(f"{name} must be a nonnegative integer <= {maximum}")


def _digest(value, name):
    if type(value) is not str or not _SHA256.fullmatch(value):
        _fail(f"{name} must be a lowercase SHA256 digest")


def _text(value, name):
    if (
        type(value) is not str
        or not value
        or len(value) > _MAX_STRING
        or value != value.strip()
        or any(ord(c) < 32 for c in value)
    ):
        _fail(f"{name} must be nonempty bounded text without control characters")


class _Budget:
    def __init__(self):
        self.nodes = 0
        self.binary = 0
        self.text = 0
        self.has_torch = False

    def visit(self, depth):
        self.nodes += 1
        if depth > _MAX_DEPTH or self.nodes > _MAX_NODES:
            _fail("tree depth or node budget exceeded")

    def add_binary(self, size):
        self.binary += size
        if self.binary > _MAX_BINARY_BYTES:
            _fail("binary byte budget exceeded")

    def scalar(self, value):
        if value is None or type(value) is bool:
            return True
        if type(value) is str:
            self.text += len(value.encode("utf-8"))
            if len(value) > _MAX_STRING or self.text > MAX_CHECKPOINT_BYTES:
                _fail("metadata string budget exceeded")
            return True
        if type(value) is int:
            if abs(value).bit_length() > 64:
                _fail("integer exceeds 64-bit magnitude")
            return True
        if type(value) is float:
            if not math.isfinite(value):
                _fail("nonfinite scalar")
            return True
        return False


def _json_bytes(value):
    budget = _Budget()

    def visit(item, depth):
        budget.visit(depth)
        if budget.scalar(item):
            return
        if type(item) is list:
            for child in item:
                visit(child, depth + 1)
        elif type(item) is dict:
            for key, child in item.items():
                if type(key) is not str:
                    _fail("configuration and manifest keys must be strings")
                visit(key, depth + 1)
                visit(child, depth + 1)
        else:
            _fail("configuration and manifest must contain only finite JSON values")

    visit(value, 0)
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _torch():
    try:
        import torch
    except ImportError as error:
        raise ValueError("checkpoint: CPU Torch is required for tensor state") from error
    return torch


def _is_torch(value):
    # No caller-chosen module or class is imported.
    return type(value).__module__.startswith("torch") and isinstance(value, _torch().Tensor)


def _shape_size(shape, itemsize):
    if type(shape) is not list or len(shape) > 16:
        _fail("array shape must contain at most 16 dimensions")
    for size in shape:
        _integer(size, "array dimension", _MAX_BINARY_BYTES)
    size = math.prod(shape) * itemsize
    if math.prod(max(1, dimension) for dimension in shape) * itemsize > _MAX_BINARY_BYTES:
        _fail("array byte budget exceeded")
    return size


def _array_node(value, budget):
    if type(value) is np.ndarray or isinstance(value, np.generic):
        array = np.asarray(value)
        dtype = array.dtype.str
        if dtype not in _NUMPY_DTYPES:
            _fail("unsupported NumPy dtype")
        shape = list(array.shape)
        budget.add_binary(_shape_size(shape, array.dtype.itemsize))
        if not np.isfinite(array).all():
            _fail("nonfinite NumPy state")
        raw = array.tobytes(order="C")
        tag = "numpy_scalar" if isinstance(value, np.generic) else "numpy"
    elif _is_torch(value):
        torch = _torch()
        if sys.byteorder != "little":
            _fail("Torch checkpoints require a little-endian host")
        if type(value) is not torch.Tensor or value.device.type != "cpu":
            _fail("only plain CPU Torch tensors are supported")
        if value.layout != torch.strided or str(value.dtype)[6:] not in _TORCH_SIZES:
            _fail("unsupported Torch layout or dtype")
        dtype = str(value.dtype)[6:]
        shape = list(value.shape)
        budget.add_binary(_shape_size(shape, _TORCH_SIZES[dtype]))
        if not torch.isfinite(value).all().item():
            _fail("nonfinite Torch state")
        tensor = value.detach().resolve_conj().resolve_neg().contiguous().reshape(-1)
        raw = tensor.view(torch.uint8).numpy().tobytes()
        tag = "torch"
        budget.has_torch = True
    else:
        _fail(f"unsupported state value type {type(value).__name__}")
    if dtype in ("bool", "|b1") and any(byte not in (0, 1) for byte in raw):
        _fail("noncanonical boolean bytes")
    return {"t": tag, "dtype": dtype, "shape": shape, "data": base64.b64encode(raw).decode("ascii")}


def _encode(value, budget, depth=0):
    budget.visit(depth)
    if budget.scalar(value):
        return value
    if type(value) in (list, tuple):
        return {
            "t": "tuple" if type(value) is tuple else "list",
            "v": [_encode(item, budget, depth + 1) for item in value],
        }
    if type(value) in (dict, OrderedDict):
        entries = []
        for key, item in value.items():
            if type(key) not in (str, int):
                _fail("state dictionary keys must be strings or integers")
            entries.append([_encode(key, budget, depth + 1), _encode(item, budget, depth + 1)])
        node = {"t": "ordered_dict" if type(value) is OrderedDict else "dict", "v": entries}
        if type(value) is OrderedDict:
            if set(vars(value)) - {"_metadata"}:
                _fail("unsupported OrderedDict attributes")
            metadata = getattr(value, "_metadata", None)
            if metadata is not None and type(metadata) not in (dict, OrderedDict):
                _fail("state_dict metadata must be a dictionary")
            node["metadata"] = _encode(metadata, budget, depth + 1)
        return node
    return _array_node(value, budget)


def _decode_array(node, budget):
    _keys(node, {"t", "dtype", "shape", "data"}, "array node")
    tag, dtype, shape, data = (node[k] for k in ("t", "dtype", "shape", "data"))
    if type(dtype) is not str:
        _fail("array dtype must be a string")
    if tag == "torch":
        if sys.byteorder != "little":
            _fail("Torch checkpoints require a little-endian host")
        if dtype not in _TORCH_SIZES:
            _fail("unsupported Torch dtype")
        itemsize = _TORCH_SIZES[dtype]
    else:
        if dtype not in _NUMPY_DTYPES:
            _fail("unsupported NumPy dtype")
        itemsize = np.dtype(dtype).itemsize
    size = _shape_size(shape, itemsize)
    if tag == "numpy_scalar" and shape:
        _fail("NumPy scalar shape must be empty")
    budget.add_binary(size)
    if type(data) is not str or len(data) != 4 * ((size + 2) // 3):
        _fail("array encoded length does not match shape")
    try:
        raw = base64.b64decode(data, validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValueError("checkpoint: invalid array base64") from error
    if len(raw) != size:
        _fail("array byte length does not match shape")
    if dtype in ("bool", "|b1") and any(byte not in (0, 1) for byte in raw):
        _fail("noncanonical boolean bytes")
    if tag == "torch":
        torch = _torch()
        tdtype = getattr(torch, dtype)
        tensor = (
            torch.frombuffer(bytearray(raw), dtype=tdtype).clone().reshape(shape)
            if size
            else torch.empty(shape, dtype=tdtype)
        )
        if not torch.isfinite(tensor).all().item():
            _fail("nonfinite Torch state")
        budget.has_torch = True
        return tensor
    array = np.frombuffer(raw, dtype=np.dtype(dtype)).copy().reshape(shape)
    if not np.isfinite(array).all():
        _fail("nonfinite NumPy state")
    if tag == "numpy_scalar":
        return array[()]
    return array


def _decode(node, budget, depth=0):
    budget.visit(depth)
    if budget.scalar(node):
        return node
    if type(node) is not dict or type(node.get("t")) is not str:
        _fail("invalid typed node")
    tag = node["t"]
    if tag in ("numpy", "numpy_scalar", "torch"):
        return _decode_array(node, budget)
    if tag in ("list", "tuple"):
        _keys(node, {"t", "v"}, "sequence node")
        if type(node["v"]) is not list:
            _fail("sequence node requires a list")
        values = [_decode(item, budget, depth + 1) for item in node["v"]]
        return tuple(values) if tag == "tuple" else values
    if tag in ("dict", "ordered_dict"):
        _keys(node, {"t", "v", "metadata"} if tag == "ordered_dict" else {"t", "v"}, "map node")
        if type(node["v"]) is not list:
            _fail("map entries must be a list")
        result = OrderedDict() if tag == "ordered_dict" else {}
        for entry in node["v"]:
            if type(entry) is not list or len(entry) != 2:
                _fail("map entry must be a key-value pair")
            key = _decode(entry[0], budget, depth + 1)
            if type(key) not in (str, int) or key in result:
                _fail("invalid or duplicate state dictionary key")
            result[key] = _decode(entry[1], budget, depth + 1)
        if tag == "ordered_dict":
            metadata = _decode(node["metadata"], budget, depth + 1)
            if metadata is not None:
                if type(metadata) not in (dict, OrderedDict):
                    _fail("state_dict metadata must be a dictionary")
                result._metadata = metadata
        return result
    _fail(f"unknown typed node {tag!r}")


def _validate_rng(rng):
    _keys(rng, {"python", "numpy", "torch"}, "rng")
    state = rng["python"]
    if (
        type(state) is not tuple
        or len(state) != 3
        or type(state[0]) is not int
        or state[0] != 3
        or type(state[1]) is not tuple
        or len(state[1]) != 625
    ):
        _fail("invalid Python RNG state")
    for item in state[1][:-1]:
        _integer(item, "Python RNG word", (1 << 32) - 1)
    _integer(state[1][-1], "Python RNG index", 624)
    if state[2] is not None and (type(state[2]) is not float or not math.isfinite(state[2])):
        _fail("invalid Python Gaussian cache")
    random.Random(0).setstate(state)
    state = rng["numpy"]
    if (
        type(state) is not tuple
        or len(state) != 5
        or state[0] != "MT19937"
        or type(state[1]) is not np.ndarray
        or state[1].dtype != np.dtype("uint32")
        or state[1].shape != (624,)
    ):
        _fail("invalid legacy NumPy RNG state")
    _integer(state[2], "NumPy RNG index", 624)
    _integer(state[3], "NumPy Gaussian flag", 1)
    if type(state[4]) is not float or not math.isfinite(state[4]):
        _fail("invalid NumPy Gaussian cache")
    np.random.RandomState(0).set_state(state)
    state = rng["torch"]
    if state is not None:
        torch = _torch()
        if (
            type(state) is not torch.Tensor
            or state.device.type != "cpu"
            or state.dtype != torch.uint8
            or state.ndim != 1
        ):
            _fail("invalid CPU Torch RNG state")
        try:
            torch.Generator(device="cpu").set_state(state)
        except RuntimeError as error:
            raise ValueError("checkpoint: invalid CPU Torch RNG bytes") from error


def _validate_payload(payload):
    _keys(payload, _FIELDS, "payload")
    if type(payload["checkpoint_version"]) is not int or payload["checkpoint_version"] != 1:
        _fail("unsupported checkpoint version")
    for name in ("model", "optimizer", "scheduler"):
        if payload[name] is None and name == "scheduler":
            continue
        if type(payload[name]) not in (dict, OrderedDict):
            _fail(f"{name} must be a state dictionary")
    _integer(payload["completed_steps"], "completed_steps")
    _keys(payload["data_cursor"], {"batch_index", "sample_offset"}, "data_cursor")
    for key, value in payload["data_cursor"].items():
        _integer(value, f"data_cursor.{key}")
    for name in ("config", "manifest"):
        if type(payload[name]) is not dict:
            _fail(f"{name} must be a JSON object")
        _digest(payload[f"{name}_hash"], f"{name}_hash")
        actual = hashlib.sha256(_json_bytes(payload[name])).hexdigest()
        if not hmac.compare_digest(actual, payload[f"{name}_hash"]):
            _fail(f"{name} hash does not match embedded {name}")
    _digest(payload["protocol_hash"], "protocol_hash")
    validate_manifest(payload["manifest"])
    expected_sources = {
        record["source_id"]: record["provenance"]["source_manifest_sha256"]
        for record in payload["manifest"]["records"]
    }
    if type(payload["source_hashes"]) is not dict or payload["source_hashes"] != expected_sources:
        _fail("source_hashes do not match the embedded manifest")
    lineage = payload["lineage"]
    _keys(lineage, {"run_id", "parent_run_id", "parent_checkpoint_hash"}, "lineage")
    _text(lineage["run_id"], "lineage.run_id")
    if (lineage["parent_run_id"] is None) != (lineage["parent_checkpoint_hash"] is None):
        _fail("lineage parent run and checkpoint must both be present or absent")
    if lineage["parent_run_id"] is not None:
        _text(lineage["parent_run_id"], "lineage.parent_run_id")
        _digest(lineage["parent_checkpoint_hash"], "lineage.parent_checkpoint_hash")
        if lineage["parent_run_id"] == lineage["run_id"]:
            _fail("resumed run must have a distinct run_id")
    _validate_rng(payload["rng"])


def _path(path):
    if not isinstance(path, (str, os.PathLike)) or (isinstance(path, str) and "://" in path):
        _fail("expected a local filesystem path")
    return Path(path)


def _regular_destination(path):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return
    if not stat.S_ISREG(mode):
        _fail("destination must be a regular file, not a link or special file")


def save_checkpoint(path, payload):
    """Validate and atomically persist an explicit payload; return its SHA256.

    Failure before os.replace leaves an existing checkpoint byte-for-byte intact.
    The destination's parent directory must already exist. Calls must be serialized
    by the caller, including any mutations of the supplied live state dictionaries.
    """
    path = _path(path)
    _regular_destination(path)
    _validate_payload(payload)
    budget = _Budget()
    tree = _encode(payload, budget)
    if budget.has_torch and payload["rng"]["torch"] is None:
        _fail("Torch state requires captured CPU Torch RNG")
    body = json.dumps(
        tree, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    if len(body) + _HEADER_SIZE > MAX_CHECKPOINT_BYTES:
        _fail("checkpoint file byte budget exceeded")
    digest = hashlib.sha256(body).hexdigest()
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(_MAGIC + digest.encode("ascii") + b"\n")
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        _regular_destination(path)
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return digest


def _json_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _fail("duplicate JSON object key")
        result[key] = value
    return result


def _preflight_json(body):
    """Bound object/array depth and token count before json.loads allocates a tree."""
    depth = tokens = 0
    quoted = escaped = False
    for byte in body:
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
        if depth < 0 or depth > 3 * _MAX_DEPTH + 8 or tokens > 10 * _MAX_NODES:
            _fail("JSON structural budget exceeded")
    if quoted or depth:
        _fail("truncated JSON document")


def load_checkpoint(path, *, expected_config_hash, expected_manifest_hash):
    """Return validated state without applying it; require trusted expected hashes."""
    _digest(expected_config_hash, "expected_config_hash")
    _digest(expected_manifest_hash, "expected_manifest_hash")
    path = _path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            _fail("checkpoint must be a regular file")
        if not _HEADER_SIZE < info.st_size <= MAX_CHECKPOINT_BYTES:
            _fail("invalid checkpoint file size")
        encoded = stream.read(MAX_CHECKPOINT_BYTES + 1)
    if len(encoded) > MAX_CHECKPOINT_BYTES:
        _fail("checkpoint file byte budget exceeded")
    if not encoded.startswith(_MAGIC) or encoded[_HEADER_SIZE - 1 : _HEADER_SIZE] != b"\n":
        _fail("unknown checkpoint format or version")
    recorded = encoded[len(_MAGIC) : _HEADER_SIZE - 1]
    body = encoded[_HEADER_SIZE:]
    actual = hashlib.sha256(body).hexdigest().encode("ascii")
    if not hmac.compare_digest(recorded, actual):
        _fail("checksum mismatch")
    _preflight_json(body)
    try:
        tree = json.loads(body, object_pairs_hook=_json_pairs)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("checkpoint: invalid JSON document") from error
    budget = _Budget()
    payload = _decode(tree, budget)
    _validate_payload(payload)
    if budget.has_torch and payload["rng"]["torch"] is None:
        _fail("Torch state requires captured CPU Torch RNG")
    if not hmac.compare_digest(payload["config_hash"], expected_config_hash):
        _fail("config hash differs from trusted expected_config_hash")
    if not hmac.compare_digest(payload["manifest_hash"], expected_manifest_hash):
        _fail("manifest hash differs from trusted expected_manifest_hash")
    return payload
