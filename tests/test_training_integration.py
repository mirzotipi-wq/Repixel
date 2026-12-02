"""Frozen P0 acceptance: twelve scalar CPU updates, never an image-quality claim.

One test invocation launches one isolated process. It composes the public
A021-A029 interfaces, retains bounded evidence until all assertions finish, then
removes its private artifacts. Re-running this test is a separate reproduction,
not an extra trajectory or seed within an invocation. Optional Torch is never
imported during collection. The historical proposal's numerical protocol stays
frozen; current continuation authorization is recorded outside that old plan.
"""

from collections import Counter
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "ReplicateResidual-SDR-v1/P0-phase-plumbing-v1"
MATRIX_SHA256 = "a9617975efee67663790d1e935ea43118a63505cff59b9df50463d21d342ae4d"
SPEC_SHA256 = "04efea33d8d20a7719a8198a6e8749ec74074e10f6232111ab5c0b52ff0c5dad"
PROTOCOL_SHA256 = "71df7957d696a4b6bf185ebfe12812ee6296064c232e5421b976099c183818a8"
LICENSE_REGISTER_SHA256 = "a928de76ebe95532073af998a25f01076562eae09206836489a531dfeabcb3f7"
CONFIG = {
    "device": "cpu",
    "precision": "fp32",
    "loss": "mse",
    "batch_size": 1,
    "accumulation_steps": 1,
    "max_steps": 4,
    "max_wall_seconds": 15,
}
HAS_CPU_TRAINING = sys.platform.startswith("linux") and all(
    importlib.util.find_spec(name) is not None for name in ("numpy", "torch")
)
ACTUAL_UPDATES = []


def _json_bytes(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def _git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, timeout=5).strip()


def _approved_protocol():
    """Establish a trusted protocol independently of A027's supplied hash."""
    matrix = (ROOT / "configs/research/experiment_matrix.json").read_bytes()
    assert _sha256(matrix) == MATRIX_SHA256
    assert _sha256((ROOT / "research/implementation_spec.md").read_bytes()) == SPEC_SHA256
    p0 = next(row for row in json.loads(matrix)["experiments"] if row["id"] == "P0")
    assert p0["protocol"] == PROTOCOL
    assert _sha256(_json_bytes(p0)) == PROTOCOL_SHA256
    return p0


def _license_evidence():
    raw = (ROOT / "research/license_register.json").read_bytes()
    assert _sha256(raw) == LICENSE_REGISTER_SHA256
    register = json.loads(raw)
    assert len(register["reviewed_manifests"]) == 7
    assert len(register["reference_artifacts"]) == 28
    assert register["acquisitions"] == []
    for entry in register["reviewed_manifests"]:
        assert _sha256((ROOT / entry["path"]).read_bytes()) == entry["sha256"]
    for entry in register["reference_artifacts"]:
        assert entry["acquired"] is False
        assert entry["allowed_use_decision"]["code_data_weights_acquisition"].startswith("blocked")
    license_entry = register["original_material"][0]["license_evidence"]
    assert _sha256((ROOT / license_entry["path"]).read_bytes()) == license_entry["sha256"]
    return register


def _assert_state_equal(left, right):
    """Compare actual model/optimizer/RNG trees, including exact tensor bytes."""
    import numpy as np
    import torch

    assert type(left) is type(right), (type(left), type(right))
    if isinstance(left, (np.ndarray, torch.Tensor)):
        assert left.dtype == right.dtype and left.shape == right.shape
        if isinstance(left, torch.Tensor):
            left, right = left.detach().numpy(), right.detach().numpy()
        assert left.tobytes() == right.tobytes()
    elif isinstance(left, dict):
        assert list(left) == list(right)
        for key in left:
            _assert_state_equal(left[key], right[key])
        if hasattr(left, "_metadata"):
            _assert_state_equal(left._metadata, right._metadata)
    elif isinstance(left, (list, tuple)):
        assert len(left) == len(right)
        for a, b in zip(left, right, strict=True):
            _assert_state_equal(a, b)
    else:
        assert left == right


def _rng_state():
    import numpy as np
    import torch

    return {
        "python": random.getstate(),
        "numpy": np.random.get_state(),
        "torch": torch.get_rng_state(),
    }


def _rng_digest(state):
    return _sha256(
        _json_bytes(
            {
                "python": state["python"],
                "numpy": [
                    state["numpy"][0],
                    state["numpy"][1].tolist(),
                    *state["numpy"][2:],
                ],
                "torch": state["torch"].tolist(),
            }
        )
    )


