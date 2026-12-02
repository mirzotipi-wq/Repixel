"""Reproducible original edge diagnostics and a frozen tiny CPU experiment.

No learned perceptual metric, natural-image quality, native SR benchmark, S1
execution, architecture selection or promotion is claimed. Evaluation requires
NumPy only. The explicitly invoked experiment requires optional CPU PyTorch.
Run ``PYTHONPATH=src python evaluation/edge_preservation.py --experiment NEW.json``.
The new file first records the declaration, then retains every sample/output,
both complete optimizer histories and all per-image measurements. No search,
early stopping, best checkpoint selection, external data or weights are used.
"""

from __future__ import annotations

import argparse
import base64
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import time
import zlib

import numpy as np

from repixel.evaluation.spatial_metrics import SDR_CONTRACT, evaluate_spatial


PROTOCOL = "RePixel-EdgePreservation-LinearSDR-v1"
EDGE_THRESHOLD = 1e-6
_PLAN = {
    "id": "A046-original-sharpening-diagnostic-v1",
    "purpose": "fixed-feature edge-restoration proxy; not native SR, S1 or promotion evidence",
    "data": "eight original 12x12 RGB analytic images; exact formulas in make_fixtures",
    "train_ids": ["train_vertical_step", "train_horizontal_step", "train_ramp", "train_impulse"],
    "heldout_ids": ["heldout_diagonal_step", "heldout_stripe", "heldout_ramp", "heldout_impulse"],
    "degradation": "3x3 arithmetic box blur, replicated borders, float64 then one float32 cast",
    "model": "x + gain * (x - box3(x)); one shared float32 scalar; unclipped",
    "initialization": "CPU generator seed 46; gain=(rand(1)-0.5)/10; identical clone per objective",
    "seed": 46,
    "parameter_count": 1,
    "objectives": [{"id": "mse", "edge_weight": 0.0}, {"id": "mse_plus_edge", "edge_weight": 4.0}],
    "optimizer": "full-batch SGD without momentum or weight decay",
    "learning_rate": 4.0,
    "updates_per_objective": 48,
    "total_updates": 96,
    "max_wall_seconds": 30.0,
    "cpu_threads": 1,
    "max_samples": 8,
    "shape_chw": [3, 12, 12],
    "evaluation": "all four held-out images and all four train images, final update only",
    "aggregation": "equal-image means of defined values, with available counts; reference determines availability",
    "selection": "none; no retries, tuning, discarded samples, checkpoint selection or promotion",
    "artifacts": "false-edge magnitude, residual neighbor variation and unclipped range excursions",
    "external_assets": "none; original analytic data and fixed formulas; Apache-2.0 project source",
    "gpu_seconds": 0,
    "paid_api_cost_usd": 0,
}


