"""Finite original-fixture evaluation of accepted A037/A038/A034/A035 APIs.

``run_benchmark`` always uses a fresh child process and a new caller-owned output
directory. It preserves all inputs, outputs, configs, checkpoints and receipts.
No acquisition, promotion, checkpoint selection or repeated attempt is automatic.
Public API latency includes different validation/copy overhead across families;
these costs are explicitly incomparable, and are never kernel-only timings.
Import and --help require only the standard library. This is not S1 or evidence
of useful image quality, representative performance, or neural superiority.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import itertools
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import uuid


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "benchmarks/protocols/spatial.json"
# Canonical JSON identity, independently visible before any optimizer update.
PROTOCOL_SHA256 = "cdfc1645decd0ba8990179440fa9ff82feef721849dd5756f51d2bebece620b9"
_CODE_PATHS = (
    "benchmarks/spatial.py",
    "benchmarks/protocols/spatial.json",
    "training/train_spatial.py",
    "research/implementation_spec.md",
    "research/license_register.json",
    "src/repixel/data/synthetic.py",
    "src/repixel/data/degradation.py",
    "src/repixel/data/manifests.py",
    "src/repixel/data/dataset.py",
    "src/repixel/data/augmentation.py",
    "src/repixel/models/spatial/cnn.py",
    "src/repixel/models/spatial/residual.py",
    "src/repixel/models/spatial/upsampling.py",
    "src/repixel/training/engine.py",
    "src/repixel/training/checkpoint.py",
    "src/repixel/training/reproducibility.py",
    "src/repixel/training/tracking.py",
    "src/repixel/inference/spatial.py",
    "src/repixel/baselines.py",
    "src/repixel/evaluation/spatial_metrics.py",
    "src/repixel/evaluation/perceptual.py",
)


def canonical_hash(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def default_protocol():
    return json.loads(PROTOCOL_PATH.read_text())


def validate_protocol(protocol, *, expected_protocol_hash):
    """Only the predeclared, finite v1 protocol is executable; no override knob."""
    if canonical_hash(protocol) != PROTOCOL_SHA256 or expected_protocol_hash != PROTOCOL_SHA256:
        raise ValueError("evaluation protocol differs from the frozen v1 identity")
    return deepcopy(protocol)


def _write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    temporary.replace(path)


def _training():
    spec = importlib.util.spec_from_file_location(
        "a039_training", ROOT / "training/train_spatial.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source_identity():
    """HEAD is ancestry, including when the actual hash-bound sources are dirty."""

    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True, timeout=5
        ).stdout.strip()

    return {
        "source_commit": git("rev-parse", "HEAD"),
        "source_commit_role": "checkout_ancestry_actual_code_bound_by_sha256",
        "worktree_dirty": bool(git("status", "--porcelain", "--untracked-files=normal")),
        "code_sha256": {
            p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in _CODE_PATHS
        },
    }


def observed_cpu_identity():
    """Bounded Linux CPU model observation; never invent a hardware identity."""
    record = {
        "status": "unavailable",
        "model_names": [],
        "vendor_ids": [],
        "architecture": platform.machine(),
        "source": "/proc/cpuinfo",
        "maximum_read_bytes": 131072,
        "reason": None,
        "scope": "reported_CPU_model_not_unique_machine_or_clock_identity",
    }
    try:
        with Path("/proc/cpuinfo").open("rb") as stream:
            raw = stream.read(record["maximum_read_bytes"])
        for line in raw.decode("utf-8", errors="replace").splitlines():
            key, separator, value = line.partition(":")
            value = value.strip()[:256]
            if separator and value:
                destination = None
                if key.strip() in {"model name", "Hardware", "Processor"} and not value.isdigit():
                    destination = record["model_names"]
                elif key.strip() == "vendor_id":
                    destination = record["vendor_ids"]
                if destination is not None and value not in destination and len(destination) < 8:
                    destination.append(value)
        if record["model_names"]:
            record["status"] = "observed"
        else:
            record["reason"] = "CPU_model_label_missing_from_bounded_procfs_read"
    except OSError as error:
        record["reason"] = f"CPU_model_read_unavailable:{type(error).__name__}"
    return record


def make_fixture(directory, *, scale, protocol):
    """Persist A024 original sources and A023 exact, uncropped native-scale pairs."""
    import numpy as np
    from repixel.data.degradation import make_pair
    from repixel.data.manifests import content_digest, validate_manifest
    from repixel.data.synthetic import generate_spatial

    protocol = validate_protocol(protocol, expected_protocol_hash=PROTOCOL_SHA256)
    if type(scale) is not int or scale not in protocol["scales"]:
        raise ValueError("scale must be a declared native 2x or 4x")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    records = []
    fixture = protocol["fixture"]
    for index, source in enumerate(fixture["sources"]):
        hr, metadata = generate_spatial(
            {
                **source,
                "height": fixture["lr_height"] * scale,
                "width": fixture["lr_width"] * scale,
                "source_id": fixture["source_id_template"].format(scale=scale, index=index),
            }
        )
        lr, hr, degradation = make_pair(
            hr, scale=scale, source_id=metadata["source_id"], seed=metadata["seed"]
        )
        if not np.ptp(hr) > 0:
            raise ValueError("predeclared original source unexpectedly constant")
        record = {
            key: deepcopy(metadata[key])
            for key in (
                "schema_version",
                "source_id",
                "split",
                "seed",
                "protocol_id",
                "color_profile",
                "exposure",
                "generator",
                "provenance",
                "lineage",
            )
        }
        record.update(
            sample_id=fixture["sample_id_template"].format(scale=scale, index=index),
            scale=scale,
            degradation=degradation,
            metadata={"source_manifest": metadata["source_manifest"]},
        )
        for key, array in (("lr", lr), ("hr", hr)):
            raw = array.tobytes(order="C")
            filename = f"{record['sample_id']}-{key}.f32"
            (directory / filename).write_bytes(raw)
            record[key] = {
                "path": filename,
                "dtype": array.dtype.str,
                "shape": list(array.shape),
                "sha256": content_digest(raw, dtype=array.dtype.str, shape=array.shape),
            }
        records.append(record)
    manifest = {"schema_version": 1, "schema_id": "SampleRecord-v1", "records": records}
    validate_manifest(manifest)
    # Cross-split identity separation is checked explicitly as well as by A022.
    for key in ("source_id", "lr", "hr"):
        identities = [r[key] if key == "source_id" else r[key]["sha256"] for r in records]
        if len(set(identities)) != len(records):
            raise ValueError(f"original fixture {key} identities are not disjoint")
    _write_json(directory / "manifest.json", manifest)
    return manifest


def training_config(training, protocol, scale, architecture):
    config = training.default_config(scale, architecture)
    recipe = protocol["training"]
    config["seed"] = recipe["seed"]
    config["optimizer"] = deepcopy(recipe["optimizer"])
    config["engine"].update(
        max_steps=recipe["optimizer_updates_per_model_scale"],
        max_wall_seconds=recipe["max_wall_seconds_per_run"],
        batch_size=recipe["batch_size"],
        accumulation_steps=recipe["accumulation_steps"],
    )
    config["data"].update(epochs=recipe["epochs"], input_batch_size=recipe["input_batch_size"])
    return training.validate_config(config, expected_protocol_hash=training.protocol_hash())


def require_complete_training(summary, expected_steps=2):
    """Do not substitute requested steps for returned evidence, even on failure."""
    result = summary["result"]
    if (
        result["status"] != "completed"
        or type(result["steps_this_run"]) is not int
        or result["steps_this_run"] != expected_steps
        or result["completed_steps"] != expected_steps
        or summary["engine_result"] != result
        or summary["checkpoint_hash"] is None
        or summary["checkpoint_path"] is None
    ):
        raise ValueError("incomplete training: exact returned optimizer budget/checkpoint required")


def timing_summary(samples_ns, *, boundary):
    """Five raw samples; nearest-rank p95 is their maximum, not a tail estimate."""
    if len(samples_ns) != 5 or any(type(v) is not int or v < 0 for v in samples_ns):
        raise ValueError("timing requires five nonnegative integer nanosecond samples")
    ordered = sorted(samples_ns)
    return {
        "boundary": boundary,
        "clock": "perf_counter_ns",
        "unit": "nanoseconds",
        "warmup_calls": 1,
        "measured_calls": 5,
        "raw_samples_ns": list(samples_ns),
        "median_ns": statistics.median(samples_ns),
        "p95_nearest_rank_ns": ordered[math.ceil(0.95 * len(ordered)) - 1],
        "tail_definition": "sorted[ceil(0.95*n)-1]; n=5 so this is the maximum",
        "kernel_only_ns": None,
        "kernel_only_status": "unavailable_not_instrumented",
        "statistical_limit": "five_samples_of_tiny_original_inputs_not_representative_tail_latency",
    }


def comparison_status(left, right):
    """Explicitly refuse mismatched image/domain/crop/scale/learned budgets.

    A comparable distortion measurement still cannot support a superiority or
    useful-quality claim. Different interpolation and neural API overheads are
    always latency-incomparable. Checkpoint bodies normally differ by model.
    """
    reasons = []
    for key in ("evaluation_protocol_sha256", "image", "evaluation"):
        if left[key] != right[key]:
            reasons.append(f"{key}_differs")
    for row in (left, right):
        if row["kind"] == "neural":
            if (
                row["actual_optimizer_updates"] != row["declared_optimizer_updates"]
                or row["checkpoint_completed_steps"] != row["actual_optimizer_updates"]
                or not row["checkpoint_body_sha256"]
            ):
                reasons.append("incomplete_checkpoint_budget")
    if left["kind"] == right["kind"] == "neural":
        for key in ("training_budget_sha256", "actual_optimizer_updates"):
            if left[key] != right[key]:
                reasons.append(f"{key}_differs")
    latency_reasons = list(reasons)
    if left["latency"]["boundary"] != right["latency"]["boundary"]:
        latency_reasons.append("public_api_validation_hash_copy_overheads_differ")
    for key in ("environment_sha256",):
        if left[key] != right[key]:
            latency_reasons.append(f"{key}_differs")
    same_experiment = bool(left.get("experiment_id")) and left.get("experiment_id") == right.get(
        "experiment_id"
    )
    if not same_experiment and any(
        row.get("cpu_identity_status") != "observed" for row in (left, right)
    ):
        latency_reasons.append("cross_experiment_CPU_identity_unverified")
    for key in ("warmup_calls", "measured_calls"):
        if left["latency"][key] != right["latency"][key]:
            latency_reasons.append(f"timing_{key}_differs")
    return {
        "left": left["method"],
        "right": right["method"],
        "image": deepcopy(left["image"]),
        "distortion_comparable": not reasons,
        "distortion_incomparability_reasons": reasons,
        "latency_comparable": not latency_reasons,
        "latency_incomparability_reasons": latency_reasons,
        "claim_scope": "descriptive_original_fixture_measurements_only",
        "superiority_claim_allowed": False,
    }


def _timed_call(call, boundary):
    call()  # Exactly one unmeasured warmup at the same public API boundary.
    samples, outputs = [], []
    for _ in range(5):
        began = time.perf_counter_ns()
        value = call()
        samples.append(time.perf_counter_ns() - began)
        outputs.append(value)
    return outputs, timing_summary(samples, boundary=boundary)


def _evaluate_method(
    output,
    protocol,
    manifest,
    data_root,
    method,
    environment_hash,
    trained=None,
    *,
    experiment_id,
    cpu_identity,
):
    import numpy as np
    from repixel import baselines
    from repixel.data.manifests import content_digest
    from repixel.evaluation.spatial_metrics import SDR_CONTRACT, evaluate_spatial
    from repixel.inference.spatial import load_raw_input, load_spatial_checkpoint

    scale = manifest["records"][0]["scale"]
    manifest_hash = canonical_hash(manifest)
    predictor = None
    setup_began = time.perf_counter_ns()
    if trained is not None:
        summary, config = trained["summary"], trained["config"]
        require_complete_training(summary)
        predictor = load_spatial_checkpoint(
            summary["checkpoint_path"],
            expected_config=config,
            expected_manifest=manifest,
            expected_protocol_hash=summary["protocol_hash"],
            expected_checkpoint_hash=summary["checkpoint_hash"],
            device="cpu",
        )
        # Public model config records the actual constructor parameter count.
        parameter_count = trained["parameter_count"]
        if parameter_count != predictor.model_config["parameter_count"]:
            raise ValueError("checkpoint parameter count differs from the model config")
    else:
        parameter_count = 0  # Interpolation has no learned parameters.
    setup_ns = time.perf_counter_ns() - setup_began
    rows = []
    for record in sorted(manifest["records"], key=lambda r: r["sample_id"]):
        if record["split"] != "test":
            continue
        load_began = time.perf_counter_ns()
        tensor = load_raw_input(
            data_root,
            manifest,
            expected_manifest_hash=manifest_hash,
            sample_id=record["sample_id"],
            scale=scale,
        )
        array = tensor.numpy()
        hr_ref = record["hr"]
        raw_hr = (data_root / hr_ref["path"]).read_bytes()
        if (
            content_digest(raw_hr, dtype=hr_ref["dtype"], shape=tuple(hr_ref["shape"]))
            != hr_ref["sha256"]
        ):
            raise ValueError("reference bytes differ from the fixed manifest")
        reference = np.frombuffer(raw_hr, dtype="<f4").reshape(hr_ref["shape"])
        load_ns = time.perf_counter_ns() - load_began
        if predictor is not None:

            def call():
                return predictor.predict(
                    tensor,
                    layout="CHW",
                    scale=scale,
                    color_profile=protocol["evaluation"]["color_profile"],
                    exposure=1.0,
                    input_manifest=manifest,
                    expected_input_manifest_hash=manifest_hash,
                    sample_ids=[record["sample_id"]],
                    tile_size=None,
                )

            outputs, latency = _timed_call(call, protocol["timing"]["neural_boundary"])
            predictions = [value[0].numpy() for value in outputs]
            inference_record = outputs[-1][1]
        else:
            outputs, latency = _timed_call(
                lambda: baselines.upscale(array, scale=scale, mode=method),
                protocol["timing"]["baseline_boundary"],
            )
            predictions = outputs
            inference_record = baselines.protocol_metadata(scale=scale, mode=method)
        prediction = predictions[-1]
        if any(not np.array_equal(prediction, value) for value in predictions):
            raise ValueError("repeated predictions differ under the fixed timing protocol")
        raw = prediction.tobytes(order="C")
        relative = Path("outputs") / f"s{scale}-{method}-{record['sample_id']}.f32"
        (output / relative).write_bytes(raw)
        if (
            content_digest(array.tobytes(order="C"), dtype="<f4", shape=array.shape)
            != record["lr"]["sha256"]
        ):
            raise ValueError("method mutated the fixed input")
        metrics = evaluate_spatial(
            reference,
            prediction,
            reference_contract=SDR_CONTRACT,
            prediction_contract=SDR_CONTRACT,
            crop_border=0,
            include_ssim=True,
        )
        if metrics["metrics"]["ssim"]["status"] != "ok":
            raise ValueError("fixed fixture must retain enough pixels for SSIM11")
        row = {
            "experiment_id": experiment_id,
            "cpu_identity_status": cpu_identity["status"],
            "method": method,
            "kind": "neural" if predictor else "interpolation",
            "evaluation_protocol_sha256": PROTOCOL_SHA256,
            "image": {
                "scale": scale,
                "split": record["split"],
                "sample_id": record["sample_id"],
                "source_id": record["source_id"],
                "source_manifest_sha256": record["provenance"]["source_manifest_sha256"],
                "input_content_sha256": record["lr"]["sha256"],
                "reference_content_sha256": record["hr"]["sha256"],
                "input_shape": record["lr"]["shape"],
                "reference_shape": record["hr"]["shape"],
                "manifest_sha256": manifest_hash,
            },
            "evaluation": deepcopy(protocol["evaluation"]),
            "parameter_count": parameter_count,
            "parameter_count_basis": "checkpoint_model_tensor_elements_verified_against_config"
            if predictor
            else "no_learned_parameters",
            "training_config_sha256": trained["summary"]["config_hash"] if trained else None,
            "training_budget_sha256": trained["budget_sha256"] if trained else None,
            "declared_optimizer_updates": 2 if trained else 0,
            "actual_optimizer_updates": trained["summary"]["result"]["steps_this_run"]
            if trained
            else 0,
            "checkpoint_completed_steps": predictor.checkpoint_identity["completed_steps"]
            if predictor
            else None,
            "checkpoint_body_sha256": predictor.checkpoint_identity["body_sha256"]
            if predictor
            else None,
            "checkpoint_status": "verified" if predictor else "not_applicable",
            "model_state_sha256": predictor.checkpoint_identity["model_state_sha256"]
            if predictor
            else None,
            "output": {
                "path": relative.as_posix(),
                "shape": list(prediction.shape),
                "dtype": "<f4",
                "raw_sha256": hashlib.sha256(raw).hexdigest(),
                "content_sha256": content_digest(raw, dtype="<f4", shape=prediction.shape),
                "identical_across_five_measured_calls": True,
            },
            "metrics": metrics,
            "latency": latency,
            "overhead_outside_timing": {
                "method_setup_ns_shared_across_images": setup_ns,
                "input_and_reference_load_ns": load_ns,
                "separate_kernel_validation_copy_breakdown": "unavailable_not_instrumented",
            },
            "environment_sha256": environment_hash,
            "implementation_record": inference_record,
        }
        rows.append(row)
    return rows


def _execute(output):
    """Child-only implementation; run_benchmark is the process-isolated public API."""
    output = Path(output)
    protocol = validate_protocol(
        json.loads((output / "protocol.json").read_text()), expected_protocol_hash=PROTOCOL_SHA256
    )
    invocation = json.loads((output / "invocation.json").read_text())
    report = {
        "schema_version": 1,
        "status": "incomplete",
        "experiment_id": invocation["experiment_id"],
        "started_at_utc": invocation["started_at_utc"],
        "evaluation_protocol_sha256": PROTOCOL_SHA256,
        "protocol": protocol,
        "source": source_identity(),
        "training_runs": [],
        "rows": [],
        "comparisons": [],
        "actual_returned_optimizer_updates": 0,
        "optimizer_update_accounting_complete": True,
        "claims": deepcopy(protocol["claims"]),
    }
    try:
        from repixel.evaluation.perceptual import perceptual_availability
        from repixel.training.checkpoint import load_checkpoint
        from repixel.training.reproducibility import configure_cpu
        from repixel.training.tracking import read_run

        training = _training()
        report["environment"] = configure_cpu(39, threads=1, deterministic=True)
        report["environment"]["cpu_identity"] = observed_cpu_identity()
        report["environment_sha256"] = canonical_hash(report["environment"])
        report["capabilities"] = {
            "lpips": perceptual_availability(),
            "gpu": {"status": "not_executed", "reason": "CPU_only_protocol_zero_GPU_allowance"},
            "memory": {
                "status": "unavailable",
                "reason": "peak_RSS_and_kernel_memory_not_measured",
            },
        }
        (output / "outputs").mkdir()
        manifests, plan = {}, []
        for scale in protocol["scales"]:
            root = output / f"data-s{scale}"
            manifest = make_fixture(root, scale=scale, protocol=protocol)
            manifests[scale] = manifest
            for architecture in protocol["architectures"]:
                config = training_config(training, protocol, scale, architecture)
                plan.append(
                    {
                        "scale": scale,
                        "architecture": architecture,
                        "config": config,
                        "config_sha256": canonical_hash(config),
                        "manifest_sha256": canonical_hash(manifest),
                        "budget_sha256": canonical_hash(
                            {
                                k: config[k]
                                for k in (
                                    "recipe_id",
                                    "engine",
                                    "optimizer",
                                    "seed",
                                    "reproducibility",
                                    "data",
                                )
                            }
                        ),
                    }
                )
        # All sources, full recipes and budgets are frozen before the first update.
        _write_json(output / "plan.json", plan)
        report["predeclared_plan_sha256"] = canonical_hash(plan)
        report["manifests"] = {
            str(scale): {"path": f"data-s{scale}/manifest.json", "sha256": canonical_hash(manifest)}
            for scale, manifest in manifests.items()
        }
        _write_json(output / "result.json", report)
        for entry in plan:
            scale, architecture, config = entry["scale"], entry["architecture"], entry["config"]
            manifest = manifests[scale]
            began = time.perf_counter_ns()
            # If this raises after an unreported commit, counts must stay unknown.
            report["optimizer_update_accounting_complete"] = False
            _write_json(output / "result.json", report)
            summary = training.run_training(
                config,
                manifest,
                data_root=output / f"data-s{scale}",
                tracking_dir=output / f"training-s{scale}-{architecture}",
                expected_config_hash=entry["config_sha256"],
                expected_manifest_hash=entry["manifest_sha256"],
                expected_protocol_hash=training.protocol_hash(),
            )
            elapsed_ns = time.perf_counter_ns() - began
            trained = {
                **entry,
                "summary": summary,
                "elapsed_ns": elapsed_ns,
                "training_sample_ids": [
                    r["sample_id"] for r in manifest["records"] if r["split"] == "train"
                ],
                "validation_sample_ids": [
                    r["sample_id"] for r in manifest["records"] if r["split"] == "validation"
                ],
                "test_sample_ids": [
                    r["sample_id"] for r in manifest["records"] if r["split"] == "test"
                ],
            }
            report["training_runs"].append(trained)
            report["actual_returned_optimizer_updates"] += summary["result"]["steps_this_run"]
            report["optimizer_update_accounting_complete"] = True
            _write_json(output / "result.json", report)
            require_complete_training(summary)
            trained["tracked_provenance"] = read_run(summary["run_id"])["metadata"]["provenance"]
            payload = load_checkpoint(
                summary["checkpoint_path"],
                expected_config_hash=entry["config_sha256"],
                expected_manifest_hash=entry["manifest_sha256"],
            )
            trained["parameter_count"] = sum(t.numel() for t in payload["model"].values())
            trained["checkpoint_file_sha256"] = hashlib.sha256(
                Path(summary["checkpoint_path"]).read_bytes()
            ).hexdigest()
            _write_json(output / "result.json", report)
        for scale in protocol["scales"]:
            manifest = manifests[scale]
            for method in (*protocol["architectures"], *protocol["baselines"]):
                trained = next(
                    (
                        r
                        for r in report["training_runs"]
                        if r["scale"] == scale and r["architecture"] == method
                    ),
                    None,
                )
                report["rows"].extend(
                    _evaluate_method(
                        output,
                        protocol,
                        manifest,
                        output / f"data-s{scale}",
                        method,
                        report["environment_sha256"],
                        trained,
                        experiment_id=report["experiment_id"],
                        cpu_identity=report["environment"]["cpu_identity"],
                    )
                )
                _write_json(output / "result.json", report)
        for left, right in itertools.combinations(report["rows"], 2):
            if left["image"] == right["image"]:
                report["comparisons"].append(comparison_status(left, right))
        if len(report["rows"]) != 20 or report["actual_returned_optimizer_updates"] != 8:
            raise ValueError("finite suite did not produce its exact predeclared counts")
        if any(not row["distortion_comparable"] for row in report["comparisons"]):
            raise ValueError("fixed suite contains incomparable distortion settings")
        if source_identity()["code_sha256"] != report["source"]["code_sha256"]:
            raise ValueError("runtime source changed during the benchmark")
        report["status"] = "completed"
    except (Exception, KeyboardInterrupt) as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    report["child_finished"] = True
    _write_json(output / "result.json", report)
    return report


def run_benchmark(output_dir, *, protocol=None, expected_protocol_hash):
    """Execute once in a fresh CPU child, retaining partial evidence on failure.

    output_dir must not exist. Raises on protocol/path rejection before updates;
    runtime failures return an incomplete report with actual returned steps (or
    explicitly incomplete accounting). No retry and no artifact cleanup occurs.
    """
    protocol = validate_protocol(
        default_protocol() if protocol is None else protocol,
        expected_protocol_hash=expected_protocol_hash,
    )
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=False)
    _write_json(output / "protocol.json", protocol)
    invocation = {
        "experiment_id": str(uuid.uuid4()),
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "entrypoint": "benchmarks.spatial.run_benchmark",
        "evaluation_protocol_sha256": PROTOCOL_SHA256,
    }
    _write_json(output / "invocation.json", invocation)
    environment = dict(os.environ)
    environment.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    environment["PYTHONPATH"] = str(ROOT / "src")
    began = time.perf_counter_ns()
    returncode, failure = None, None
    command = [sys.executable, str(Path(__file__).resolve()), "--worker", str(output)]
    with (
        (output / "child.stdout").open("w") as stdout,
        (output / "child.stderr").open("w") as stderr,
    ):
        try:
            child = subprocess.run(
                command,
                cwd=ROOT,
                env=environment,
                stdout=stdout,
                stderr=stderr,
                timeout=protocol["runtime"]["subprocess_timeout_seconds"],
                check=False,
            )
            returncode = child.returncode
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
            failure = type(error).__name__
    result_path = output / "result.json"
    report = (
        json.loads(result_path.read_text())
        if result_path.exists()
        else {
            "status": "incomplete",
            "evaluation_protocol_sha256": PROTOCOL_SHA256,
            "training_runs": [],
            "rows": [],
            "actual_returned_optimizer_updates": 0,
            "optimizer_update_accounting_complete": False,
        }
    )
    # Identity and clock bounds are supervisor-owned even for a failed child.
    report.update(invocation)
    report["ended_at_utc"] = datetime.now(timezone.utc).isoformat()
    report["supervisor"] = {
        "elapsed_ns": time.perf_counter_ns() - began,
        "returncode": returncode,
        "failure": failure,
        "timeout_seconds": protocol["runtime"]["subprocess_timeout_seconds"],
        "runtime_mutation_containment": "fresh_child_process_parent_RNG_and_threads_untouched",
        "output_directory": str(output),
        "child_command": command,
    }
    if returncode != 0 or failure:
        report["status"] = "incomplete"
        if failure or not report.get("child_finished"):
            report["optimizer_update_accounting_complete"] = False
    _write_json(result_path, report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL_PATH)
    parser.add_argument("--expected-protocol-hash", default=PROTOCOL_SHA256)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker is not None:
        return 0 if _execute(args.worker)["status"] == "completed" else 2
    if args.output_dir is None:
        parser.error("--output-dir is required and must not exist")
    report = run_benchmark(
        args.output_dir,
        protocol=json.loads(args.protocol.read_text()),
        expected_protocol_hash=args.expected_protocol_hash,
    )
    print(
        json.dumps(
            {
                "status": report["status"],
                "result": str(args.output_dir.resolve() / "result.json"),
                "actual_returned_optimizer_updates": report["actual_returned_optimizer_updates"],
                "optimizer_update_accounting_complete": report[
                    "optimizer_update_accounting_complete"
                ],
                "measured_rows": len(report["rows"]),
            },
            allow_nan=False,
        )
    )
    return 0 if report["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
