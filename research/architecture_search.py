#!/usr/bin/env python3
"""Bounded, CPU-only architecture experiments; proposals never activate a model.

The parent uses only the standard library. Each trial gets a fresh process,
Linux CPU/file limits and an external monotonic wall deadline. Failed trials
retain completed-work lower bounds and their full reservation: killing a process
between an optimizer update and its progress receipt cannot release that budget.
CPU reservations include a one-second kernel enforcement quantum. This is not a
process-memory quota or a campaign-wide accounting service.

Public API: canonical_hash, load_candidates, validate_search_spec, run_search,
and gate_promotion. Config identities include every field, not just architecture.
The default original-fixture protocol is plumbing evidence, never S1/A1/O1 or
representative visual quality. Outputs are immutable new directories containing
the preregistration, trial receipts and the final report; selected configs are
only read. No external assets, weights, GPU, network or policy writes are used.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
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

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {
    "residual_dense": "repixel.models.experimental.residual_dense",
    "attention": "repixel.models.experimental.attention",
    "window_transformer": "repixel.models.experimental.window_transformer",
    "multiscale": "repixel.models.experimental.multiscale",
}
INPUT_CAPS = {"batch": 4, "side": 64, "lr_pixels": 4096, "hr_pixels": 65536}
MAX_PARAMETERS = 24000
GENERATOR = "repixel-original-search-fixtures-v1"
METRICS = "PSNR-PooledRGB-LinearSDR-v1+SSIM-Gaussian11-LinearSDR-RGB-v1"


def canonical_hash(value):
    """Full, finite canonical JSON identity, compatible with accepted run configs."""
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def _copy(value):
    return json.loads(json.dumps(value, allow_nan=False))


def _write(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
    temp.replace(path)


def _integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return value


def _number(value, name, low, high):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be finite in [{low}, {high}]")
    return value


def _keys(value, expected, name):
    if type(value) is not dict or set(value) != set(expected.split()):
        raise ValueError(f"{name} must have exactly: {expected}")


def load_candidates(path_by_family):
    """Normalize the four accepted experiment containers without importing Torch.

    Builders still validate each complete config inside its bounded trial. This
    loader deliberately handles list and scale-keyed containers individually.
    """
    candidates = []
    for family, path in path_by_family.items():
        if family not in FAMILIES:
            raise ValueError(f"unsupported model family: {family}")
        document = json.loads(Path(path).read_text())
        if family in ("residual_dense", "multiscale"):
            configs = document["candidates"]
        elif family == "attention":
            configs = document["models"]
        else:
            configs = list(document["models"].values())
        if type(configs) is not list or any(type(config) is not dict for config in configs):
            raise ValueError("invalid experiment container")
        candidates.extend(
            {"family": family, "config": config, "config_sha256": canonical_hash(config)}
            for config in configs
        )
    return candidates


def validate_search_spec(spec):
    """Reject oversize plans before process creation; return a detached JSON copy."""
    _keys(spec, "schema_version purpose candidates protocol limits", "search")
    if type(spec["schema_version"]) is not int or spec["schema_version"] != 1:
        raise ValueError("schema_version must be 1")
    if spec["purpose"] != "cpu_plumbing_only":
        raise ValueError("this runner only executes the original-fixture plumbing protocol")
    p, limits = spec["protocol"], spec["limits"]
    _keys(
        p,
        "fixture_generator train_ids heldout_ids scale batch lr_height lr_width seeds "
        "repetitions updates optimizer latency_warmups latency_samples metric_contract",
        "protocol",
    )
    _keys(
        limits,
        "max_candidates max_trials max_total_updates max_total_cpu_seconds "
        "max_total_wall_seconds trial_wall_seconds trial_cpu_seconds max_parameters",
        "limits",
    )
    for key, lo, hi in (
        ("max_candidates", 1, 18),
        ("max_trials", 1, 32),
        ("max_total_updates", 1, 1024),
        ("max_total_cpu_seconds", 1, 600),
        ("trial_cpu_seconds", 1, 60),
        ("max_parameters", 1, MAX_PARAMETERS),
    ):
        _integer(limits[key], key, lo, hi)
    for key, hi in (("max_total_wall_seconds", 180), ("trial_wall_seconds", 60)):
        _number(limits[key], key, 0.01, hi)
    if limits["trial_wall_seconds"] > limits["max_total_wall_seconds"]:
        raise ValueError("trial deadline exceeds total deadline")
    if p["fixture_generator"] != GENERATOR or p["metric_contract"] != METRICS:
        raise ValueError("unsupported fixture or metric contract")
    _integer(p["scale"], "scale", 2, 4)
    if p["scale"] not in (2, 4):
        raise ValueError("scale must be native 2 or 4")
    for key, lo, hi in (
        ("batch", 1, 4),
        ("lr_height", 1, 64),
        ("lr_width", 1, 64),
        ("repetitions", 1, 3),
        ("updates", 1, 32),
        ("latency_warmups", 1, 5),
        ("latency_samples", 3, 20),
    ):
        _integer(p[key], key, lo, hi)
    pixels = p["batch"] * p["lr_height"] * p["lr_width"]
    if pixels > INPUT_CAPS["lr_pixels"] or pixels * p["scale"] ** 2 > INPUT_CAPS["hr_pixels"]:
        raise ValueError("shared input/output pixel budget exceeded")
    if min(p["lr_height"], p["lr_width"]) * p["scale"] < 11:
        raise ValueError("held-out images must admit the accepted 11x11 SSIM window")
    for key in ("train_ids", "heldout_ids", "seeds"):
        values = p[key]
        if type(values) is not list or not 1 <= len(values) <= 4:
            raise ValueError(f"{key} requires one to four declared identities")
        for value in values:
            _integer(value, key, 0, 2**31 - 1)
        if len(set(values)) != len(values):
            raise ValueError(f"duplicate {key}")
    if set(p["train_ids"]) & set(p["heldout_ids"]):
        raise ValueError("train and held-out source identities overlap")
    _keys(p["optimizer"], "name learning_rate", "optimizer")
    if p["optimizer"]["name"] != "SGD":
        raise ValueError("only explicit zero-momentum SGD/MSE is supported")
    _number(p["optimizer"]["learning_rate"], "learning_rate", 1e-8, 0.01)
    candidates = spec["candidates"]
    if type(candidates) is not list or not 1 <= len(candidates) <= limits["max_candidates"]:
        raise ValueError("hard candidate limit exceeded or no candidates")
    identities = set()
    for candidate in candidates:
        _keys(candidate, "family config config_sha256", "candidate")
        if candidate["family"] not in FAMILIES or type(candidate["config"]) is not dict:
            raise ValueError("unsupported candidate family/config")
        config = candidate["config"]
        if type(config.get("scale")) is not int or config["scale"] != p["scale"]:
            raise ValueError("candidate scale differs from declared protocol")
        _integer(config.get("parameter_count"), "parameters", 1, limits["max_parameters"])
        digest = canonical_hash(config)
        if digest != candidate["config_sha256"] or digest in identities:
            raise ValueError("mismatched or duplicate complete configuration identity")
        identities.add(digest)
    trials = len(candidates) * len(p["seeds"]) * p["repetitions"]
    if trials > limits["max_trials"]:
        raise ValueError("hard trial-count limit exceeded")
    return _copy(spec)


def _bindings():
    paths = [
        "research/architecture_search.py",
        "src/repixel/models/spatial/upsampling.py",
        "src/repixel/evaluation/spatial_metrics.py",
        *(f"src/repixel/models/experimental/{name}.py" for name in FAMILIES),
    ]
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in paths}


def _selected_configs():
    return {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in (
            "configs/models/spatial_cnn.json",
            "configs/models/spatial_residual.json",
            "configs/training/spatial.json",
        )
    }


def _array_hash(array):
    h = hashlib.sha256()
    h.update(
        json.dumps(
            {"dtype": str(array.dtype), "shape": list(array.shape)},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        + b"\n"
    )
    h.update(array.tobytes(order="C"))
    return h.hexdigest()


def _fixtures(protocol):
    """Original integer-pattern HR; FP64 box accumulation, then one FP32 narrowing."""
    import numpy as np

    p = protocol
    n, h, w, scale = p["batch"], p["lr_height"], p["lr_width"], p["scale"]
    y, x = np.indices((h * scale, w * scale), dtype=np.int64)
    result, manifest = {}, []
    for split in ("train", "heldout"):
        result[split] = []
        for source_id in p[f"{split}_ids"]:
            frames = []
            for sample in range(n):
                channels = [
                    (
                        (
                            x * (c + 2)
                            + y * (c + 3)
                            + (x // (c + 2)) * (source_id % 17 + 1)
                            + (y // 3) * (source_id % 13 + 1)
                            + source_id * (c + 1)
                            + sample * 19
                        )
                        % 257
                    ).astype(np.float64)
                    / 257.0
                    for c in range(3)
                ]
                frames.append(np.stack(channels).astype("<f4"))
            hr = np.stack(frames)
            lr = (
                hr.astype(np.float64)
                .reshape(n, 3, h, scale, w, scale)
                .mean(axis=(3, 5), dtype=np.float64)
                .astype("<f4")
            )
            result[split].append((lr, hr))
            manifest.append(
                {
                    "split": split,
                    "source_id": source_id,
                    "hr_sha256": _array_hash(hr),
                    "lr_sha256": _array_hash(lr),
                }
            )
    if len({entry["hr_sha256"] for entry in manifest}) != len(manifest):
        raise ValueError("generated train/held-out contents collide")
    return result, manifest


def _environment(torch, np):
    cpu = "unknown"
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            cpu = line.split(":", 1)[1].strip()
            break
    return {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "platform": platform.platform(),
        "cpu_model": cpu,
        "device": "cpu",
        "dtype": "float32",
        "threads": torch.get_num_threads(),
        "interop_threads": torch.get_num_interop_threads(),
        "pythonhashseed": "0",
        "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
    }


def _worker(request_path):
    request = json.loads(request_path.read_text())
    spec = validate_search_spec(request["spec"])
    p, limits = spec["protocol"], spec["limits"]
    # Apply before importing numerical/native modules. Hard wall termination is
    # enforced by the independent parent even if native code never returns.
    resource.setrlimit(resource.RLIMIT_CPU, (limits["trial_cpu_seconds"],) * 2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (4 * 1024 * 1024,) * 2)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    progress_path, result_path = (
        request_path.parent / "progress.json",
        request_path.parent / "result.json",
    )
    progress = {
        "completed_updates": 0,
        "attempted_updates": 0,
        "forward_calls": 0,
        "phase": "initializing",
        "accounting_complete": True,
    }
    _write(progress_path, progress)
    try:
        import numpy as np
        import torch
        from repixel.evaluation.spatial_metrics import SDR_CONTRACT, evaluate_spatial

        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        torch.use_deterministic_algorithms(True)
        torch.manual_seed(request["seed"])
        if _bindings() != request["source_bindings"]:
            raise ValueError("runtime source changed after preregistration")
        candidate = spec["candidates"][request["candidate_index"]]
        model = importlib.import_module(FAMILIES[candidate["family"]]).build_model(
            candidate["config"]
        )
        actual_parameters = sum(parameter.numel() for parameter in model.parameters())
        if actual_parameters != candidate["config"]["parameter_count"]:
            raise ValueError("actual parameter count differs from config")
        if actual_parameters > limits["max_parameters"] or model.to_config() != candidate["config"]:
            raise ValueError("actual model violates the complete config/parameter cap")
        if any(
            param.device.type != "cpu" or param.dtype != torch.float32
            for param in model.parameters()
        ):
            raise ValueError("candidate must allocate CPU FP32 parameters")
        fixtures, manifest = _fixtures(p)
        optimizer = torch.optim.SGD(
            model.parameters(), lr=p["optimizer"]["learning_rate"], momentum=0
        )
        model.train()
        losses = []
        for step in range(p["updates"]):
            progress.update(phase="training", attempted_updates=step + 1, accounting_complete=False)
            _write(progress_path, progress)
            lr, hr = fixtures["train"][step % len(fixtures["train"])]
            optimizer.zero_grad(set_to_none=True)
            prediction = model(torch.from_numpy(lr))
            progress["forward_calls"] += 1
            loss = torch.mean((prediction - torch.from_numpy(hr)) ** 2)
            if not bool(torch.isfinite(loss)):
                raise ArithmeticError("nonfinite training loss")
            loss.backward()
            if any(
                param.grad is not None and not bool(torch.isfinite(param.grad).all())
                for param in model.parameters()
            ):
                raise ArithmeticError("nonfinite gradient")
            optimizer.step()
            progress.update(completed_updates=step + 1, accounting_complete=True)
            losses.append(float(loss.detach()))
            _write(progress_path, progress)
        model.eval()
        quality, predictions = [], []
        with torch.inference_mode():
            progress.update(phase="evaluation")
            _write(progress_path, progress)
            for fixture_index, (lr, hr) in enumerate(fixtures["heldout"]):
                prediction = model(torch.from_numpy(lr)).numpy()
                progress["forward_calls"] += 1
                predictions.append(_array_hash(prediction))
                for batch_index in range(p["batch"]):
                    record = evaluate_spatial(
                        hr[batch_index],
                        prediction[batch_index],
                        reference_contract=SDR_CONTRACT,
                        prediction_contract=SDR_CONTRACT,
                        crop_border=0,
                    )
                    quality.append(
                        {
                            "source_id": p["heldout_ids"][fixture_index],
                            "batch_index": batch_index,
                            "record": record,
                        }
                    )
                _write(progress_path, progress)
            timing_input = torch.from_numpy(fixtures["heldout"][0][0])
            progress.update(phase="latency")
            _write(progress_path, progress)
            for _ in range(p["latency_warmups"]):
                model(timing_input)
                progress["forward_calls"] += 1
            samples = []
            for _ in range(p["latency_samples"]):
                start = time.perf_counter_ns()
                model(timing_input)
                samples.append((time.perf_counter_ns() - start) / 1e9)
                progress["forward_calls"] += 1
        state_digest = hashlib.sha256()
        for name, tensor in sorted(model.state_dict().items()):
            state_digest.update(
                name.encode() + b"\n" + _array_hash(tensor.detach().numpy()).encode()
            )
        error_sum = sum(q["record"]["metrics"]["psnr"]["squared_error_sum"] for q in quality)
        elements = sum(q["record"]["metrics"]["psnr"]["element_count"] for q in quality)
        mse = error_sum / elements
        pooled_psnr = -10 * math.log10(mse) if mse > 0 else "infinity"
        progress.update(phase="completed", accounting_complete=True)
        _write(progress_path, progress)
        result = {
            "status": "completed",
            "progress": progress,
            "actual_parameters": actual_parameters,
            "fixture_manifest": manifest,
            "dataset_sha256": canonical_hash(manifest),
            "environment": _environment(torch, np),
            "state_sha256": state_digest.hexdigest(),
            "prediction_sha256": canonical_hash(predictions),
            "losses": losses,
            "quality": {
                "per_image": quality,
                "pooled_psnr_db": pooled_psnr,
                "pooled_mse": mse,
                "mean_ssim": statistics.mean(
                    q["record"]["metrics"]["ssim"]["value"] for q in quality
                ),
            },
            "latency": {
                "samples_seconds": samples,
                "median_seconds": statistics.median(samples),
                "warmups": p["latency_warmups"],
                "batch": p["batch"],
                "scope": "full_model_forward_including_input_validation",
            },
        }
    except Exception as exc:
        result = {"status": "failed", "error": f"{type(exc).__name__}: {exc}", "progress": progress}
    _write(result_path, result)
    return 0 if result["status"] == "completed" else 1


def _read_receipt(path):
    if not path.exists():
        return {}
    if path.stat().st_size > 4 * 1024 * 1024:
        return {}
    try:
        value = json.loads(path.read_text())
        return value if type(value) is dict else {}
    except (ValueError, OSError):
        return {}


def _supervise(command, trial_dir, wall_seconds):
    """Kill the process group at deadline; wait4 supplies per-child actual CPU usage."""
    env = os.environ.copy()
    env.update(
        CUDA_VISIBLE_DEVICES="",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        NUMEXPR_NUM_THREADS="1",
        PYTHONHASHSEED="0",
        PYTHONPATH=str(ROOT / "src"),
    )
    start = time.monotonic()
    status = None
    with (trial_dir / "stderr.txt").open("wb") as stderr:
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            env=env,
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=stderr,
        )
        try:
            while True:
                pid, code, usage = os.wait4(process.pid, os.WNOHANG)
                if pid:
                    break
                if time.monotonic() - start >= wall_seconds:
                    status = "timeout"
                    os.killpg(process.pid, signal.SIGKILL)
                    _, code, usage = os.wait4(process.pid, 0)
                    break
                time.sleep(min(0.01, max(0.001, wall_seconds / 20)))
        except KeyboardInterrupt:
            os.killpg(process.pid, signal.SIGKILL)
            _, code, usage = os.wait4(process.pid, 0)
            status = "cancelled"
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            _, code, usage = os.wait4(process.pid, 0)
            process.returncode = os.waitstatus_to_exitcode(code)
            raise
        process.returncode = os.waitstatus_to_exitcode(code)
    receipt = _read_receipt(trial_dir / "result.json")
    progress = _read_receipt(trial_dir / "progress.json")
    if status is None:
        if process.returncode == -signal.SIGKILL and not receipt:
            status = "cpu_limit_or_signal"
        elif process.returncode == 0 and receipt.get("status") == "completed":
            status = "completed"
        else:
            status = "failed"
    receipt.update(
        status=status,
        returncode=process.returncode,
        wall_seconds=time.monotonic() - start,
        cpu_seconds=usage.ru_utime + usage.ru_stime,
        peak_rss_bytes=usage.ru_maxrss * 1024,
    )
    receipt["progress"] = progress or {
        "completed_updates": 0,
        "attempted_updates": 0,
        "forward_calls": 0,
        "phase": "no_receipt",
        "accounting_complete": False,
    }
    if status != "completed":
        receipt["progress"]["accounting_complete"] = False
        receipt.setdefault("error", "trial failed or was terminated; reserved work remains charged")
    return receipt


def run_search(spec, work_dir):
    """Run a bounded sequential CPU search in a fresh directory and return its report.

    All limits are local to this invocation; campaign admission is the caller's
    duty. Reservation exhaustion yields explicit unstarted records, never an
    increased budget. Timeout accounting is a completed lower bound plus the
    unchanged reserved upper bound, not an invented exact optimizer count.
    """
    spec = validate_search_spec(spec)
    work_dir = Path(work_dir).resolve()
    work_dir.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    p, limits = spec["protocol"], spec["limits"]
    sources, selected = _bindings(), _selected_configs()
    budget = {
        "reserved_updates": 0,
        "reserved_cpu_seconds": 0,
        "completed_updates_lower_bound": 0,
        "observed_child_cpu_seconds": 0.0,
        "started_trials": 0,
        "completed_trials": 0,
    }
    report = {
        "schema_version": 1,
        "purpose": spec["purpose"],
        "spec": spec,
        "spec_sha256": canonical_hash(spec),
        "protocol_sha256": canonical_hash(p),
        "source_bindings": sources,
        "source_sha256": canonical_hash(sources),
        "selected_configs_before": selected,
        "trials": [],
        "accounting": budget,
        "activation_performed": False,
        "promotion_status": "unpromoted_plumbing_evidence",
    }
    _write(work_dir / "preregistered.json", report)
    _write(work_dir / "report.json", report)
    stopped = False
    for seed in p["seeds"]:
        for repetition in range(p["repetitions"]):
            for index, candidate in enumerate(spec["candidates"]):
                trial = {
                    "family": candidate["family"],
                    "config": candidate["config"],
                    "config_sha256": candidate["config_sha256"],
                    "seed": seed,
                    "repetition": repetition,
                    "purpose": spec["purpose"],
                    "protocol": p,
                    "protocol_sha256": canonical_hash(p),
                    "source_sha256": canonical_hash(sources),
                    "trial_limits": {
                        key: limits[key]
                        for key in ("trial_wall_seconds", "trial_cpu_seconds", "max_parameters")
                    },
                }
                cpu_reservation = limits["trial_cpu_seconds"] + 1
                remaining = limits["max_total_wall_seconds"] - (time.monotonic() - start)
                if (
                    stopped
                    or remaining <= 0
                    or budget["reserved_updates"] + p["updates"] > limits["max_total_updates"]
                    or budget["reserved_cpu_seconds"] + cpu_reservation
                    > limits["max_total_cpu_seconds"]
                ):
                    trial.update(
                        status="not_started_budget",
                        reserved_updates=0,
                        reserved_cpu_seconds=0,
                        progress={
                            "completed_updates": 0,
                            "attempted_updates": 0,
                            "forward_calls": 0,
                            "accounting_complete": True,
                        },
                    )
                else:
                    trial_dir = work_dir / f"trial-{len(report['trials']):03d}"
                    trial_dir.mkdir()
                    request = {
                        "spec": spec,
                        "candidate_index": index,
                        "seed": seed,
                        "source_bindings": sources,
                    }
                    _write(trial_dir / "request.json", request)
                    budget["reserved_updates"] += p["updates"]
                    budget["reserved_cpu_seconds"] += cpu_reservation
                    budget["started_trials"] += 1
                    trial.update(
                        reserved_updates=p["updates"], reserved_cpu_seconds=cpu_reservation
                    )
                    try:
                        trial.update(
                            _supervise(
                                [
                                    sys.executable,
                                    str(Path(__file__).resolve()),
                                    "--worker",
                                    str(trial_dir / "request.json"),
                                ],
                                trial_dir,
                                min(
                                    limits["trial_wall_seconds"],
                                    max(
                                        0.001,
                                        limits["max_total_wall_seconds"]
                                        - (time.monotonic() - start),
                                    ),
                                ),
                            )
                        )
                        stopped = trial["status"] == "cancelled"
                    except KeyboardInterrupt:
                        stopped = True
                        trial.update(
                            status="cancelled", progress=_read_receipt(trial_dir / "progress.json")
                        )
                        trial["progress"]["accounting_complete"] = False
                    except OSError as exc:
                        trial.update(status="failed", error=f"supervisor: {exc}", progress={})
                    budget["completed_updates_lower_bound"] += trial["progress"].get(
                        "completed_updates", 0
                    )
                    budget["observed_child_cpu_seconds"] += trial.get("cpu_seconds", 0.0)
                    budget["completed_trials"] += trial["status"] == "completed"
                report["trials"].append(trial)
                _write(work_dir / "report.json", report)
    report.update(wall_seconds=time.monotonic() - start, selected_configs_after=_selected_configs())
    report["selected_configs_unchanged"] = report["selected_configs_after"] == selected
    report["source_unchanged"] = _bindings() == sources
    report["status"] = (
        "completed" if all(t["status"] == "completed" for t in report["trials"]) else "partial"
    )
    _write(work_dir / "report.json", report)
    return report


def _verify_measurements(trial, protocol):
    """Reconcile summaries with accepted raw metric records, not a passed flag."""
    quality = trial["quality"]
    rows = quality["per_image"]
    expected = {
        (source, index) for source in protocol["heldout_ids"] for index in range(protocol["batch"])
    }
    if (
        len(rows) != len(expected)
        or {(row["source_id"], row["batch_index"]) for row in rows} != expected
    ):
        raise ValueError("missing, duplicated or mismatched raw quality measurements")
    errors, elements, similarities = [], [], []
    for row in rows:
        record = row["record"]
        expected_contract = {
            "protocol_id": "ReplicateResidual-SDR-v1",
            "color_profile": "linear_srgb_d65_sdr_v1",
            "layout": "CHW",
            "channel_order": "RGB",
            "data_range": [0.0, 1.0],
            "exposure": 1.0,
        }
        if record["contracts"] != {"reference": expected_contract, "prediction": expected_contract}:
            raise ValueError("missing or mismatched image contracts")
        psnr, ssim = record["metrics"]["psnr"], record["metrics"]["ssim"]
        if (
            psnr["protocol"] != "PSNR-PooledRGB-LinearSDR-v1"
            or ssim["protocol"] != "SSIM-Gaussian11-LinearSDR-RGB-v1"
            or psnr["status"] != "ok"
            or ssim["status"] != "ok"
            or record["preprocessing"]["accumulation_dtype"] != "float64"
            or record["preprocessing"]["crop_border"] != 0
            or record["preprocessing"]["clipping"] != "none"
        ):
            raise ValueError("unavailable or mismatched accepted metric evidence")
        errors.append(_number(psnr["squared_error_sum"], "measured squared error", 1e-300, 1e100))
        elements.append(_integer(psnr["element_count"], "metric elements", 1, 3 * 65536))
        similarities.append(_number(ssim["value"], "measured SSIM", -1.000001, 1.000001))
        expected_elements = (
            3 * protocol["lr_height"] * protocol["lr_width"] * protocol["scale"] ** 2
        )
        if elements[-1] != expected_elements:
            raise ValueError("metric image size differs from declared protocol")
        mse = errors[-1] / elements[-1]
        if psnr["mse"] != mse or psnr["value"] != -10 * math.log10(mse):
            raise ValueError("raw PSNR disagrees with its measured error")
    pooled_mse = sum(errors) / sum(elements)
    if (
        quality["pooled_mse"] != pooled_mse
        or quality["pooled_psnr_db"] != -10 * math.log10(pooled_mse)
        or quality["mean_ssim"] != statistics.mean(similarities)
    ):
        raise ValueError("quality summary differs from measured records")
    for key in ("state_sha256", "prediction_sha256", "source_sha256", "dataset_sha256"):
        digest = trial[key]
        if (
            type(digest) is not str
            or len(digest) != 64
            or any(c not in "0123456789abcdef" for c in digest)
        ):
            raise ValueError(f"missing or malformed {key}")
    if (
        trial["actual_parameters"] != trial["config"]["parameter_count"]
        or trial["actual_parameters"] > trial["trial_limits"]["max_parameters"]
    ):
        raise ValueError("actual parameter evidence mismatches config or budget")


def gate_promotion(candidate_trials, baseline_trials, thresholds):
    """Fail-closed advisory gate for matching reproduced quality AND latency.

    Accepts trial lists, not a boolean 'passed' attestation. Requires two exact
    state/prediction/quality reproductions per declared seed, full config hashes,
    identical protocol/data/runtime/source/budget identities, finite raw timings,
    and every seed meeting the thresholds. Plumbing scope always blocks promotion.
    A successful decision is only eligible for independent review; this function
    cannot write a selection, checkpoint, policy or model weight.
    """
    reasons = []
    try:
        _keys(thresholds, "min_psnr_gain_db max_latency_ratio", "thresholds")
        _number(thresholds["min_psnr_gain_db"], "min_psnr_gain_db", 0, 100)
        _number(thresholds["max_latency_ratio"], "max_latency_ratio", 0.01, 100)
        if not candidate_trials or not baseline_trials:
            raise ValueError("missing measured candidate or baseline evidence")
        groups = []
        for trials in (candidate_trials, baseline_trials):
            first = trials[0]
            if (
                first["purpose"] != "representative_quality_latency"
                or first["protocol"]["fixture_generator"] == GENERATOR
            ):
                raise ValueError("original-fixture plumbing evidence cannot establish promotion")
            p = first["protocol"]
            if p["repetitions"] < 2:
                raise ValueError("reproduction evidence requires at least two repetitions")
            expected = {(seed, rep) for seed in p["seeds"] for rep in range(p["repetitions"])}
            if {(t["seed"], t["repetition"]) for t in trials} != expected or len(trials) != len(
                expected
            ):
                raise ValueError("missing, duplicated or unexpected seed/repetition evidence")
            by_seed = {}
            for t in trials:
                if (
                    t["status"] != "completed"
                    or not t["progress"]["accounting_complete"]
                    or t["progress"]["completed_updates"] != p["updates"]
                    or t["progress"]["attempted_updates"] != p["updates"]
                ):
                    raise ValueError("failed or incomplete actual work")
                if (
                    canonical_hash(t["config"]) != t["config_sha256"]
                    or canonical_hash(t["protocol"]) != t["protocol_sha256"]
                ):
                    raise ValueError("config/protocol identity mismatch")
                for key in (
                    "config_sha256",
                    "protocol_sha256",
                    "source_sha256",
                    "dataset_sha256",
                    "environment",
                    "trial_limits",
                    "purpose",
                ):
                    if t[key] != first[key]:
                        raise ValueError(f"within-candidate {key} mismatch")
                if canonical_hash(t["fixture_manifest"]) != t["dataset_sha256"]:
                    raise ValueError("dataset identity mismatch")
                _verify_measurements(t, p)
                _number(t["quality"]["pooled_psnr_db"], "measured PSNR", -1000, 1000)
                raw = t["latency"]["samples_seconds"]
                if (
                    t["latency"]["warmups"] != p["latency_warmups"]
                    or t["latency"]["batch"] != p["batch"]
                    or t["latency"]["scope"] != "full_model_forward_including_input_validation"
                ):
                    raise ValueError("latency workload differs from declared protocol")
                if len(raw) != p["latency_samples"]:
                    raise ValueError("missing raw latency evidence")
                for sample in raw:
                    _number(sample, "latency sample", 1e-12, 60)
                if t["latency"]["median_seconds"] != statistics.median(raw):
                    raise ValueError("latency median differs from measured samples")
                by_seed.setdefault(t["seed"], []).append(t)
            for rows in by_seed.values():
                for t in rows[1:]:
                    for key in ("state_sha256", "prediction_sha256", "quality"):
                        if t[key] != rows[0][key]:
                            raise ValueError(f"nonreproducible {key}")
            groups.append(by_seed)
        c, b = candidate_trials[0], baseline_trials[0]
        for key in (
            "protocol_sha256",
            "dataset_sha256",
            "source_sha256",
            "environment",
            "trial_limits",
        ):
            if c[key] != b[key]:
                raise ValueError(f"comparison {key} mismatch")
        for seed, rows in groups[0].items():
            baseline = groups[1][seed]
            gain = rows[0]["quality"]["pooled_psnr_db"] - baseline[0]["quality"]["pooled_psnr_db"]
            ratio = statistics.median(
                v for t in rows for v in t["latency"]["samples_seconds"]
            ) / statistics.median(v for t in baseline for v in t["latency"]["samples_seconds"])
            if gain < thresholds["min_psnr_gain_db"]:
                reasons.append(f"seed {seed}: measured quality gate failed")
            if ratio > thresholds["max_latency_ratio"]:
                reasons.append(f"seed {seed}: measured latency gate failed")
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError) as exc:
        reasons.append(str(exc))
    return {"eligible_for_review": not reasons, "reasons": reasons, "activation_performed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, default=ROOT / "configs/experiments/search_space.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return _worker(args.worker)
    if args.output is None:
        parser.error("--output must name a new directory")
    report = run_search(json.loads(args.spec.read_text()), args.output)
    print(
        json.dumps(
            {
                "status": report["status"],
                "accounting": report["accounting"],
                "wall_seconds": report["wall_seconds"],
                "activation_performed": False,
            }
        )
    )
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