def canonical_hash(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def default_protocol():
    """Fresh complete declaration; changes require a separately reviewed protocol."""
    return deepcopy(_PLAN)


def array_identity(image):
    """Bind shape, dtype and exact stored C-order little-endian float32 bytes."""
    header = {"shape": list(image.shape), "dtype": "<f4"}
    prefix = json.dumps(header, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    return {**header, "sha256": hashlib.sha256(prefix + image.tobytes(order="C")).hexdigest()}


def _stored_array(image):
    return {
        **array_identity(image),
        "encoding": "base64-zlib-little-endian-float32-C",
        "payload": base64.b64encode(zlib.compress(image.tobytes(order="C"))).decode("ascii"),
    }


def _gradients(image):
    # Independent NumPy implementation: explicit separable derivative/smoothing
    # passes, rather than calling the training loss or any Torch filter.
    image = image.astype(np.float64)
    padded = np.pad(image, ((0, 0), (0, 0), (1, 1)), mode="edge")
    horizontal = (padded[:, :, 2:] - padded[:, :, :-2]) / 2
    padded = np.pad(horizontal, ((0, 0), (1, 1), (0, 0)), mode="edge")
    dx = (padded[:, :-2] + 2 * padded[:, 1:-1] + padded[:, 2:]) / 4
    padded = np.pad(image, ((0, 0), (1, 1), (0, 0)), mode="edge")
    vertical = (padded[:, 2:] - padded[:, :-2]) / 2
    padded = np.pad(vertical, ((0, 0), (0, 0), (1, 1)), mode="edge")
    dy = (padded[:, :, :-2] + 2 * padded[:, :, 1:-1] + padded[:, :, 2:]) / 4
    return dx, dy


def evaluate_edges(reference, prediction, *, reference_contract, prediction_contract):
    """Evaluate complete CHW RGB images, with no crop, clipping or conversion.

    Exactly the accepted spatial contract: little-endian float32, reference
    [0,1], finite unclipped prediction, identical nonempty [3,H,W] shapes. All
    arithmetic is float64. Direction is signed (opposite edges cost 2), averaged
    at reference edge sites; missing predicted edges cost 1 and are counted.
    Flat references have null direction/strength, never a fabricated perfect
    direction score. Artifact costs are diagnostics with explicit definitions.
    """
    spatial = evaluate_spatial(
        reference,
        prediction,
        reference_contract=reference_contract,
        prediction_contract=prediction_contract,
        crop_border=0,
        include_ssim=False,
    )
    rx, ry = _gradients(reference)
    px, py = _gradients(prediction)
    rm, pm = np.hypot(rx, ry), np.hypot(px, py)
    edges = rm > EDGE_THRESHOLD
    found = pm > EDGE_THRESHOLD
    count = int(edges.sum())
    matched = edges & found
    costs = np.ones_like(rm)
    # Divide each component first to avoid unnecessary products of large values.
    costs[matched] = 1 - np.clip(
        (rx[matched] / rm[matched]) * (px[matched] / pm[matched])
        + (ry[matched] / rm[matched]) * (py[matched] / pm[matched]),
        -1,
        1,
    )
    error = prediction.astype(np.float64) - reference.astype(np.float64)
    horizontal, vertical = np.diff(error, axis=2), np.diff(error, axis=1)
    neighbor_count = horizontal.size + vertical.size
    excursions = np.maximum(-prediction.astype(np.float64), 0) + np.maximum(
        prediction.astype(np.float64) - 1, 0
    )
    result = {
        "schema_version": 1,
        "protocol": PROTOCOL,
        "reference": array_identity(reference),
        "prediction": array_identity(prediction),
        "preprocessing": spatial["preprocessing"],
        "contracts": spatial["contracts"],
        "edge_definition": {
            "operator": "signed Sobel / 8 per component, per RGB channel",
            "padding": "replicate 1; complete image including borders; singleton axes supported",
            "component_mse_denominator": 2 * reference.size,
            "magnitude": "hypot(dx, dy)",
            "edge_threshold": EDGE_THRESHOLD,
            "direction": "mean(1-cos) over reference edges; missing predicted edges cost 1",
            "zero_reference_policy": "direction, missing-edge fraction and strength ratio are null",
            "aggregation": "equal sample/channel/pixel weights; no dataset aggregation implied",
        },
        "metrics": {
            "component_mse": float((np.square(px - rx) + np.square(py - ry)).mean() / 2),
            "magnitude_mae": float(np.abs(pm - rm).mean()),
            "reference_edge_sites": count,
            "matched_edge_sites": int(matched.sum()),
            "direction_error": float(costs[edges].mean()) if count else None,
            "direction_status": "ok" if count else "unavailable_no_reference_edges",
            "missing_edge_fraction": float((edges & ~found).sum() / count) if count else None,
            "strength_ratio": float(pm[edges].sum() / rm[edges].sum()) if count else None,
            "mse": spatial["metrics"]["psnr"]["mse"],
            "psnr": spatial["metrics"]["psnr"],
        },
        "artifact_costs": {
            "false_edge_magnitude": float(pm[~edges].mean()) if bool((~edges).any()) else None,
            "reference_flat_sites": int((~edges).sum()),
            "residual_neighbor_variation": (
                float((np.abs(horizontal).sum() + np.abs(vertical).sum()) / neighbor_count)
                if neighbor_count
                else 0.0
            ),
            "neighbor_pairs": neighbor_count,
            "out_of_range_fraction": float(np.count_nonzero(excursions) / prediction.size),
            "excursion_mean": float(excursions.mean()),
            "excursion_max": float(excursions.max()),
            "definitions": {
                "false_edge_magnitude": "mean predicted magnitude at reference nonedge sites",
                "residual_neighbor_variation": "mean absolute adjacent residual difference; 0 if no pairs",
                "excursion": "distance outside nominal [0,1], without clipping",
                "limits": "numerical artifact proxies; no detector of every ringing or aliasing pattern",
            },
        },
    }
    # A strong invariant for records: no silent NaN/Infinity serialization.
    json.dumps(result, allow_nan=False)
    return result


def _box3(image):
    p = np.pad(image.astype(np.float64), ((0, 0), (1, 1), (1, 1)), mode="edge")
    return (
        sum(
            p[:, y : y + image.shape[1], x : x + image.shape[2]] for y in range(3) for x in range(3)
        )
        / 9
    )


def make_fixtures():
    """Eight distinct authored fixtures with fixed source-disjoint train/heldout IDs."""
    y, x = np.indices((12, 12))
    patterns = (
        (x >= 6),
        (y >= 5),
        x / 11,
        ((x == 6) & (y == 5)),
        (x + y >= 11),
        ((x >= 4) & (x < 8)),
        (2 * x + y) / 33,
        ((x == 3) & (y == 8)),
    )
    result = []
    for index, (name, pattern) in enumerate(
        zip(_PLAN["train_ids"] + _PLAN["heldout_ids"], patterns)
    ):
        reference = (pattern[None] * np.array([1, 0.75, 0.5])[:, None, None]).astype("<f4")
        degraded = _box3(reference).astype("<f4")
        result.append(
            {
                "id": name,
                "split": "train" if index < 4 else "heldout",
                "reference": reference,
                "input": degraded,
            }
        )
    return result


def run_experiment():
    """Execute exactly the frozen declaration once; return complete retained evidence."""
    import torch

    from repixel.training.losses.edge import edge_loss

    start = time.monotonic()
    previous_threads = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        plan = default_protocol()
        fixtures = make_fixtures()
        references = torch.from_numpy(np.stack([f["reference"] for f in fixtures]))
        inputs = torch.from_numpy(np.stack([f["input"] for f in fixtures]))
        highpass = inputs - torch.from_numpy(
            np.stack([_box3(f["input"]).astype("<f4") for f in fixtures])
        )
        generator = torch.Generator(device="cpu").manual_seed(plan["seed"])
        initial = (torch.rand((), generator=generator) - 0.5) / 10
        result = {
            "schema_version": 1,
            "status": "running",
            "protocol": plan,
            "protocol_sha256": canonical_hash(plan),
            "environment": {
                "python": platform.python_version(),
                "torch": torch.__version__,
                "numpy": np.__version__,
                "platform": platform.platform(),
                "device": "cpu",
                "cpu_threads": 1,
            },
            "started_at": datetime.now(timezone.utc).isoformat(),
            "initial_gain": float(initial),
            "source_bindings": [],
            "samples": [
                {
                    "id": f["id"],
                    "split": f["split"],
                    "reference": _stored_array(f["reference"]),
                    "input": _stored_array(f["input"]),
                }
                for f in fixtures
            ],
            "trials": [],
            "actual_updates": 0,
            "promotion": "none; diagnostics only",
        }
        root = Path(__file__).resolve().parents[1]
        for relative in (
            "evaluation/edge_preservation.py",
            "src/repixel/training/losses/edge.py",
            "src/repixel/evaluation/spatial_metrics.py",
        ):
            content = (root / relative).read_bytes()
            result["source_bindings"].append(
                {
                    "path": relative,
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "bytes": len(content),
                }
            )
        for objective in plan["objectives"]:
            gain = torch.nn.Parameter(initial.clone())
            optimizer = torch.optim.SGD([gain], lr=plan["learning_rate"])
            trial = {
                "id": objective["id"],
                "edge_weight": objective["edge_weight"],
                "initial_gain": float(initial),
                "history": [],
                "outputs": [],
            }
            for step in range(plan["updates_per_objective"]):
                if time.monotonic() - start >= plan["max_wall_seconds"]:
                    raise TimeoutError("A046 experiment wall budget exceeded; no result selection")
                optimizer.zero_grad(set_to_none=True)
                prediction = inputs[:4] + gain * highpass[:4]
                mse = (
                    (prediction.to(torch.float64) - references[:4].to(torch.float64))
                    .square()
                    .mean()
                )
                edge = edge_loss(prediction, references[:4])
                loss = mse + objective["edge_weight"] * edge
                loss.backward()
                if not bool(torch.isfinite(gain.grad)):
                    raise ArithmeticError("nonfinite optimizer gradient")
                trial["history"].append(
                    {
                        "step": step + 1,
                        "gain_before": float(gain.detach()),
                        "mse": float(mse.detach()),
                        "edge_loss": float(edge.detach()),
                        "objective": float(loss.detach()),
                    }
                )
                optimizer.step()
                result["actual_updates"] += 1
            trial["final_gain"] = float(gain.detach())
            predictions = (inputs + gain.detach() * highpass).numpy()
            for fixture, prediction in zip(fixtures, predictions):
                trial["outputs"].append(
                    {
                        "id": fixture["id"],
                        "split": fixture["split"],
                        "prediction": _stored_array(prediction),
                        "evaluation": evaluate_edges(
                            fixture["reference"],
                            prediction,
                            reference_contract=SDR_CONTRACT,
                            prediction_contract=SDR_CONTRACT,
                        ),
                    }
                )
            # Equal-image means are explicit. No filtering by favorable metric.
            trial["split_means"] = {}
            for split in ("train", "heldout"):
                rows = [o["evaluation"] for o in trial["outputs"] if o["split"] == split]
                summary = {"image_count": len(rows), "available_counts": {}}
                for section, keys in (
                    (
                        "metrics",
                        (
                            "mse",
                            "component_mse",
                            "magnitude_mae",
                            "direction_error",
                            "missing_edge_fraction",
                            "strength_ratio",
                        ),
                    ),
                    (
                        "artifact_costs",
                        (
                            "false_edge_magnitude",
                            "residual_neighbor_variation",
                            "out_of_range_fraction",
                            "excursion_mean",
                            "excursion_max",
                        ),
                    ),
                ):
                    summary[section] = {}
                    summary["available_counts"][section] = {}
                    for key in keys:
                        values = [
                            row[section][key] for row in rows if row[section][key] is not None
                        ]
                        summary[section][key] = float(np.mean(values)) if values else None
                        summary["available_counts"][section][key] = len(values)
                trial["split_means"][split] = summary
            result["trials"].append(trial)
        result["elapsed_seconds"] = time.monotonic() - start
        if result["elapsed_seconds"] >= plan["max_wall_seconds"]:
            raise TimeoutError("A046 experiment exceeded wall budget during evaluation")
        result["status"] = "completed"
        json.dumps(result, allow_nan=False)
        return result
    finally:
        torch.set_num_threads(previous_threads)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True, help="new caller-owned JSON path")
    args = parser.parse_args()
    declaration = {
        "status": "declared_before_execution",
        "protocol": default_protocol(),
        "protocol_sha256": canonical_hash(default_protocol()),
    }
    # A failed attempt leaves its declaration, and cannot be silently rerun into
    # the same destination. Never overwrite an earlier experiment artifact.
    with args.experiment.open("x") as stream:
        json.dump(declaration, stream, indent=2, allow_nan=False)
        stream.write("\n")
    result = run_experiment()
    args.experiment.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "status": result["status"],
                "actual_updates": result["actual_updates"],
                "elapsed_seconds": result["elapsed_seconds"],
                "protocol_sha256": result["protocol_sha256"],
                "split_means": {trial["id"]: trial["split_means"] for trial in result["trials"]},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