def _manifested_data(directory, p0, source_hashes, checks):
    import numpy as np
    import torch

    from repixel.data.acquisition import AcquisitionError, acquire, validate_acquisition
    from repixel.data.dataset import PairDataset, collate_samples
    from repixel.data.degradation import make_pair
    from repixel.data.manifests import content_digest, validate_manifest
    from repixel.data.synthetic import generate_spatial

    originals, arrays, sources = (directory / name for name in ("originals", "arrays", "sources"))
    for path in (originals, arrays, sources):
        path.mkdir()
    records, expected = [], []
    y, x = np.indices((32, 32))
    phase = np.where((x + y) % 2 == 0, 1.0, -1.0)
    for k in range(16):
        split = "train" if k < 8 else "validation" if k < 12 else "test"
        source_id = f"p0-original-k{k:02d}"
        background = (
            np.float64(0.20)
            + np.float64(0.02) * np.float64(k)
            + np.float64(0.01) * np.arange(3, dtype=np.float64)
        )
        oracle = (background[:, None, None] + np.float64(0.05) * phase[None]).astype("<f4")
        hr, generated = generate_spatial(
            {
                "family": "checkerboard",
                "height": 32,
                "width": 32,
                "seed": 19,
                "source_id": source_id,
                "split": split,
                "parameters": {
                    "cell_size": 1,
                    "phase_xy": [1, 0],
                    "background": (background - np.float64(0.05)).tolist(),
                    "amplitude": 0.1,
                },
            }
        )
        assert hr.tobytes() == oracle.tobytes()
        generator = generated["generator"]
        assert generator["code_sha256"] == source_hashes["src/repixel/data/synthetic.py"]
        assert (
            _sha256(_json_bytes(generated["source_manifest"]))
            == generated["provenance"]["source_manifest_sha256"]
        )
        # Preserve A024's original descriptor and bind the P0 adapter/split in a
        # new explicit source manifest, rather than rewriting that descriptor.
        source = {
            "schema_version": 1,
            "source_id": source_id,
            "split": split,
            "origin": "original_generated",
            "license": "Apache-2.0",
            "attribution": "RePixel original synthetic author; A030 /root/a030",
            "no_external_assets": True,
            "seed": 19,
            "generator": generator,
            "generator_source_manifest": generated["source_manifest"],
            "generator_source_manifest_sha256": generated["provenance"]["source_manifest_sha256"],
            "fixture_adapter_sha256": source_hashes["tests/test_training_integration.py"],
            "protocol_id": PROTOCOL,
            "protocol_sha256": PROTOCOL_SHA256,
            "formula": p0["dataset"]["formula"],
            "k": k,
        }
        source_file = sources / f"{source_id}.json"
        source_file.write_bytes(_json_bytes(source))
        source_digest = _sha256(source_file.read_bytes())
        assert json.loads(source_file.read_bytes()) == source
        lr, retained, degradation = make_pair(hr, scale=2, source_id=source_id, seed=19)
        assert retained.tobytes() == oracle.tobytes()
        box_oracle = (
            oracle.reshape(3, 16, 2, 16, 2).mean(axis=(2, 4), dtype=np.float64).astype("<f4")
        )
        assert lr.tobytes() == box_oracle.tobytes()
        expected.append({"lr": lr, "hr": retained})
        refs = {}
        for name, value in expected[-1].items():
            filename = f"{source_id}-{name}.bin"
            raw = value.tobytes(order="C")
            original = originals / filename
            original.write_bytes(raw)
            acquisition = {
                "artifact_id": filename,
                "source_uri": original.as_uri(),
                "license_id": source["license"],
                "attribution": source["attribution"],
                "sha256": _sha256(raw),
                "byte_size": len(raw),
                "split_id": split,
                "allowed_use_decision": "approved_original_synthetic",
            }
            assert validate_acquisition(acquisition)["source_kind"] == "local"
            if not records and name == "lr":
                with checks.assertRaisesRegex(AcquisitionError, "opt_in"):
                    acquire(acquisition, arrays / "no-opt-in.bin")
                with checks.assertRaisesRegex(AcquisitionError, "external acquisition"):
                    acquire(
                        {**acquisition, "source_uri": "https://example.invalid/p0.bin"},
                        arrays / "blocked-external.bin",
                        opt_in=True,
                    )
                with checks.assertRaisesRegex(AcquisitionError, "checksum"):
                    acquire(
                        {**acquisition, "sha256": "0" * 64},
                        arrays / "bad-checksum.bin",
                        opt_in=True,
                    )
                assert list(arrays.iterdir()) == []
            acquired = acquire(acquisition, arrays / filename, opt_in=True)
            assert acquired.read_bytes() == raw
            refs[name] = {
                "path": filename,
                "dtype": value.dtype.str,
                "shape": list(value.shape),
                "sha256": content_digest(raw, dtype=value.dtype.str, shape=value.shape),
            }
        assert generated["content_sha256"]["hr"] == refs["hr"]["sha256"]
        records.append(
            {
                "schema_version": 1,
                "schema_id": "SampleRecord-v1",
                "sample_id": f"p0-pair-k{k:02d}",
                "source_id": source_id,
                "split": split,
                "scale": 2,
                "protocol_id": "ReplicateResidual-SDR-v1",
                "color_profile": "linear_srgb_d65_sdr_v1",
                "exposure": 1.0,
                "seed": 19,
                "generator": generator,
                "provenance": {
                    **{
                        key: source[key]
                        for key in ("origin", "license", "attribution", "no_external_assets")
                    },
                    "source_manifest_sha256": source_digest,
                },
                "degradation": degradation,
                "lineage": {"parent_ids": [], "augmentation": {"type": "identity"}},
                "metadata": {"p0_k": k},
                **refs,
            }
        )
    manifest = {"schema_version": 1, "schema_id": "SampleRecord-v1", "records": records}
    assert validate_manifest(manifest) is manifest
    assert Counter(record["split"] for record in records) == {
        "train": 8,
        "validation": 4,
        "test": 4,
    }
    assert len({record["source_id"] for record in records}) == 16
    assert len({record[name]["sha256"] for record in records for name in ("lr", "hr")}) == 32
    for field in ("license", "attribution"):
        invalid = deepcopy(manifest)
        del invalid["records"][0]["provenance"][field]
        with checks.assertRaisesRegex(ValueError, "missing fields"):
            validate_manifest(invalid)
    invalid = deepcopy(manifest)
    invalid["records"][8]["hr"] = deepcopy(records[0]["hr"])
    with checks.assertRaisesRegex(ValueError, "duplicate image content.*split leakage"):
        validate_manifest(invalid)
    invalid = deepcopy(manifest)
    invalid["records"][8]["source_id"] = records[0]["source_id"]
    invalid["records"][8]["degradation"]["source_id"] = records[0]["source_id"]
    with checks.assertRaisesRegex(ValueError, "source/parent split leakage"):
        validate_manifest(invalid)
    manifest_file = directory / "manifest.json"
    manifest_file.write_bytes(_json_bytes(manifest))
    assert validate_manifest(json.loads(manifest_file.read_bytes())) == manifest

    def load_array(ref):
        path = (arrays / ref["path"]).resolve(strict=True)
        assert path.is_relative_to(arrays.resolve()) and not (arrays / ref["path"]).is_symlink()
        return np.frombuffer(path.read_bytes(), dtype=ref["dtype"]).reshape(ref["shape"]).copy()

    def corrupt_array(ref):
        value = load_array(ref)
        value.flat[0] += np.float32(0.01)
        return value

    corrupt_dataset = PairDataset(records, load_array=corrupt_array, transform=None)
    with checks.assertRaisesRegex(ValueError, "content hash mismatch"):
        corrupt_dataset[0]
    dataset = PairDataset(records, load_array=load_array, transform=None)
    loader = torch.utils.data.DataLoader(
        dataset, batch_size=1, shuffle=False, num_workers=0, collate_fn=collate_samples
    )
    batches = list(loader)
    assert len(batches) == 16
    for k, batch in enumerate(batches):
        assert batch["metadata"][0]["metadata"]["p0_k"] == k
        assert batch["metadata"][0]["lineage"]["augmentation"] == {"type": "identity"}
        assert "runtime_augmentation" not in batch["metadata"][0]
        for name in ("lr", "hr"):
            assert batch[name].dtype == torch.float32 and batch[name].device.type == "cpu"
            assert batch[name][0].numpy().tobytes() == expected[k][name].tobytes()
        assert tuple(batch["lr"].shape) == (1, 3, 16, 16)
        assert tuple(batch["hr"].shape) == (1, 3, 32, 32)
    return manifest, batches


