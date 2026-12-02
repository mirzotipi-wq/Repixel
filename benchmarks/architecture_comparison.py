#!/usr/bin/env python3
"""Matched original-data CPU comparison; measured evidence never selects a model.

The frozen protocol compares six independent architectures and one common
bilinear control. Only equal examples and optimizer updates are claimed: model
size, arithmetic, initialization and elapsed work differ. A new output directory
retains preregistration, source/data/config identities, raw predictions, safe
NumPy state arrays, progress and all timing samples. A separate process enforces
a 60-second wall ceiling, including imports. This is a tiny diagnostic protocol,
not S1, representative quality, a GPU benchmark, or model-promotion evidence.
Imports and --help need only the standard library.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import resource
import signal
import statistics
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {
    "cnn": "repixel.models.spatial.cnn",
    "residual": "repixel.models.spatial.residual",
    "residual_dense": "repixel.models.experimental.residual_dense",
    "attention": "repixel.models.experimental.attention",
    "window_transformer": "repixel.models.experimental.window_transformer",
    "multiscale": "repixel.models.experimental.multiscale",
}
SELECTED = (
    "configs/models/spatial_cnn.json",
    "configs/models/spatial_residual.json",
    "configs/training/spatial.json",
)


def canonical_hash(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode()
    ).hexdigest()


def default_plan():
    """Return the complete fixed comparison, before any optimizer work."""
    return {
        "schema_version": 1,
        "protocol_id": "A049-Matched-CPU-Diagnostic-v1",
        "purpose": "original_fixture_plumbing_only",
        "families": ["bilinear", *FAMILIES],
        "scales": [2, 4],
        "seeds": [49, 97],
        "fixtures": {
            "adapter": "benchmarks.spatial.make_fixture",
            "protocol_sha256": "cdfc1645decd0ba8990179440fa9ff82feef721849dd5756f51d2bebece620b9",
            "train_split": "train",
            "evaluation_split": "test",
            "validation_use": "retained_only_no_selection",
        },
        "training": {
            "optimizer": "SGD",
            "learning_rate": 0.001,
            "momentum": 0.0,
            "loss": "mean_squared_error",
            "updates_per_neural_trial": 2,
            "batch_size": 1,
            "ordering": "manifest_train_order_once",
            "baseline_updates": 0,
            "selection": "fixed_terminal_state_no_selection",
        },
        "evaluation": {
            "precision": "float32",
            "color": "linear_srgb_d65_sdr_v1",
            "exposure": 1.0,
            "crop_border": 0,
            "clipping": "none",
            "psnr": "PSNR-PooledRGB-LinearSDR-v1",
            "ssim": "SSIM-Gaussian11-LinearSDR-RGB-v1",
        },
        "timing": {
            "warmups": 1,
            "samples": 5,
            "input": "first_test_sample_tensor_already_resident",
            "scope": "complete_forward_call_including_each_model_input_checks",
            "clock": "perf_counter_ns",
            "tail": "nearest_rank_p95_equals_max_for_five",
            "order": "scale_then_seed_then_declared_family",
            "excludes": ["training", "imports", "input_copy", "metrics", "artifact_writes"],
        },
        "limits": {
            "max_wall_seconds": 60,
            "max_cpu_seconds": 55,
            "max_parameters_per_model": 24000,
            "max_total_updates": 48,
            "max_trials": 28,
            "max_single_file_bytes": 8 * 1024 * 1024,
            "cpu_threads": 1,
        },
    }


PLAN_SHA256 = canonical_hash(default_plan())


def validate_plan(plan, *, expected_plan_hash):
    if expected_plan_hash != PLAN_SHA256 or canonical_hash(plan) != PLAN_SHA256:
        raise ValueError("only the complete frozen A049 diagnostic protocol is executable")
    return deepcopy(plan)


def _spatial():
    spec = importlib.util.spec_from_file_location("a049_spatial", ROOT / "benchmarks/spatial.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_bindings():
    """Include transitive fixture/model/metric code and fixed selected configs."""
    paths = {
        "benchmarks/architecture_comparison.py",
        "benchmarks/spatial.py",
        "benchmarks/protocols/spatial.json",
        "src/repixel/data/synthetic.py",
        "src/repixel/data/degradation.py",
        "src/repixel/data/manifests.py",
        "src/repixel/evaluation/spatial_metrics.py",
        "src/repixel/models/spatial/upsampling.py",
        *SELECTED,
        *("src/" + name.replace(".", "/") + ".py" for name in FAMILIES.values()),
    }
    return {path: _file_hash(ROOT / path) for path in sorted(paths)}


def _write(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
    temporary.replace(path)


def _array_identity(array):
    description = {"dtype": array.dtype.str, "shape": list(array.shape)}
    digest = hashlib.sha256(
        json.dumps(description, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    )
    digest.update(array.tobytes(order="C"))
    return {**description, "sha256": digest.hexdigest()}


def _state_identity(model):
    return {
        name: _array_identity(tensor.detach().numpy())
        for name, tensor in sorted(model.state_dict().items())
    }


def compare_rows(left, right):
    """Reject unequal evidence; return descriptive differences with explicit limits.

    Call validate_receipt before comparing externally supplied records. This
    function checks compatibility, not the authenticity of arbitrary JSON.
    """
    for key in (
        "plan_sha256",
        "source_sha256",
        "dataset_sha256",
        "scale",
        "seed",
        "environment_sha256",
        "training_contract_sha256",
        "evaluation_contract_sha256",
        "timing_contract_sha256",
        "heldout_ids",
    ):
        if left.get(key) != right.get(key) or key not in left:
            raise ValueError(f"incomparable evidence: {key}")
    for row in (left, right):
        expected = 0 if row.get("family") == "bilinear" else 2
        if row.get("status") != "completed" or row.get("completed_updates") != expected:
            raise ValueError("incomplete or unequal optimizer budget")
        if len(row.get("latency", {}).get("samples_seconds", [])) != 5:
            raise ValueError("incomplete timing sample budget")
    return {
        "left": left["family"],
        "right": right["family"],
        "mse_difference": left["quality"]["pooled_mse"] - right["quality"]["pooled_mse"],
        "ssim_difference": left["quality"]["mean_ssim"] - right["quality"]["mean_ssim"],
        "median_forward_seconds_difference": (
            left["latency"]["median_seconds"] - right["latency"]["median_seconds"]
        ),
        "equal_examples_and_neural_updates": True,
        "equal_compute_or_parameter_budget": False,
        "baseline_training_exemption": "bilinear has no learned parameters or updates",
        "uncertainty": "two seeds and five sequential timings; no confidence interval or ranking",
    }


def validate_receipt(receipt, *, expected_receipt_hash, expected_source_bindings):
    """Verify a trusted digest plus protocol, complete grid and measured invariants."""
    if canonical_hash(receipt) != expected_receipt_hash:
        raise ValueError("receipt differs from caller's trusted identity")
    plan = validate_plan(receipt["plan"], expected_plan_hash=receipt["plan_sha256"])
    if receipt["sources"] != expected_source_bindings:
        raise ValueError("source bindings differ from caller's trusted sources")
    if (
        receipt["status"] != "completed"
        or type(receipt["completed_updates"]) is not int
        or receipt["completed_updates"] != 48
    ):
        raise ValueError("comparison is incomplete")
    selected = {path: expected_source_bindings[path] for path in SELECTED}
    if receipt["selected_before"] != selected or receipt["selected_after"] != selected:
        raise ValueError("selected configuration snapshots differ from bound sources")
    for key, value in (
        ("device", "cpu"),
        ("dtype", "float32"),
        ("threads", 1),
        ("interop_threads", 1),
        ("deterministic_algorithms", True),
    ):
        observed = receipt["environment"].get(key)
        if type(observed) is not type(value) or observed != value:
            raise ValueError(f"environment {key} violates the frozen CPU contract")
    expected = {
        (s, seed, f) for s in plan["scales"] for seed in plan["seeds"] for f in plan["families"]
    }
    actual = {(row["scale"], row["seed"], row["family"]) for row in receipt["rows"]}
    if len(receipt["rows"]) != len(expected) or actual != expected:
        raise ValueError("incomplete or duplicated comparison grid")
    expected_configs = {
        (scale, family): importlib.import_module(module).default_config(scale)
        for scale in plan["scales"]
        for family, module in FAMILIES.items()
    }
    for row in receipt["rows"]:
        if row["plan_sha256"] != PLAN_SHA256 or row["source_sha256"] != canonical_hash(
            receipt["sources"]
        ):
            raise ValueError("row protocol/source identity differs")
        if row["environment_sha256"] != canonical_hash(receipt["environment"]):
            raise ValueError("row environment differs")
        if row["dataset_sha256"] != canonical_hash(
            receipt["datasets"][str(row["scale"])]["manifest"]
        ):
            raise ValueError("row dataset differs")
        heldout = [
            record["sample_id"]
            for record in receipt["datasets"][str(row["scale"])]["manifest"]["records"]
            if record["split"] == "test"
        ]
        if row["heldout_ids"] != heldout or len(heldout) != 2:
            raise ValueError("held-out identities differ from the dataset")
        for key, value in (
            ("training", plan["training"]),
            ("evaluation", plan["evaluation"]),
            ("timing", plan["timing"]),
        ):
            if row[f"{key}_contract_sha256"] != canonical_hash(value):
                raise ValueError(f"row {key} budget/contract differs")
        if row["config_sha256"] != canonical_hash(row["config"]):
            raise ValueError("model configuration identity differs")
        expected_config = (
            {
                "architecture": "bilinear_half_pixel_edge_clamp",
                "scale": row["scale"],
                "parameter_count": 0,
            }
            if row["family"] == "bilinear"
            else expected_configs[(row["scale"], row["family"])]
        )
        if row["config_sha256"] != canonical_hash(expected_config):
            raise ValueError("model configuration differs from the scale/family strict builder")
        if row["final_state_sha256"] != canonical_hash(row["final_state"]):
            raise ValueError("final state identity differs")
        if row["family"] != "bilinear" and row["parameters"] != row["config"]["parameter_count"]:
            raise ValueError("parameter accounting differs")
        expected_steps = 0 if row["family"] == "bilinear" else 2
        if type(row["completed_updates"]) is not int or type(row["parameters"]) is not int:
            raise ValueError("work and parameter counters must be integers")
        if len(row["losses"]) != expected_steps or any(
            type(value) not in (int, float) or not math.isfinite(value) or value < 0
            for value in row["losses"]
        ):
            raise ValueError("loss history differs from optimizer accounting")
        if row["family"] == "bilinear":
            if row["parameters"] != 0 or row["final_state"] or row["state_file"] is not None:
                raise ValueError("bilinear control must be parameter-free")
        elif row["initial_state_sha256"] == row["final_state_sha256"]:
            raise ValueError("neural optimizer did not change the initial state")
        compare_rows(row, row)
        training_seconds = row["training_seconds"]
        if (
            type(training_seconds) not in (int, float)
            or not math.isfinite(training_seconds)
            or training_seconds < 0
        ):
            raise ValueError("training duration must be finite and nonnegative")
        samples = row["latency"]["samples_seconds"]
        if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in samples):
            raise ValueError("invalid timing samples")
        if row["latency"]["median_seconds"] != statistics.median(samples) or row["latency"][
            "p95_seconds"
        ] != max(samples):
            raise ValueError("timing summary does not match raw samples")
        quality = row["quality"]
        if len(quality["per_image"]) != len(heldout):
            raise ValueError("incomplete held-out metric grid")
        sse = sum(q["metrics"]["psnr"]["squared_error_sum"] for q in quality["per_image"])
        count = sum(q["metrics"]["psnr"]["element_count"] for q in quality["per_image"])
        if count <= 0 or quality["pooled_mse"] != sse / count:
            raise ValueError("pooled quality does not match per-image evidence")
        psnr = -10 * math.log10(sse / count) if sse else "infinity"
        if quality["pooled_psnr_db"] != psnr or quality["mean_ssim"] != statistics.mean(
            q["metrics"]["ssim"]["value"] for q in quality["per_image"]
        ):
            raise ValueError("quality summary differs from raw measurements")
    return True


def verify_artifacts(directory, *, expected_receipt_hash, expected_source_bindings):
    """Recheck retained bytes and metric arithmetic, without training or pickle.

    Trusted receipt/source identities are caller inputs, never derived from
    untrusted artifact metadata. This verifies a caller-owned result directory;
    all referenced files must be bounded regular files beneath it, not symlinks.
    """
    import numpy as np
    from repixel.data.manifests import content_digest, validate_manifest
    from repixel.evaluation.spatial_metrics import SDR_CONTRACT, evaluate_spatial

    root = Path(directory).resolve(strict=True)

    def bounded_file(relative):
        relative = Path(relative)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("artifact path escapes the result directory")
        path = root / relative
        if any(part.is_symlink() for part in [path, *path.parents] if part != root.parent):
            raise ValueError("artifact symlinks are not accepted")
        resolved = path.resolve(strict=True)
        if (
            not resolved.is_relative_to(root)
            or not resolved.is_file()
            or resolved.stat().st_size > 8 * 1024 * 1024
        ):
            raise ValueError("artifact is not a bounded local file")
        return resolved

    receipt = json.loads(bounded_file("result.json").read_text())
    validate_receipt(
        receipt,
        expected_receipt_hash=expected_receipt_hash,
        expected_source_bindings=expected_source_bindings,
    )
    checked_inputs, checked_outputs, checked_states = 0, 0, 0
    targets = {}
    for scale, dataset in receipt["datasets"].items():
        if dataset["directory"] != f"data-{scale}":
            raise ValueError("unexpected dataset directory")
        manifest = dataset["manifest"]
        validate_manifest(manifest)
        disk = json.loads(bounded_file(f"data-{scale}/manifest.json").read_text())
        if disk != manifest:
            raise ValueError("stored dataset manifest differs")
        for record in manifest["records"]:
            for key in ("lr", "hr"):
                descriptor = record[key]
                path = bounded_file(f"data-{scale}/" + descriptor["path"])
                raw = path.read_bytes()
                if (
                    content_digest(raw, dtype=descriptor["dtype"], shape=tuple(descriptor["shape"]))
                    != descriptor["sha256"]
                ):
                    raise ValueError("actual dataset content differs, even if geometry matches")
                array = np.frombuffer(raw, dtype=descriptor["dtype"]).reshape(descriptor["shape"])
                if key == "hr" and record["split"] == "test":
                    targets[(int(scale), record["sample_id"])] = array
                checked_inputs += 1
    for row in receipt["rows"]:
        prefix = f"s{row['scale']}-seed{row['seed']}-{row['family']}"
        if row["family"] != "bilinear":
            if row["state_file"] != prefix + "/model_state.npz":
                raise ValueError("unexpected model state path")
            state_path = bounded_file(row["state_file"])
            with zipfile.ZipFile(state_path) as archive:
                items = archive.infolist()
                if (
                    len(items) > 200
                    or sum(item.file_size for item in items) > 8 * 1024 * 1024
                    or any(item.compress_type != zipfile.ZIP_STORED for item in items)
                ):
                    raise ValueError("saved state archive exceeds the uncompressed array contract")
            with np.load(state_path, allow_pickle=False) as archive:
                if set(archive.files) != set(row["final_state"]):
                    raise ValueError("saved state tensor set differs")
                for name in archive.files:
                    if _array_identity(archive[name]) != row["final_state"][name]:
                        raise ValueError("saved state tensor differs")
            checked_states += 1
        if len(row["predictions"]) != len(row["heldout_ids"]):
            raise ValueError("prediction grid is incomplete")
        for index, sample_id in enumerate(row["heldout_ids"]):
            descriptor = row["predictions"][index]
            if (
                descriptor["sample_id"] != sample_id
                or descriptor["path"] != prefix + f"/{sample_id}.f32"
            ):
                raise ValueError("prediction identity/path differs")
            prediction = np.fromfile(
                bounded_file(descriptor["path"]), dtype=descriptor["dtype"]
            ).reshape(descriptor["shape"])
            identity = {key: descriptor[key] for key in ("dtype", "shape", "sha256")}
            if _array_identity(prediction) != identity:
                raise ValueError("prediction bytes differ")
            quality = evaluate_spatial(
                targets[(row["scale"], sample_id)],
                prediction,
                reference_contract=SDR_CONTRACT,
                prediction_contract=SDR_CONTRACT,
                crop_border=0,
            )
            if quality != row["quality"]["per_image"][index]:
                raise ValueError("recomputed output metrics differ")
            checked_outputs += 1
    return {
        "verified_inputs": checked_inputs,
        "verified_outputs": checked_outputs,
        "verified_model_states": checked_states,
        "optimizer_updates_performed": 0,
    }


def promotion_decision(receipt, *, expected_receipt_hash, expected_source_bindings):
    """Return a read-only disposition. This diagnostic protocol cannot promote."""
    validate_receipt(
        receipt,
        expected_receipt_hash=expected_receipt_hash,
        expected_source_bindings=expected_source_bindings,
    )
    return {
        "status": "blocked",
        "activated": False,
        "evidence_sha256": expected_receipt_hash,
        "preserved_selected_configs": deepcopy(receipt["selected_after"]),
        "reasons": [
            "Frozen protocol measures original-fixture plumbing only, not representative quality.",
            "Two seeds and two held-out images per scale do not establish statistical superiority.",
            "Five forward timings exclude deployment costs and do not prove real-time performance.",
            "A separately preregistered representative study and independent review are required.",
        ],
    }


def _worker(request_path):
    request = json.loads(request_path.read_text())
    plan = validate_plan(request["plan"], expected_plan_hash=request["plan_sha256"])
    limit = plan["limits"]
    resource.setrlimit(resource.RLIMIT_CPU, (limit["max_cpu_seconds"],) * 2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (limit["max_single_file_bytes"],) * 2)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    directory = request_path.parent
    progress = {
        "completed_updates": 0,
        "attempted_updates": 0,
        "completed_trials": 0,
        "phase": "initializing",
        "accounting_complete": True,
    }
    _write(directory / "progress.json", progress)
    rows = []
    try:
        import numpy as np
        import torch
        from repixel.evaluation.spatial_metrics import SDR_CONTRACT, evaluate_spatial
        from repixel.models.spatial.upsampling import bilinear_baseline

        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        torch.use_deterministic_algorithms(True)
        if source_bindings() != request["sources"]:
            raise ValueError("runtime sources changed after preregistration")
        spatial = _spatial()
        environment = {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "torch": torch.__version__,
            "platform": platform.platform(),
            "cpu": spatial.observed_cpu_identity(),
            "device": "cpu",
            "dtype": "float32",
            "threads": torch.get_num_threads(),
            "interop_threads": torch.get_num_interop_threads(),
            "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
        }
        modules = {family: importlib.import_module(name) for family, name in FAMILIES.items()}
        configs = {
            str(s): {f: module.default_config(s) for f, module in modules.items()}
            for s in plan["scales"]
        }
        datasets, loaded = {}, {}
        for scale in plan["scales"]:
            fixture_dir = directory / f"data-{scale}"
            manifest = spatial.make_fixture(
                fixture_dir, scale=scale, protocol=spatial.default_protocol()
            )
            datasets[str(scale)] = {"directory": fixture_dir.name, "manifest": manifest}
            loaded[scale] = []
            for record in manifest["records"]:
                arrays = {
                    key: np.fromfile(fixture_dir / record[key]["path"], dtype="<f4").reshape(
                        record[key]["shape"]
                    )
                    for key in ("lr", "hr")
                }
                loaded[scale].append(
                    (record, torch.from_numpy(arrays["lr"]).unsqueeze(0), arrays["hr"])
                )
        _write(
            directory / "preregistered_inputs.json",
            {"configs": configs, "datasets": datasets, "environment": environment},
        )
        for scale in plan["scales"]:
            train = [item for item in loaded[scale] if item[0]["split"] == "train"]
            test = [item for item in loaded[scale] if item[0]["split"] == "test"]
            if len(train) != 2 or len(test) != 2:
                raise ValueError("unexpected frozen fixture split")
            for seed in plan["seeds"]:
                for family in plan["families"]:
                    torch.manual_seed(seed)
                    row_dir = directory / f"s{scale}-seed{seed}-{family}"
                    row_dir.mkdir()
                    model = (
                        None
                        if family == "bilinear"
                        else modules[family].build_model(configs[str(scale)][family])
                    )
                    config = (
                        {
                            "architecture": "bilinear_half_pixel_edge_clamp",
                            "scale": scale,
                            "parameter_count": 0,
                        }
                        if model is None
                        else model.to_config()
                    )
                    parameters = 0 if model is None else sum(p.numel() for p in model.parameters())
                    if (
                        parameters != config["parameter_count"]
                        or parameters > limit["max_parameters_per_model"]
                    ):
                        raise ValueError("model parameter contract/cap violated")
                    if model is not None and (
                        config != configs[str(scale)][family]
                        or any(
                            p.dtype != torch.float32 or p.device.type != "cpu"
                            for p in model.parameters()
                        )
                    ):
                        raise ValueError("model configuration, device or dtype differs")
                    forward = (lambda x: bilinear_baseline(x, scale)) if model is None else model
                    initial_state = {} if model is None else _state_identity(model)
                    losses, completed = [], 0
                    training_started = time.perf_counter()
                    if model is not None:
                        model.train()
                        optimizer = torch.optim.SGD(model.parameters(), lr=0.001, momentum=0.0)
                        for _, lr, hr in train:
                            progress.update(
                                phase="optimizer_step",
                                attempted_updates=progress["attempted_updates"] + 1,
                                accounting_complete=False,
                            )
                            _write(directory / "progress.json", progress)
                            optimizer.zero_grad(set_to_none=True)
                            loss = torch.mean(
                                (forward(lr) - torch.from_numpy(hr).unsqueeze(0)) ** 2
                            )
                            if not bool(torch.isfinite(loss)):
                                raise ArithmeticError("nonfinite loss")
                            loss.backward()
                            if any(
                                p.grad is not None and not bool(torch.isfinite(p.grad).all())
                                for p in model.parameters()
                            ):
                                raise ArithmeticError("nonfinite gradient")
                            optimizer.step()
                            completed += 1
                            progress.update(
                                completed_updates=progress["completed_updates"] + 1,
                                accounting_complete=True,
                            )
                            losses.append(float(loss.detach()))
                            _write(directory / "progress.json", progress)
                        model.eval()
                    training_seconds = time.perf_counter() - training_started
                    final_state = {} if model is None else _state_identity(model)
                    if model is not None:
                        if initial_state == final_state:
                            raise ArithmeticError("optimizer did not change any model state")
                        np.savez(
                            row_dir / "model_state.npz",
                            **{k: v.detach().numpy() for k, v in model.state_dict().items()},
                        )
                    quality, outputs = [], []
                    progress["phase"] = "evaluation"
                    _write(directory / "progress.json", progress)
                    with torch.inference_mode():
                        for record, lr, hr in test:
                            output = forward(lr).numpy()[0]
                            measurement = evaluate_spatial(
                                hr,
                                output,
                                reference_contract=SDR_CONTRACT,
                                prediction_contract=SDR_CONTRACT,
                                crop_border=0,
                            )
                            quality.append(measurement)
                            path = row_dir / f"{record['sample_id']}.f32"
                            output.tofile(path)
                            outputs.append(
                                {
                                    "sample_id": record["sample_id"],
                                    "path": str(path.relative_to(directory)),
                                    **_array_identity(output),
                                }
                            )
                        forward(test[0][1])
                        samples = []
                        for _ in range(5):
                            started = time.perf_counter_ns()
                            forward(test[0][1])
                            samples.append((time.perf_counter_ns() - started) / 1e9)
                    sse = sum(q["metrics"]["psnr"]["squared_error_sum"] for q in quality)
                    count = sum(q["metrics"]["psnr"]["element_count"] for q in quality)
                    mse = sse / count
                    row = {
                        "status": "completed",
                        "family": family,
                        "scale": scale,
                        "seed": seed,
                        "plan_sha256": request["plan_sha256"],
                        "source_sha256": canonical_hash(request["sources"]),
                        "dataset_sha256": canonical_hash(datasets[str(scale)]["manifest"]),
                        "environment_sha256": canonical_hash(environment),
                        "training_contract_sha256": canonical_hash(plan["training"]),
                        "evaluation_contract_sha256": canonical_hash(plan["evaluation"]),
                        "timing_contract_sha256": canonical_hash(plan["timing"]),
                        "heldout_ids": [item[0]["sample_id"] for item in test],
                        "config": config,
                        "config_sha256": canonical_hash(config),
                        "parameters": parameters,
                        "completed_updates": completed,
                        "losses": losses,
                        "training_seconds": training_seconds,
                        "initial_state_sha256": canonical_hash(initial_state),
                        "final_state": final_state,
                        "final_state_sha256": canonical_hash(final_state),
                        "state_file": None
                        if model is None
                        else str((row_dir / "model_state.npz").relative_to(directory)),
                        "predictions": outputs,
                        "quality": {
                            "per_image": quality,
                            "pooled_mse": mse,
                            "pooled_psnr_db": -10 * math.log10(mse) if mse else "infinity",
                            "mean_ssim": statistics.mean(
                                q["metrics"]["ssim"]["value"] for q in quality
                            ),
                        },
                        "latency": {
                            "samples_seconds": samples,
                            "median_seconds": statistics.median(samples),
                            "p95_seconds": max(samples),
                        },
                    }
                    rows.append(row)
                    _write(row_dir / "receipt.json", row)
                    progress.update(completed_trials=len(rows), phase="trial_completed")
                    _write(directory / "progress.json", progress)
        selected_after = {p: _file_hash(ROOT / p) for p in SELECTED}
        result = {
            "status": "completed",
            "plan": plan,
            "plan_sha256": request["plan_sha256"],
            "sources": request["sources"],
            "environment": environment,
            "datasets": datasets,
            "rows": rows,
            "completed_updates": progress["completed_updates"],
            "selected_before": request["selected_before"],
            "selected_after": selected_after,
            "measurement_scope": "single_process_CPU_forward_diagnostic_not_quality_promotion",
            "unknown_measurements": {
                "peak_rss_bytes": None,
                "gpu_latency": None,
                "representative_quality": None,
                "confidence_intervals": None,
            },
        }
        validate_receipt(
            result,
            expected_receipt_hash=canonical_hash(result),
            expected_source_bindings=request["sources"],
        )
        if source_bindings() != request["sources"]:
            raise ValueError("source changed during experiment")
        _write(directory / "result.json", result)
        progress.update(phase="completed", accounting_complete=True)
        _write(directory / "progress.json", progress)
        return 0
    except Exception as error:
        _write(
            directory / "failure.json",
            {"type": type(error).__name__, "message": str(error)[:2000], "progress": progress},
        )
        return 1


def run_comparison(output_directory, *, plan=None, expected_plan_hash=PLAN_SHA256, wall_seconds=60):
    """Run once in a new directory. Shorter caller deadlines only restrict work."""
    plan = validate_plan(
        default_plan() if plan is None else plan, expected_plan_hash=expected_plan_hash
    )
    if (
        type(wall_seconds) not in (int, float)
        or not math.isfinite(wall_seconds)
        or not 0 < wall_seconds <= 60
    ):
        raise ValueError("wall_seconds must be finite in (0, 60]")
    directory = Path(output_directory).absolute()
    directory.mkdir(parents=False, exist_ok=False)
    request = {
        "plan": plan,
        "plan_sha256": PLAN_SHA256,
        "sources": source_bindings(),
        "selected_before": {p: _file_hash(ROOT / p) for p in SELECTED},
        "created_at": datetime.now(timezone.utc).isoformat(),
        "checkout_ancestry": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "supervisor_wall_seconds": wall_seconds,
    }
    request_path = directory / "request.json"
    _write(request_path, request)
    environment = {
        **os.environ,
        "PYTHONPATH": str(ROOT / "src"),
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "CUDA_VISIBLE_DEVICES": "",
        "PYTHONHASHSEED": "0",
    }
    started = time.monotonic()
    status, returncode, process = "failed", None, None
    try:
        with (directory / "worker.log").open("wb") as log:
            process = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "--worker", str(request_path)],
                cwd=ROOT,
                env=environment,
                stdout=log,
                stderr=log,
                start_new_session=True,
            )
            try:
                returncode = process.wait(
                    timeout=max(0.000001, wall_seconds - (time.monotonic() - started))
                )
                status = "completed" if returncode == 0 else "failed"
            except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
                status = (
                    "timed_out" if isinstance(error, subprocess.TimeoutExpired) else "interrupted"
                )
                os.killpg(process.pid, signal.SIGKILL)
                returncode = process.wait()
    finally:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
    progress_path = directory / "progress.json"
    progress = json.loads(progress_path.read_text()) if progress_path.exists() else None
    summary = {
        "status": status,
        "returncode": returncode,
        "elapsed_wall_seconds": time.monotonic() - started,
        "progress": progress,
        "request_sha256": canonical_hash(request),
        "completed_updates_lower_bound": 0 if progress is None else progress["completed_updates"],
        "accounting_complete": status == "completed",
        "reserved_update_budget_retained": 48 if status != "completed" else 0,
        "physical_gpu_used": False,
    }
    if status == "completed":
        result = json.loads((directory / "result.json").read_text())
        digest = canonical_hash(result)
        validate_receipt(
            result, expected_receipt_hash=digest, expected_source_bindings=request["sources"]
        )
        summary["result_sha256"] = digest
        summary["promotion"] = promotion_decision(
            result, expected_receipt_hash=digest, expected_source_bindings=request["sources"]
        )
    _write(directory / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--plan", action="store_true", help="print preregistration without numerical imports"
    )
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return _worker(args.worker)
    if args.plan:
        print(json.dumps({"plan": default_plan(), "sha256": PLAN_SHA256}, indent=2))
        return 0
    if args.output is None:
        parser.error("--output or --plan is required")
    summary = run_comparison(args.output)
    print(json.dumps(summary, indent=2))
    return 0 if summary["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
