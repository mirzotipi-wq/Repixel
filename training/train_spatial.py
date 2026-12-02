"""Bounded CPU spatial MSE plumbing with exact committed-boundary resume.

Run ``PYTHONPATH=src python training/train_spatial.py --help``. Inputs are an
explicit full config, a caller-approved A022 manifest and a local raw-array root;
there is no generated fallback, acquisition, pretrained weight or device fallback.
Each record embeds its original A024 source descriptor at
``metadata.source_manifest``. This narrow recipe accepts uncropped identity
pairs, verifies A023 exact box means, and trains only the sorted train split.

This is *not* the deferred twelve-run Adam/L1 S1 quality experiment. Small CPU
updates establish plumbing only. Limits are cooperative, not hard preemption.
configure_cpu changes process-global RNG/thread controls nontransactionally.
Checkpoint SHA256 identities mean the A027 typed-JSON BODY, not whole-file bytes.
The tracker hashes seven engine keys; its ``source_hashes.run_config`` separately
binds this complete versioned recipe. Checkpoint source_hashes are manifest-only.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import importlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import random
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_ID = "ReplicateResidual-SDR-v1"
COLOR_PROFILE = "linear_srgb_d65_sdr_v1"
RECIPE_ID = "spatial-mse-plumbing-v1"
MAX_MANIFEST_BYTES = 1_048_576
MAX_ARRAY_BYTES = 4_194_304
MAX_DATA_BYTES = 33_554_432
MAX_RECORDS = 64
MODEL_MODULES = {
    "Plain24-R": "repixel.models.spatial.cnn",
    "Res16x3-R": "repixel.models.spatial.residual",
}
ENGINE_KEYS = {
    "device",
    "precision",
    "loss",
    "batch_size",
    "accumulation_steps",
    "max_steps",
    "max_wall_seconds",
}
_SHA = re.compile(r"[0-9a-f]{64}\Z")


def canonical_hash(value):
    """SHA256 of sorted compact UTF-8 JSON; no trailing LF, NaN or ASCII escaping."""
    return hashlib.sha256(_json_bytes(value)).hexdigest()


def _json_bytes(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _keys(value, keys, name):
    _require(type(value) is dict and set(value) == set(keys), f"{name} fields differ")


def _integer(value, low, high, name):
    _require(type(value) is int and low <= value <= high, f"invalid {name}")


def _digest(value, name):
    _require(isinstance(value, str) and _SHA.fullmatch(value), f"invalid {name}")


def _bounded_read(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        _require(stat.S_ISREG(info.st_mode), "input must be a regular file")
        _require(0 < info.st_size <= limit, "input file byte budget exceeded")
        data = stream.read(limit + 1)
    _require(len(data) == info.st_size, "input file changed or exceeded byte budget")
    return data


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        _require(key not in value, "duplicate JSON key")
        value[key] = item
    return value


def read_json(path, *, limit=MAX_MANIFEST_BYTES):
    """Read bounded regular JSON, rejecting duplicate keys and nonfinite numbers."""
    value = json.loads(
        _bounded_read(path, limit),
        object_pairs_hook=_pairs,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError("nonfinite JSON")),
    )
    _json_bytes(value)
    return value


def protocol_hash():
    """Exact local approved specification bytes; caller still supplies trusted identity."""
    return hashlib.sha256((ROOT / "research/implementation_spec.md").read_bytes()).hexdigest()


def default_config(scale=2, architecture="Plain24-R"):
    """Fresh conservative recipe; model construction remains explicit and lazy."""
    _require(architecture in MODEL_MODULES, "unsupported architecture")
    model_config = importlib.import_module(MODEL_MODULES[architecture]).default_config(scale)
    return {
        "schema_version": 1,
        "recipe_id": RECIPE_ID,
        "protocol": {
            "id": PROTOCOL_ID,
            "sha256": protocol_hash(),
            "color_profile": COLOR_PROFILE,
            "exposure": 1.0,
        },
        "model": model_config,
        "engine": {
            "device": "cpu",
            "precision": "fp32",
            "loss": "mse",
            "batch_size": 1,
            "accumulation_steps": 2,
            "max_steps": 4,
            "max_wall_seconds": 15.0,
        },
        "optimizer": {
            "name": "Adam",
            "lr": 0.001,
            "betas": [0.9, 0.999],
            "eps": 1e-8,
            "weight_decay": 0.0,
            "amsgrad": False,
        },
        "seed": 19,
        "reproducibility": {"threads": 1, "deterministic": True},
        "data": {
            "split": "train",
            "order": "sample_id_ascending",
            "epochs": 8,
            "input_batch_size": 3,
            "format": "raw-c-order-v1",
        },
    }


def validate_config(config, *, expected_protocol_hash, allow_long_run=False):
    """Validate full identity before RNG/model mutation; returns a detached JSON copy."""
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
        "run config",
    )
    _require(type(allow_long_run) is bool, "allow_long_run must be bool")
    _require(
        type(config["schema_version"]) is int and config["schema_version"] == 1,
        "unsupported run config version",
    )
    _require(config["recipe_id"] == RECIPE_ID, "unsupported recipe (S1/L1 is deferred)")
    _digest(expected_protocol_hash, "expected_protocol_hash")
    _require(expected_protocol_hash == protocol_hash(), "trusted protocol differs from local spec")
    expected_protocol = {
        "id": PROTOCOL_ID,
        "sha256": expected_protocol_hash,
        "color_profile": COLOR_PROFILE,
        "exposure": 1.0,
    }
    _require(
        _json_bytes(config["protocol"]) == _json_bytes(expected_protocol),
        "protocol/color/exposure identity differs",
    )
    model = config["model"]
    _require(
        type(model) is dict and model.get("architecture") in MODEL_MODULES,
        "unsupported architecture",
    )
    module = importlib.import_module(MODEL_MODULES[model["architecture"]])
    expected_model = module.default_config(model.get("scale"))
    _require(_json_bytes(model) == _json_bytes(expected_model), "complete model config differs")
    engine = config["engine"]
    _keys(engine, ENGINE_KEYS, "engine")
    _require(
        (engine["device"], engine["precision"], engine["loss"]) == ("cpu", "fp32", "mse"),
        "only explicit CPU FP32 MSE is implemented",
    )
    for key in ("batch_size", "accumulation_steps"):
        _integer(engine[key], 1, 16, key)
    _integer(engine["max_steps"], 0, 512, "absolute max_steps")
    wall = engine["max_wall_seconds"]
    _require(
        type(wall) in (int, float) and math.isfinite(wall) and 0 <= wall <= 3600,
        "invalid max_wall_seconds",
    )
    optimizer = config["optimizer"]
    _keys(optimizer, {"name", "lr", "betas", "eps", "weight_decay", "amsgrad"}, "optimizer")
    _require(
        optimizer["name"] == "Adam" and optimizer["amsgrad"] is False,
        "only explicit non-AMSGrad Adam is implemented",
    )
    _require(
        type(optimizer["weight_decay"]) is float and optimizer["weight_decay"] == 0.0,
        "weight_decay must be 0.0",
    )
    for key, high in (("lr", 0.1), ("eps", 0.01)):
        value = optimizer[key]
        _require(
            type(value) is float and math.isfinite(value) and 0 < value <= high,
            f"invalid Adam {key}",
        )
    betas = optimizer["betas"]
    _require(
        _json_bytes(betas) == _json_bytes([0.9, 0.999]),
        "Adam betas must be exactly [0.9, 0.999]",
    )
    _integer(config["seed"], 0, 2**32 - 1, "seed")
    _require(
        _json_bytes(config["reproducibility"])
        == _json_bytes({"threads": 1, "deterministic": True}),
        "CPU controls differ",
    )
    data = config["data"]
    _keys(data, {"split", "order", "epochs", "input_batch_size", "format"}, "data")
    _require(
        (data["split"], data["order"], data["format"])
        == ("train", "sample_id_ascending", "raw-c-order-v1"),
        "unsupported data recipe",
    )
    _integer(data["epochs"], 1, 1024, "epochs")
    _integer(data["input_batch_size"], 1, 64, "input_batch_size")
    _require(
        allow_long_run or (engine["max_steps"] <= 32 and wall <= 60 and data["epochs"] <= 32),
        "larger runs require explicit allow_long_run / --allow-long-run",
    )
    return json.loads(_json_bytes(config))


class RawArrayLoader:
    """Read raw little-endian float32 C arrays below one supplied local data root.

    Every path component is opened relative to a held directory descriptor with
    O_NOFOLLOW; links, traversal, absolute paths, FIFOs and oversize inputs reject.
    PairDataset independently verifies descriptor/dtype/shape/content identities.
    """

    def __init__(self, root):
        self.root = Path(root).absolute()
        _require(not self.root.is_symlink(), "data root cannot be a symlink")

    def __call__(self, ref):
        import numpy as np

        _require(type(ref) is dict and ref.get("dtype") == "<f4", "raw loader requires <f4")
        shape = ref.get("shape")
        _require(
            type(shape) is list
            and len(shape) == 3
            and all(type(v) is int and 0 < v <= 4096 for v in shape),
            "invalid raw shape",
        )
        size = math.prod(shape) * 4
        _require(size <= MAX_ARRAY_BYTES, "array byte budget exceeded")
        name = ref.get("path")
        _require(
            isinstance(name, str) and name and "\\" not in name and "\x00" not in name,
            "invalid array path",
        )
        path = PurePosixPath(name)
        _require(
            not path.is_absolute() and all(p not in ("", ".", "..") for p in name.split("/")),
            "array path must remain below data root",
        )
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            for part in path.parts[:-1]:
                next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd)
                fd = next_fd
            raw_fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            with os.fdopen(raw_fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                _require(
                    stat.S_ISREG(info.st_mode) and info.st_size == size,
                    "array must be a regular file with exact declared byte size",
                )
                raw = stream.read(size + 1)
            _require(len(raw) == size, "array byte size changed")
        finally:
            os.close(fd)
        return np.frombuffer(raw, dtype="<f4").reshape(shape).copy()


def _load_data(manifest, data_root, config):
    import numpy as np
    from repixel.data.dataset import PairDataset
    from repixel.data.degradation import make_pair
    from repixel.data.manifests import validate_manifest

    _require(len(_json_bytes(manifest)) <= MAX_MANIFEST_BYTES, "manifest byte budget exceeded")
    _require(
        type(manifest) is dict
        and {"schema_version", "records"} <= set(manifest)
        and set(manifest) <= {"schema_version", "records", "schema_id"},
        "manifest fields differ",
    )
    _require(
        type(manifest["records"]) is list and 0 < len(manifest["records"]) <= MAX_RECORDS,
        "manifest record budget exceeded",
    )
    validate_manifest(manifest)  # Combined train/validation/test split leakage checks.
    size = 0
    for record in manifest["records"]:
        _require(
            record["protocol_id"] == PROTOCOL_ID
            and record["scale"] == config["model"]["scale"]
            and record["color_profile"] == COLOR_PROFILE
            and record["exposure"] == 1.0,
            "manifest model/scale/protocol/color identity differs",
        )
        _require(
            record["lineage"] == {"parent_ids": [], "augmentation": {"type": "identity"}},
            "this recipe accepts original identity pairs only",
        )
        source = record.get("metadata", {}).get("source_manifest")
        _require(
            type(source) is dict
            and canonical_hash(source) == record["provenance"]["source_manifest_sha256"],
            "source descriptor hash differs",
        )
        for key in (
            "schema_version",
            "source_id",
            "generator",
            "seed",
            "color_profile",
            "exposure",
        ):
            _require(source.get(key) == record[key], f"source descriptor {key} differs")
        for key in ("origin", "license", "attribution", "no_external_assets"):
            _require(source.get(key) == record["provenance"][key], f"source rights {key} differs")
        _require(
            source.get("content_sha256", {}).get("hr") == record["hr"]["sha256"],
            "source descriptor must bind the uncropped HR target",
        )
        for key in ("lr", "hr"):
            nbytes = math.prod(record[key]["shape"]) * 4
            _require(nbytes <= MAX_ARRAY_BYTES, "array byte budget exceeded")
            size += nbytes
    _require(size <= MAX_DATA_BYTES, "aggregate data byte budget exceeded")
    records = sorted(
        (r for r in manifest["records"] if r["split"] == "train"), key=lambda r: r["sample_id"]
    )
    _require(records, "manifest has no train split")
    dataset = PairDataset(records, load_array=RawArrayLoader(data_root))
    samples = [dataset[i] for i in range(len(dataset))]
    shape = None
    for record, sample in zip(records, samples, strict=True):
        lr, hr, degradation = make_pair(
            sample["hr"].numpy(),
            scale=record["scale"],
            source_id=record["source_id"],
            seed=record["seed"],
        )
        _require(
            degradation == record["degradation"]
            and np.array_equal(lr, sample["lr"].numpy())
            and np.array_equal(hr, sample["hr"].numpy()),
            "pair differs from exact A023 degradation",
        )
        current = (tuple(sample["lr"].shape), tuple(sample["hr"].shape))
        _require(shape is None or current == shape, "training samples require identical shapes")
        shape = current
    return samples


class _Batches:
    """Finite deterministic microbatches with separate pending/committed cursors."""

    def __init__(self, samples, config, completed_steps, cursor):
        self.samples = samples
        total = len(samples) * config["data"]["epochs"]
        logical = config["data"]["input_batch_size"]
        micro = config["engine"]["batch_size"]
        self.boundaries = []
        for batch, start in enumerate(range(0, total, logical)):
            end = min(start + logical, total)
            for offset in range(start, end, micro):
                stop = min(offset + micro, end)
                next_cursor = {
                    "batch_index": batch + (stop == end),
                    "sample_offset": 0 if stop == end else stop - start,
                }
                self.boundaries.append((offset, stop, next_cursor))
        self.accumulation = config["engine"]["accumulation_steps"]
        index = min(completed_steps * self.accumulation, len(self.boundaries))
        _require(
            completed_steps <= math.ceil(len(self.boundaries) / self.accumulation),
            "completed steps exceed deterministic data schedule",
        )
        expected = (
            self.boundaries[index - 1][2] if index else {"batch_index": 0, "sample_offset": 0}
        )
        _require(
            cursor == expected and all(type(v) is int for v in cursor.values()),
            "checkpoint cursor disagrees with committed steps/data schedule",
        )
        self.index = index
        self.committed = deepcopy(expected)
        self.pending = deepcopy(expected)
        self.commits = 0

    def __iter__(self):
        from repixel.data.dataset import collate_samples

        for start, stop, cursor in self.boundaries[self.index :]:
            batch = collate_samples(
                [self.samples[i % len(self.samples)] for i in range(start, stop)]
            )
            self.pending = deepcopy(cursor)
            yield batch

    def commit(self, optimizer, args, kwargs):
        # Called only after Adam's underlying step returned. No synthetic on_step event.
        self.committed = deepcopy(self.pending)
        self.commits += 1


def _make_optimizer(model, config):
    import torch

    p = config["optimizer"]
    return torch.optim.Adam(
        model.parameters(),
        lr=p["lr"],
        betas=tuple(p["betas"]),
        eps=p["eps"],
        weight_decay=p["weight_decay"],
        amsgrad=p["amsgrad"],
        foreach=False,
        fused=False,
        capturable=False,
        differentiable=False,
        maximize=False,
    )


def _validate_state(model, optimizer, payload, completed_steps):
    """Reject casts, topology/hyperparameter changes, nonfinite or malformed Adam state."""
    import torch

    expected = model.state_dict()
    actual = payload["model"]
    _require(set(actual) == set(expected), "checkpoint model keys differ")
    for key, value in actual.items():
        _require(
            type(value) is torch.Tensor
            and value.device.type == "cpu"
            and value.dtype == torch.float32
            and value.shape == expected[key].shape
            and bool(torch.isfinite(value).all()),
            f"checkpoint model tensor differs: {key}",
        )
    _require(payload["scheduler"] is None, "this recipe has no scheduler")
    state = payload["optimizer"]
    _keys(state, {"state", "param_groups"}, "Adam state")
    groups = optimizer.state_dict()["param_groups"]
    _require(
        _json_bytes(state["param_groups"]) == _json_bytes(groups),
        "Adam parameter mapping/hyperparameters differ",
    )
    ids = groups[0]["params"]
    _require(
        type(state["state"]) is dict
        and all(type(k) is int for k in state["state"])
        and set(state["state"]) == (set(ids) if completed_steps else set()),
        "Adam state parameter IDs differ",
    )
    for index, parameter in zip(ids, model.parameters(), strict=True):
        if not completed_steps:
            break
        values = state["state"][index]
        _keys(values, {"step", "exp_avg", "exp_avg_sq"}, "Adam parameter state")
        for name, value in values.items():
            _require(
                type(value) is torch.Tensor
                and value.device.type == "cpu"
                and value.dtype == torch.float32
                and bool(torch.isfinite(value).all())
                and value.shape == (() if name == "step" else parameter.shape),
                f"Adam tensor differs: {name}",
            )
        _require(values["step"].item() == completed_steps, "Adam step differs from committed count")
        _require(bool((values["exp_avg_sq"] >= 0).all()), "Adam second moment must be nonnegative")


def _body_hash(raw):
    parts = raw.split(b"\n", 2)
    _require(len(parts) == 3 and parts[0] == b"REPIXEL-CKPT-1", "invalid checkpoint header")
    digest = hashlib.sha256(parts[2]).hexdigest()
    _require(parts[1] == digest.encode("ascii"), "checkpoint body checksum differs")
    return digest


def checkpoint_body_hash(path):
    """Check the A027 header/body checksum without accepting payload identities."""
    from repixel.training.checkpoint import MAX_CHECKPOINT_BYTES

    return _body_hash(_bounded_read(path, MAX_CHECKPOINT_BYTES))


def _source_identity(config, manifest):
    paths = [
        "training/train_spatial.py",
        "src/repixel/training/engine.py",
        "src/repixel/training/checkpoint.py",
        "src/repixel/training/tracking.py",
        "src/repixel/training/reproducibility.py",
        "src/repixel/data/dataset.py",
        "src/repixel/data/manifests.py",
        "src/repixel/data/augmentation.py",
        "src/repixel/data/degradation.py",
        "src/repixel/models/spatial/upsampling.py",
    ]
    paths.append("src/" + MODEL_MODULES[config["model"]["architecture"]].replace(".", "/") + ".py")
    sources = {"code:" + p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}
    sources["run_config"] = canonical_hash(config)
    sources.update(
        {
            "data:" + r["source_id"]: r["provenance"]["source_manifest_sha256"]
            for r in manifest["records"]
        }
    )
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=5,
    ).stdout.strip()
    dirty = bool(
        subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=normal"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
    )
    return commit, sources, dirty


def run_training(
    config,
    manifest,
    *,
    data_root,
    tracking_dir,
    expected_config_hash,
    expected_manifest_hash,
    expected_protocol_hash,
    resume_checkpoint=None,
    expected_checkpoint_hash=None,
    allow_long_run=False,
    stop_requested=None,
    on_step=None,
):
    """Train one bounded invocation and save full valid state before terminal tracking.

    Expected hashes come from an independently approved caller/config/manifest,
    never from the loaded checkpoint. Resume keeps the absolute target unchanged,
    validates full model/Adam/RNG/cursor state and immutable terminal parentage,
    and restores global RNG only after reconstruction. Invalid inputs raise before
    tracking or updates. Runtime engine failures preserve actual progress; uncertain
    or invalid optimizer/model state produces no resumable checkpoint. Tracking I/O
    failure raises, without inventing a terminal event or successful continuation.
    """
    import numpy as np
    import torch
    from repixel.training.checkpoint import MAX_CHECKPOINT_BYTES, load_checkpoint, save_checkpoint
    from repixel.training.engine import train_steps
    from repixel.training.reproducibility import configure_cpu
    from repixel.training.tracking import append_event, finish_run, read_run, start_run

    config = validate_config(
        config, expected_protocol_hash=expected_protocol_hash, allow_long_run=allow_long_run
    )
    _digest(expected_config_hash, "expected_config_hash")
    _digest(expected_manifest_hash, "expected_manifest_hash")
    _require(canonical_hash(config) == expected_config_hash, "trusted full config hash differs")
    _require(canonical_hash(manifest) == expected_manifest_hash, "trusted manifest hash differs")
    manifest = deepcopy(manifest)
    _require(stop_requested is None or callable(stop_requested), "stop_requested must be callable")
    _require(on_step is None or callable(on_step), "on_step must be callable")
    _require(
        (resume_checkpoint is None) == (expected_checkpoint_hash is None),
        "resume requires an independently supplied checkpoint body hash",
    )
    samples = _load_data(manifest, data_root, config)
    payload = None
    start_step = 0
    parent_run = parent_hash = None
    cursor = {"batch_index": 0, "sample_offset": 0}
    if resume_checkpoint is not None:
        _digest(expected_checkpoint_hash, "expected_checkpoint_hash")
        raw_checkpoint = _bounded_read(resume_checkpoint, MAX_CHECKPOINT_BYTES)
        _require(
            _body_hash(raw_checkpoint) == expected_checkpoint_hash,
            "trusted checkpoint body hash differs",
        )
        # Validate and parse the exact same bounded snapshot, avoiding a second
        # read of a replaceable source after checking the trusted body identity.
        with tempfile.TemporaryDirectory(prefix="repixel-spatial-checkpoint-") as private:
            snapshot = Path(private) / "checkpoint.rpx"
            snapshot.write_bytes(raw_checkpoint)
            payload = load_checkpoint(
                snapshot,
                expected_config_hash=expected_config_hash,
                expected_manifest_hash=expected_manifest_hash,
            )
        _require(
            payload["protocol_hash"] == expected_protocol_hash
            and payload["config"] == config
            and payload["manifest"] == manifest,
            "checkpoint protocol/config/manifest differs",
        )
        start_step, cursor = payload["completed_steps"], payload["data_cursor"]
        _require(start_step <= config["engine"]["max_steps"], "checkpoint exceeds absolute target")
        parent_run, parent_hash = payload["lineage"]["run_id"], expected_checkpoint_hash
        parent = read_run(parent_run)
        _require(
            payload["lineage"] == parent["metadata"]["lineage"],
            "checkpoint lineage differs from immutable parent",
        )
        terminal = parent["events"][-1]
        _require(
            terminal["status"] in {"completed", "interrupted", "failed"}
            and terminal["actual_steps"] == start_step
            and terminal["checkpoint_sha256"] == parent_hash,
            "checkpoint is not the parent's exact terminal committed state",
        )
    batches = _Batches(samples, config, start_step, cursor)
    environment = configure_cpu(config["seed"], **config["reproducibility"])
    module = importlib.import_module(MODEL_MODULES[config["model"]["architecture"]])
    model = module.build_model(config["model"])
    optimizer = _make_optimizer(model, config)
    if payload is not None:
        _validate_state(model, optimizer, payload, start_step)
        model.load_state_dict(payload["model"], strict=True)
        optimizer.load_state_dict(payload["optimizer"])
    commit, sources, dirty = _source_identity(config, manifest)
    environment["source_worktree_dirty"] = dirty
    environment["source_commit_role"] = "checkout_ancestry_actual_code_bound_by_source_hashes"
    provenance = {
        "experiment_id": RECIPE_ID,
        "protocol_id": PROTOCOL_ID,
        "protocol_hash": expected_protocol_hash,
        "source_commit": commit,
        "source_hashes": sources,
        "manifest_hash": expected_manifest_hash,
        "license_register_sha256": hashlib.sha256(
            (ROOT / "research/license_register.json").read_bytes()
        ).hexdigest(),
        "environment": environment,
        "seed": config["seed"],
        "parent_run_id": parent_run,
        "parent_checkpoint_hash": parent_hash,
        "start_step": start_step,
    }
    run_id = start_run({**config["engine"], "tracking_dir": str(tracking_dir)}, provenance)
    append_event(run_id, {"status": "running"})
    callbacks = []

    def observe(event):
        callbacks.append(dict(event))
        append_event(run_id, dict(event))
        if on_step is not None:
            on_step(dict(event))

    hook = optimizer.register_step_post_hook(batches.commit)
    began = time.monotonic()
    if payload is not None:
        random.setstate(payload["rng"]["python"])
        np.random.set_state(payload["rng"]["numpy"])
        torch.set_rng_state(payload["rng"]["torch"])
    try:
        result = train_steps(
            model,
            optimizer,
            batches,
            config=config["engine"],
            start_step=start_step,
            stop_requested=stop_requested or (lambda: False),
            on_step=observe,
        )
    except (Exception, KeyboardInterrupt) as error:
        # A026 runtime faults normally return their own precise result. Preflight
        # faults before any commit can still terminalize an explicitly running run.
        if batches.commits:
            raise RuntimeError(
                "training raised after commits; result evidence unavailable"
            ) from error
        result = {
            "status": "interrupted" if isinstance(error, KeyboardInterrupt) else "failed",
            "stop_reason": "adapter_engine_error",
            "completed_steps": start_step,
            "steps_this_run": 0,
            "losses": [],
            "elapsed_seconds": time.monotonic() - began,
            "error_type": type(error).__name__,
            "error": str(error),
        }
    finally:
        hook.remove()
    # A028 run directories contain only its immutable metadata/events. Store
    # checkpoint artifacts separately; their body identity is the terminal link.
    checkpoint_directory = Path(run_id).parent / "checkpoints"
    checkpoint_path = str(checkpoint_directory / (Path(run_id).name + ".rpx"))
    digest = None
    engine_result = deepcopy(result)
    checkpoint_error = None
    try:
        _require(not result.get("optimizer_state_uncertain"), "optimizer state is uncertain")
        _require(batches.commits == result["steps_this_run"], "committed count differs from engine")
        state = {
            "checkpoint_version": 1,
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "scheduler": None,
            "rng": {
                "python": random.getstate(),
                "numpy": np.random.get_state(),
                "torch": torch.get_rng_state(),
            },
            "data_cursor": batches.committed,
            "completed_steps": result["completed_steps"],
            "config": config,
            "config_hash": expected_config_hash,
            "protocol_hash": expected_protocol_hash,
            "manifest": manifest,
            "manifest_hash": expected_manifest_hash,
            "source_hashes": {
                r["source_id"]: r["provenance"]["source_manifest_sha256"]
                for r in manifest["records"]
            },
            "lineage": {
                "run_id": run_id,
                "parent_run_id": parent_run,
                "parent_checkpoint_hash": parent_hash,
            },
        }
        _require(
            all(p.grad is None for p in model.parameters()), "pending gradients cannot be saved"
        )
        _validate_state(model, optimizer, state, result["completed_steps"])
        _Batches(samples, config, result["completed_steps"], batches.committed)
        checkpoint_directory.mkdir(mode=0o700, exist_ok=True)
        _require(not checkpoint_directory.is_symlink(), "checkpoint directory cannot be a symlink")
        digest = save_checkpoint(checkpoint_path, state)
    except (Exception, KeyboardInterrupt) as error:
        checkpoint_error = {"error_type": type(error).__name__, "error": str(error)}
        if result["status"] != "failed" and not result.get("optimizer_state_uncertain"):
            result = {
                **result,
                "status": "failed",
                "stop_reason": "checkpoint_unavailable",
                **checkpoint_error,
            }
    finish_run(run_id, {**result, **({"checkpoint_hash": digest} if digest else {})})
    return {
        "result": result,
        "engine_result": engine_result,
        "checkpoint_error": checkpoint_error,
        "run_id": run_id,
        "checkpoint_path": checkpoint_path if digest else None,
        "checkpoint_hash": digest,
        "config_hash": expected_config_hash,
        "manifest_hash": expected_manifest_hash,
        "protocol_hash": expected_protocol_hash,
        "data_cursor": batches.committed,
        "observed_step_callbacks": callbacks,
        "quality_claim": "plumbing_only_not_S1",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/training/spatial.json")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--tracking-dir", type=Path, required=True)
    for name in ("config", "manifest", "protocol"):
        parser.add_argument(f"--expected-{name}-hash", required=True)
    parser.add_argument("--resume-checkpoint", type=Path)
    parser.add_argument("--expected-checkpoint-hash")
    parser.add_argument("--allow-long-run", action="store_true")
    args = parser.parse_args(argv)
    stopped = False

    def stop(signum, frame):
        nonlocal stopped
        stopped = True

    prior = {s: signal.signal(s, stop) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        summary = run_training(
            read_json(args.config, limit=65_536),
            read_json(args.manifest),
            data_root=args.data_root,
            tracking_dir=args.tracking_dir,
            expected_config_hash=args.expected_config_hash,
            expected_manifest_hash=args.expected_manifest_hash,
            expected_protocol_hash=args.expected_protocol_hash,
            resume_checkpoint=args.resume_checkpoint,
            expected_checkpoint_hash=args.expected_checkpoint_hash,
            allow_long_run=args.allow_long_run,
            stop_requested=lambda: stopped,
        )
        print(json.dumps(summary, sort_keys=True, allow_nan=False))
        return 0 if summary["result"]["status"] == "completed" else 2
    except (Exception, KeyboardInterrupt) as error:
        print(
            json.dumps(
                {"status": "failed", "error_type": type(error).__name__, "error": str(error)}
            ),
            file=sys.stderr,
        )
        return 2
    finally:
        for signum, handler in prior.items():
            signal.signal(signum, handler)


if __name__ == "__main__":
    raise SystemExit(main())