def _execute_p0(directory):
    import resource

    import numpy as np
    import torch

    from repixel.training.checkpoint import load_checkpoint, save_checkpoint
    from repixel.training.engine import train_steps
    from repixel.training.reproducibility import configure_cpu
    from repixel.training.tracking import append_event, finish_run, read_run, start_run

    checks = unittest.TestCase()
    p0, register = _approved_protocol(), _license_evidence()
    source_commit = _git("rev-parse", "HEAD")
    assert not _git("status", "--porcelain"), "P0 acceptance requires a clean source checkout"
    modules = [
        "data.acquisition",
        "data.manifests",
        "data.degradation",
        "data.synthetic",
        "data.augmentation",
        "data.dataset",
        "training.engine",
        "training.checkpoint",
        "training.tracking",
        "training.reproducibility",
    ]
    paths = [
        "tests/test_training_integration.py",
        "research/implementation_spec.md",
        "configs/research/experiment_matrix.json",
        "research/license_register.json",
        "LICENSE",
        *[entry["path"] for entry in register["reviewed_manifests"]],
    ]
    for name in modules:
        path = "src/repixel/" + name.replace(".", "/") + ".py"
        assert Path(importlib.import_module("repixel." + name).__file__).resolve() == ROOT / path
        paths.append(path)
    source_hashes = {path: _sha256((ROOT / path).read_bytes()) for path in paths}
    environment = configure_cpu(19, threads=1, deterministic=True)
    manifest, batches = _manifested_data(directory, p0, source_hashes, checks)
    manifest_hash, config_hash = _sha256(_json_bytes(manifest)), _sha256(_json_bytes(CONFIG))
    source_manifests = {
        record["source_id"]: record["provenance"]["source_manifest_sha256"]
        for record in manifest["records"]
    }
    provenance = {
        "experiment_id": "P0",
        "protocol_id": PROTOCOL,
        "protocol_hash": PROTOCOL_SHA256,
        "source_commit": source_commit,
        "source_hashes": source_hashes,
        "manifest_hash": manifest_hash,
        "license_register_sha256": LICENSE_REGISTER_SHA256,
        "environment": environment,
        "seed": 19,
    }
    train_batches = batches[:4]
    assert [b["metadata"][0]["metadata"]["p0_k"] for b in train_batches] == [0, 1, 2, 3]

    class PhaseModel(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.theta = torch.nn.Parameter(torch.zeros((), dtype=torch.float32))
            y, x = torch.meshgrid(torch.arange(32), torch.arange(32), indexing="ij")
            self.register_buffer("phase", (1 - 2 * ((x + y) % 2)).float()[None, None])

        def forward(self, lr):
            bilinear = torch.nn.functional.interpolate(
                lr, scale_factor=2, mode="bilinear", align_corners=False, antialias=False
            )
            return bilinear + self.theta * self.phase

    def fresh():
        current_environment = configure_cpu(19, threads=1, deterministic=True)
        assert current_environment == environment
        model = PhaseModel()
        optimizer = torch.optim.SGD(model.parameters(), lr=0.1, momentum=0, weight_decay=0)
        assert model.theta.item() == 0.0
        return model, optimizer

    initial_model, initial_optimizer = fresh()
    with torch.no_grad():
        initial_maxabs = max(
            (
                initial_model(batch["lr"])
                - torch.nn.functional.interpolate(
                    batch["lr"],
                    scale_factor=2,
                    mode="bilinear",
                    align_corners=False,
                    antialias=False,
                )
            )
            .abs()
            .max()
            .item()
            for batch in batches
        )
    assert initial_maxabs <= 1e-6

    def load_verified(path):
        restored = load_checkpoint(
            path, expected_config_hash=config_hash, expected_manifest_hash=manifest_hash
        )
        assert restored["protocol_hash"] == _sha256(_json_bytes(_approved_protocol()))
        assert restored["source_hashes"] == source_manifests
        assert restored["config"] == CONFIG and restored["manifest"] == manifest
        return restored

    def segment(label, model, optimizer, *, start=0, parent=None, interrupt=False):
        ancestry = {
            "start_step": start,
            "parent_run_id": parent["run_id"] if parent else None,
            "parent_checkpoint_hash": parent["checkpoint_hash"] if parent else None,
        }
        run_id = start_run(
            {**CONFIG, "tracking_dir": str(directory / "runs")}, provenance | ancestry
        )
        append_event(run_id, {"status": "running"})
        events, updates = [], []

        def before_update(*args):
            assert len(ACTUAL_UPDATES) < 12, "P0 total optimizer-update budget exhausted"

        def after_update(*args):
            theta = model.theta.detach().item()
            assert math.isfinite(theta)
            updates.append(theta)
            ACTUAL_UPDATES.append(
                {"segment": label, "absolute_step": start + len(updates), "theta": theta}
            )

        def on_step(event):
            events.append(dict(event))
            append_event(run_id, dict(event))

        pre_hook = optimizer.register_step_pre_hook(before_update)
        post_hook = optimizer.register_step_post_hook(after_update)
        try:
            result = train_steps(
                model,
                optimizer,
                train_batches[start:],
                config=CONFIG,
                start_step=start,
                stop_requested=lambda: interrupt and len(events) == 2,
                on_step=on_step,
            )
        finally:
            pre_hook.remove()
            post_hook.remove()
        target = 2 if interrupt else 4
        assert result["completed_steps"] == target
        assert result["steps_this_run"] == len(updates) == len(events) == target - start
        assert result["status"] == ("interrupted" if interrupt else "completed")
        assert result["stop_reason"] == ("stop_requested" if interrupt else "max_steps")
        assert all(math.isfinite(loss) and loss >= 0 for loss in result["losses"])
        assert [event["loss"] for event in events] == result["losses"]
        assert all(parameter.grad is None for parameter in model.parameters())
        payload = {
            "checkpoint_version": 1,
            "model": deepcopy(model.state_dict()),
            "optimizer": deepcopy(optimizer.state_dict()),
            "scheduler": None,
            "rng": _rng_state(),
            "data_cursor": {"batch_index": target, "sample_offset": 0},
            "completed_steps": result["completed_steps"],
            "config": CONFIG,
            "config_hash": config_hash,
            "protocol_hash": PROTOCOL_SHA256,
            "manifest": manifest,
            "manifest_hash": manifest_hash,
            "source_hashes": source_manifests,
            "lineage": {
                "run_id": run_id,
                **{key: ancestry[key] for key in ("parent_run_id", "parent_checkpoint_hash")},
            },
        }
        checkpoint = directory / f"{label}.ckpt"
        checkpoint_hash = save_checkpoint(checkpoint, payload)
        raw = checkpoint.read_bytes()
        magic, recorded, body = raw.split(b"\n", 2)
        assert magic == b"REPIXEL-CKPT-1"
        assert checkpoint_hash == recorded.decode() == _sha256(body)
        assert checkpoint_hash != _sha256(raw)
        _assert_state_equal(load_verified(checkpoint), payload)
        # The saved, loaded checkpoint is registered before any child can start.
        finish_run(run_id, {**result, "checkpoint_hash": checkpoint_hash})
        history = read_run(run_id)
        assert history["metadata"]["config"] == CONFIG
        assert history["metadata"]["config_sha256"] == config_hash
        assert history["metadata"]["provenance"] == provenance | ancestry
        terminal = history["events"][-1]
        assert terminal["data"] == {**result, "checkpoint_hash": checkpoint_hash}
        assert terminal["actual_steps"] == target and terminal["steps_this_run"] == target - start
        assert terminal["peak_rss_bytes"] is None and terminal["external_usage"] is None
        assert terminal["started_at"] and terminal["ended_at"]
        return {
            "run_id": run_id,
            "checkpoint_hash": checkpoint_hash,
            "checkpoint_file_sha256": _sha256(raw),
            "checkpoint": checkpoint,
            "payload": payload,
            "result": result,
            "updates": updates,
            "events": events,
            "history": history,
            "model": model,
        }

    uninterrupted = segment("uninterrupted", initial_model, initial_optimizer)
    repeat = segment("repeat", *fresh())
    parent = segment("interrupted", *fresh(), interrupt=True)
    parent_files = {path.name: path.read_bytes() for path in Path(parent["run_id"]).glob("*.json")}
    parent_checkpoint = parent["checkpoint"].read_bytes()
    restored = load_verified(parent["checkpoint"])
    assert restored["data_cursor"] == {"batch_index": 2, "sample_offset": 0}
    assert restored["completed_steps"] == 2
    assert restored["lineage"]["run_id"] == parent["run_id"]
    resumed_model, resumed_optimizer = fresh()
    resumed_model.load_state_dict(restored["model"])
    resumed_optimizer.load_state_dict(restored["optimizer"])
    # Deliberately advance all three RNGs, then prove actual restoration before
    # continuing. The scalar fixture itself consumes no random training values.
    random.random(), np.random.random(), torch.rand(())
    assert _rng_digest(_rng_state()) != _rng_digest(restored["rng"])
    random.setstate(restored["rng"]["python"])
    np.random.set_state(restored["rng"]["numpy"])
    torch.set_rng_state(restored["rng"]["torch"])
    _assert_state_equal(_rng_state(), restored["rng"])
    resumed = segment(
        "resumed",
        resumed_model,
        resumed_optimizer,
        start=restored["data_cursor"]["batch_index"],
        parent=parent,
    )
    assert parent_checkpoint == parent["checkpoint"].read_bytes()
    assert parent_files == {
        path.name: path.read_bytes() for path in Path(parent["run_id"]).glob("*.json")
    }
    assert read_run(parent["run_id"])["events"][-1]["status"] == "interrupted"
    assert resumed["history"]["metadata"]["lineage"] == {
        "run_id": resumed["run_id"],
        "parent_run_id": parent["run_id"],
        "parent_checkpoint_hash": parent["checkpoint_hash"],
    }
    assert (
        len(ACTUAL_UPDATES)
        == sum(run["result"]["steps_this_run"] for run in (uninterrupted, repeat, parent, resumed))
        == 12
    )
    training_seconds = sum(
        run["result"]["elapsed_seconds"] for run in (uninterrupted, repeat, parent, resumed)
    )
    assert training_seconds <= p0["budget"]["parts_seconds"]["three_training_trajectories"]
    assert uninterrupted["result"]["losses"] == repeat["result"]["losses"]
    assert (
        uninterrupted["result"]["losses"]
        == parent["result"]["losses"] + resumed["result"]["losses"]
    )
    for run in (repeat, resumed):
        for field in ("model", "optimizer", "rng", "data_cursor"):
            _assert_state_equal(uninterrupted["payload"][field], run["payload"][field])
    trajectories = [
        uninterrupted["updates"],
        repeat["updates"],
        parent["updates"] + resumed["updates"],
    ]
    assert trajectories[0] == trajectories[1] == trajectories[2]
    assert all(after != before for before, after in zip([0.0, *trajectories[0]], trajectories[0]))
    prediction_maxabs = 0.0
    with torch.no_grad():
        for batch in batches:
            prediction = uninterrupted["model"](batch["lr"])
            assert torch.isfinite(prediction).all()
            for run in (repeat, resumed):
                difference = (prediction - run["model"](batch["lr"])).abs().max().item()
                prediction_maxabs = max(prediction_maxabs, difference)
    assert prediction_maxabs <= 1e-7
    retained_bytes = sum(path.stat().st_size for path in directory.rglob("*") if path.is_file())
    peak_rss_bytes = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    assert retained_bytes <= p0["budget"]["artifact_bytes"]
    assert peak_rss_bytes <= p0["budget"]["rss_bytes"]
    return {
        "schema_version": 1,
        "experiment_id": "P0",
        "source_commit": source_commit,
        "source_checkout": str(ROOT),
        "source_worktree_clean": True,
        "source_hashes": source_hashes,
        "protocol_id": PROTOCOL,
        "protocol_sha256": PROTOCOL_SHA256,
        "config": CONFIG,
        "config_sha256": config_hash,
        "manifest_sha256": manifest_hash,
        "source_manifest_sha256": source_manifests,
        "content_sha256": [
            {
                "source_id": record["source_id"],
                "split": record["split"],
                **{key: record[key]["sha256"] for key in ("lr", "hr")},
            }
            for record in manifest["records"]
        ],
        "environment": environment,
        "license_manifest_count": 7,
        "license_reference_count": 28,
        "split_counts": {"train": 8, "validation": 4, "test": 4},
        "training_example_indices": [0, 1, 2, 3],
        "loader_workers": 0,
        "actual_optimizer_updates": ACTUAL_UPDATES,
        "total_actual_updates": len(ACTUAL_UPDATES),
        "summed_engine_training_seconds": training_seconds,
        "initial_bilinear_maxabs": initial_maxabs,
        "final_prediction_maxabs": prediction_maxabs,
        "exact_final_parameter_optimizer_rng_cursor_equality": True,
        "restored_rng_sha256": _rng_digest(restored["rng"]),
        "parent_history_unchanged": True,
        "parent_checkpoint_unchanged": True,
        "parent_history_file_sha256": {name: _sha256(raw) for name, raw in parent_files.items()},
        "peak_child_rss_bytes": peak_rss_bytes,
        "retained_artifact_bytes_before_cleanup": retained_bytes,
        "negative_controls_passed": [
            "acquisition_without_opt_in",
            "external_acquisition",
            "acquisition_checksum",
            "missing_license",
            "missing_attribution",
            "cross_split_content",
            "cross_split_source",
            "loader_content_corruption",
        ],
        "runs": [
            {
                "run_id": run["run_id"],
                "result": run["result"],
                "step_events": run["events"],
                "theta_updates": run["updates"],
                "checkpoint_body_sha256": run["checkpoint_hash"],
                "checkpoint_file_sha256": run["checkpoint_file_sha256"],
                "checkpoint_cursor": run["payload"]["data_cursor"],
                "lineage": run["payload"]["lineage"],
                "event_statuses": [event["status"] for event in run["history"]["events"]],
                "history_sha256": _sha256(_json_bytes(run["history"])),
                "tracking_wall_seconds": run["history"]["events"][-1]["wall_seconds"],
                "tracking_process_cpu_seconds": run["history"]["events"][-1]["process_cpu_seconds"],
            }
            for run in (uninterrupted, repeat, parent, resumed)
        ],
        "limitations": [
            "Scalar plumbing only; no neural upscaler, useful image quality, GPU or latency claim.",
            "Constant LR fixtures cannot establish general interpolation geometry or generalization.",
            "Same CPU/software environment only; SGD momentum zero has no momentum-state tensors.",
            "Global RNG/cursor at committed batch-one boundaries; no worker prefetch or pending gradients.",
            "RSS covers this child process; tracker run-local RSS and external usage remain unknown.",
            "Temporary checkpoint/run records are read and verified, then removed; hashes are evidence locators, not authentication.",
        ],
    }


def _child_main(directory):
    try:
        with (
            patch(
                "socket.socket.connect", side_effect=AssertionError("P0 forbids network")
            ) as connect,
            patch(
                "socket.socket.connect_ex", side_effect=AssertionError("P0 forbids network")
            ) as connect_ex,
            patch(
                "socket.create_connection", side_effect=AssertionError("P0 forbids network")
            ) as create_connection,
        ):
            evidence = _execute_p0(directory)
            evidence["python_socket_connection_attempts"] = (
                connect.call_count + connect_ex.call_count + create_connection.call_count
            )
            assert evidence["python_socket_connection_attempts"] == 0
        print(_json_bytes(evidence).decode(), flush=True)
    except BaseException:
        print(
            "P0_PARTIAL_EVIDENCE="
            + _json_bytes({"actual_optimizer_updates": ACTUAL_UPDATES}).decode(),
            file=sys.stderr,
            flush=True,
        )
        raise


class TrainingIntegrationTests(unittest.TestCase):
    @unittest.skipUnless(HAS_CPU_TRAINING, "P0 requires Linux and optional NumPy/CPU PyTorch")
    def test_frozen_p0_public_module_composition(self):
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="repixel-p0-") as temporary:
            completed = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "--p0-child", temporary],
                cwd=ROOT,
                env={
                    **os.environ,
                    "PYTHONPATH": str(ROOT / "src"),
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "OMP_NUM_THREADS": "1",
                    "MKL_NUM_THREADS": "1",
                    "OPENBLAS_NUM_THREADS": "1",
                },
                capture_output=True,
                text=True,
                timeout=85,  # Reserve five of the ninety seconds for cleanup.
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertLessEqual(len(completed.stdout.encode()), 64 * 1024)
            evidence = json.loads(completed.stdout)
        elapsed = time.monotonic() - started
        self.assertFalse(Path(temporary).exists())
        self.assertLessEqual(elapsed, 90)
        self.assertEqual(evidence["total_actual_updates"], 12)
        evidence["supervised_wall_seconds_including_startup_cleanup"] = elapsed
        evidence["retained_artifact_bytes_after_cleanup"] = 0
        evidence["cleanup_verified"] = True
        print("P0_EVIDENCE_JSON=" + _json_bytes(evidence).decode(), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--p0-child":
        _child_main(Path(sys.argv[2]))
    else:
        unittest.main()
