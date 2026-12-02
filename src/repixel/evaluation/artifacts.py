"""Original, reference-aware linear-SDR artifact screens and bounded mitigations.

These are numerical diagnostics, not perceptual scores or universal classifiers.
Ringing means local reference-envelope violations near strong reference edges;
checkerboard means two-axis interaction in periodic *error* phase means;
smoothing means loss of reference gradient magnitude at its original location.
Each screen reports its own denominator and limitations. No input is clipped.

The optional study uses ten fixed original same-resolution images, no acquired
data, learned model, weights, optimization, scale change or train/test claim.
Its images and formulas are original RePixel work under Apache-2.0 (LICENSE).
"""

from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import time

import numpy as np

from repixel.data.manifests import content_digest
from repixel.evaluation.spatial_metrics import (
    SDR_CONTRACT,
    _array,
    _contract_record,
    _observed,
    _prepare,
    _psnr,
)

PROTOCOL = "ReferenceArtifactScreens-LinearSDR-v1"
MAX_PIXELS = 65536
MAX_DIMENSION = 512
EDGE_THRESHOLD = 0.25
EXCURSION_THRESHOLD = 1.0 / 64.0
PHASE_THRESHOLD = 1.0 / 64.0
SMOOTHING_THRESHOLD = 0.1


def _bounded(image, name):
    # Geometry is bounded before materializing any floating-point work arrays.
    if type(image) is np.ndarray and image.ndim == 3:
        height, width = image.shape[1:]
        if max(height, width) > MAX_DIMENSION or height * width > MAX_PIXELS:
            raise ValueError(f"{name} exceeds the {MAX_DIMENSION}/{MAX_PIXELS} geometry caps")


def _period(value):
    if type(value) is not int:
        raise TypeError("phase_period must be a built-in int, not bool or an enum")
    if value not in (2, 4):
        raise ValueError("phase_period must be 2 or 4")
    return value


def _windows(image, radius):
    padded = np.pad(image, ((0, 0), (radius, radius), (radius, radius)), mode="edge")
    return np.lib.stride_tricks.sliding_window_view(
        padded, (2 * radius + 1, 2 * radius + 1), axis=(1, 2)
    )


def _ringing(reference, prediction):
    edges = np.zeros(reference.shape, dtype=bool)
    for axis in (1, 2):
        strong = np.abs(np.diff(reference, axis=axis)) >= EDGE_THRESHOLD
        low, high = [slice(None)] * 3, [slice(None)] * 3
        low[axis], high[axis] = slice(None, -1), slice(1, None)
        edges[tuple(low)] |= strong
        edges[tuple(high)] |= strong
    eligible = _windows(edges, 2).any(axis=(-1, -2))
    count = int(eligible.sum())
    record = {
        "protocol": "ReferenceEdgeEnvelope-v1",
        "status": "ok" if count else "unavailable",
        "reason": None if count else "no_reference_edges_at_or_above_threshold",
        "value": None,
        "unit": "mean_absolute_envelope_excess_per_eligible_RGB_element",
        "eligible_element_count": count,
        "edge_threshold": EDGE_THRESHOLD,
        "edge_definition": "absolute_forward_difference_per_RGB_channel_ge_threshold_both_endpoints",
        "edge_dilation_radius": 2,
        "reference_envelope_radius": 2,
        "boundary": "replicate_current_evaluated_image",
        "excess_sum": None,
        "max_excess": None,
        "above_envelope_count": 0,
        "below_envelope_count": 0,
        "detected": None,
        "detection_rule": "max_excess_strictly_greater_than_threshold",
        "detection_threshold": EXCURSION_THRESHOLD,
        "limitation": "bias_or_spikes_near_edges_can_trigger; oscillations_inside_envelope_are_missed",
    }
    if not count:
        return record
    windows = _windows(reference, 2)
    below = np.maximum(windows.min(axis=(-1, -2)) - prediction, 0.0)
    above = np.maximum(prediction - windows.max(axis=(-1, -2)), 0.0)
    excess = (below + above)[eligible]
    total, maximum = float(excess.sum(dtype=np.float64)), float(excess.max())
    record.update(
        value=total / count,
        excess_sum=total,
        max_excess=maximum,
        above_envelope_count=int(np.count_nonzero(above[eligible])),
        below_envelope_count=int(np.count_nonzero(below[eligible])),
        detected=maximum > EXCURSION_THRESHOLD,
    )
    return record


def _phase_components(image, period):
    height, width = image.shape[1:]
    rows, columns = height // period, width // period
    if rows == 0 or columns == 0:
        return None
    balanced = image[:, : rows * period, : columns * period]
    means = balanced.reshape(3, rows, period, columns, period).mean(axis=(1, 3), dtype=np.float64)
    # Double centering removes constant error and row-only/column-only stripes.
    interaction = (
        means
        - means.mean(axis=2, keepdims=True, dtype=np.float64)
        - means.mean(axis=1, keepdims=True, dtype=np.float64)
        + means.mean(axis=(1, 2), keepdims=True, dtype=np.float64)
    )
    return means, interaction


def _checkerboard(reference, prediction, period, crop_border):
    height, width = reference.shape[1:]
    rows, columns = height // period, width // period
    count = rows * columns
    record = {
        "protocol": "ResidualPhaseInteraction-v1",
        "status": "ok" if count else "unavailable",
        "reason": None if count else "no_complete_phase_tile",
        "value": None,
        "unit": "RMS_two_axis_interaction_of_error_phase_means",
        "phase_period": period,
        "phase_origin_in_input": [crop_border, crop_border],
        "balanced_shape": [3, rows * period, columns * period],
        "samples_per_channel_phase": count,
        "excluded_bottom_rows": height % period,
        "excluded_right_columns": width % period,
        "residual_phase_means": None,
        "phase_interaction": None,
        "detected": None,
        "detection_rule": "RMS_strictly_greater_than_threshold",
        "detection_threshold": PHASE_THRESHOLD,
        "formula": "mu[a,b]-mean_b(mu[a,b])-mean_a(mu[a,b])+mean_ab(mu)",
        "limitation": "global_phase_coherence_only; local_or_different_period_errors_can_cancel",
    }
    if count:
        means, interaction = _phase_components(prediction - reference, period)
        value = float(np.sqrt(np.mean(interaction**2, dtype=np.float64)))
        record.update(
            value=value,
            residual_phase_means=means.tolist(),
            phase_interaction=interaction.tolist(),
            detected=value > PHASE_THRESHOLD,
        )
    return record


def _smoothing(reference, prediction):
    reference_sum, deficit_sum, prediction_sum, count = 0.0, 0.0, 0.0, 0
    for axis in (1, 2):
        ref_gradient = np.abs(np.diff(reference, axis=axis))
        pred_gradient = np.abs(np.diff(prediction, axis=axis))
        reference_sum += float(ref_gradient.sum(dtype=np.float64))
        prediction_sum += float(pred_gradient.sum(dtype=np.float64))
        deficit_sum += float(np.maximum(ref_gradient - pred_gradient, 0.0).sum(dtype=np.float64))
        count += int(ref_gradient.size)
    available = reference_sum > 0
    ratio = deficit_sum / reference_sum if available else None
    return {
        "protocol": "ReferenceGradientDeficit-v1",
        "status": "ok" if available else "unavailable",
        "reason": None if available else "zero_reference_gradient_sum",
        "value": ratio,
        "unit": "fraction_of_reference_absolute_forward_gradient_mass_lost_at_reference_locations",
        "reference_gradient_sum": reference_sum,
        "prediction_gradient_sum": prediction_sum,
        "deficit_sum": deficit_sum,
        "adjacency_element_count": count,
        "axes": ["y", "x"],
        "boundary": "valid_forward_adjacencies_no_padding",
        "detected": ratio > SMOOTHING_THRESHOLD if available else None,
        "detection_rule": "deficit_fraction_strictly_greater_than_threshold",
        "detection_threshold": SMOOTHING_THRESHOLD,
        "limitation": "misregistration_can_trigger; matching_magnitude_with_wrong_direction_is_missed",
    }


def evaluate_artifacts(
    reference,
    prediction,
    *,
    reference_contract,
    prediction_contract,
    phase_period=2,
    crop_border=0,
):
    """Return reference-based screens, full-frame/cropped PSNR, and range counts.

    The accepted ImageContract validates complete CHW little-endian FP32 inputs
    before cropping: reference [0,1], prediction any finite FP32. All arithmetic
    starts after conversion to FP64. Crop changes the local envelope boundary;
    it never hides nonfinite input. Phase analysis uses a balanced top-left
    multiple of the selected period and explicitly reports excluded remainders.
    The other screens and PSNR use the entire evaluated region.

    ``detected`` is a fixed diagnostic threshold decision, not a calibrated
    probability. Missing edges, texture, or phase tiles yield null/unavailable.
    """
    period = _period(phase_period)
    _bounded(reference, "reference")
    _bounded(prediction, "prediction")
    reference, prediction, record = _prepare(
        reference, prediction, reference_contract, prediction_contract, crop_border
    )
    record["implementation"] = "repixel.numpy.artifacts.v1"
    record["artifact_protocol"] = PROTOCOL
    record["interpretation"] = "numerical_reference_screens_not_perceptual_quality"
    record["metrics"] = {
        "psnr": _psnr(reference, prediction),
        "ringing": _ringing(reference, prediction),
        "checkerboard": _checkerboard(reference, prediction, period, int(crop_border)),
        "smoothing": _smoothing(reference, prediction),
    }
    return record


def _binomial3(image):
    weights = np.array([1.0, 2.0, 1.0], dtype=np.float64)
    weights = weights[:, None] * weights[None, :] / 16.0
    return np.sum(_windows(image, 1) * weights, axis=(-1, -2), dtype=np.float64)


def mitigate_artifacts(prediction, *, prediction_contract, method, phase_period=2):
    """Return a new FP32 prediction and an explicit transformation record.

    These fixed experimental transforms use *only the prediction*, never the
    reference. ``median3`` takes a replicated 3x3 per-channel median and can
    erase thin detail. ``phase_balance`` subtracts the balanced phase interaction
    of the prediction itself, extended to incomplete edge tiles, and can erase
    genuine periodic texture. ``unsharp3`` computes p + .5*(p-B(p)), with B the
    replicated separable [1,2,1]/4 filter, and can introduce noise and overshoot.
    Filtering is FP64 followed by one FP32 narrowing; no clipping occurs.
    """
    period = _period(phase_period)
    if type(method) is not str or method not in ("median3", "phase_balance", "unsharp3"):
        raise ValueError("method must be median3, phase_balance or unsharp3")
    contract = _contract_record(prediction_contract, "prediction_contract")
    _bounded(prediction, "prediction")
    _array(prediction, "prediction")
    work = prediction.astype(np.float64)
    record = {
        "protocol": "OriginalBlindMitigations-v1",
        "method": method,
        "contract": contract,
        "reference_used": False,
        "arithmetic_dtype": "float64",
        "output_dtype": "float32",
        "narrowings": 1,
        "clipping": "none",
        "boundary": "replicate" if method != "phase_balance" else "periodic_pattern_extension",
        "input_observed": _observed(prediction),
    }
    if method == "median3":
        result = np.median(_windows(work, 1), axis=(-1, -2))
        record["formula"] = "per_channel_median_of_replicated_3x3_window"
        record["known_cost"] = "can_remove_thin_edges_and_texture"
    elif method == "unsharp3":
        result = work + 0.5 * (work - _binomial3(work))
        record["formula"] = "p+0.5*(p-separable_binomial_121_over_4(p))"
        record["known_cost"] = "can_amplify_noise_and_create_ringing_and_range_excursions"
    else:
        components = _phase_components(work, period)
        if components is None:
            raise ValueError("phase_balance requires at least one complete phase tile")
        _, interaction = components
        height, width = work.shape[1:]
        correction = interaction[:, np.arange(height)[:, None] % period, np.arange(width) % period]
        result = work - correction
        record.update(
            formula="p-phase_interaction_of_balanced_prediction_phase_means",
            phase_period=period,
            phase_interaction=interaction.tolist(),
            balanced_shape=[3, height // period * period, width // period * period],
            known_cost="can_remove_genuine_periodic_texture; partial_edges_need_not_preserve_global_mean",
        )
    with np.errstate(over="ignore", invalid="ignore"):
        output = np.asarray(result, dtype="<f4")
    if not np.isfinite(output).all():
        raise ArithmeticError("mitigation is not representable as finite FP32; no clipping applied")
    record["output_observed"] = _observed(output)
    return output, record


def default_study_config():
    """Return the fixed finite study declaration, also stored in configs/."""
    cases = [
        ("ringing_step", "median3", 2),
        ("clean_step_median", "median3", 2),
        ("clean_thin_line", "median3", 2),
        ("checkerboard2_error", "phase_balance", 2),
        ("checkerboard4_error", "phase_balance", 4),
        ("genuine_checkerboard2", "phase_balance", 2),
        ("genuine_checkerboard4", "phase_balance", 4),
        ("axis_stripe_error", "phase_balance", 2),
        ("blurred_step", "unsharp3", 2),
        ("clean_step_unsharp", "unsharp3", 2),
    ]
    return {
        "schema_version": 1,
        "experiment_id": "A047-original-artifact-screens-v1",
        "purpose": "fixed_synthetic_diagnostic_and_mitigation_costs_not_perceptual_quality",
        "provenance": {
            "creator": "RePixel A047 original analytic fixtures and formulas",
            "license": "Apache-2.0",
            "license_file": "LICENSE",
            "external_assets": [],
            "learned_weights": False,
        },
        "input": {
            "shape": [3, 12, 16],
            "dtype": "<f4",
            "contract": "ReplicateResidual-SDR-v1",
            "color_profile": "linear_srgb_d65_sdr_v1",
            "acquisition": "none_same_resolution_analytic_images_no_LR_HR_pair",
            "crop_border": 0,
            "metric_arithmetic": "float64_before_subtraction_filtering_and_reduction",
            "prediction_clipping": False,
        },
        "budget": {
            "case_count": 10,
            "evaluations_per_case": 2,
            "max_total_metric_evaluations": 20,
            "optimizer_updates": 0,
            "max_study_wall_seconds": 10.0,
            "max_retained_record_bytes": 1048576,
            "external_command_timeout_seconds": 180,
            "device": "cpu",
            "gpu_seconds": 0,
            "paid_api_calls": 0,
        },
        "cases": [
            {"id": name, "method": method, "phase_period": period} for name, method, period in cases
        ],
        "retention": "every_reference_original_prediction_and_modified_prediction_lossless_base64_raw_FP32_with_dtype_shape_and_content_digest",
        "selection": "all_predeclared_cases_no_tuning_or_best_case_selection",
        "limits": [
            "Reference-aware numerical screens are not universal artifact classifiers or perceptual scores.",
            "Mitigations use prediction only and can destroy genuine texture or introduce overshoot.",
            "No training, model comparison, acquisition, S1 execution or promotion is performed.",
        ],
    }


def _canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def _fixture(name):
    y, x = np.indices((12, 16))
    step = np.broadcast_to((x >= 8).astype("<f4"), (3, 12, 16)).copy()
    if name in ("ringing_step", "clean_step_median"):
        reference = (0.25 + 0.5 * step).astype("<f4")
        prediction = reference.copy()
        formula = "R=G=B=0.25+0.5*(x>=8)"
        if name == "ringing_step":
            prediction[:, :, 6] -= np.float32(0.125)
            prediction[:, :, 9] += np.float32(0.125)
            formula += "; prediction subtracts 0.125 at x=6 and adds 0.125 at x=9"
    elif name == "clean_thin_line":
        reference = np.full((3, 12, 16), 0.25, dtype="<f4")
        reference[:, :, 8] = 0.75
        prediction = reference.copy()
        formula = "R=G=B=0.25+0.5*(x==8); prediction=reference"
    elif "checkerboard" in name:
        period = 4 if "4" in name else 2
        tile = ((x // (period // 2) + y // (period // 2)) % 2) * 2 - 1
        pattern = np.broadcast_to(0.5 + 0.125 * tile, (3, 12, 16)).astype("<f4").copy()
        reference = pattern.copy() if name.startswith("genuine") else np.full_like(pattern, 0.5)
        prediction = pattern
        formula = f"q=2*((floor(x/{period // 2})+floor(y/{period // 2}))%2)-1; p=.5+.125*q"
        formula += "; reference=prediction" if name.startswith("genuine") else "; reference=.5"
    elif name == "axis_stripe_error":
        reference = np.full((3, 12, 16), 0.5, dtype="<f4")
        prediction = (
            np.broadcast_to(0.5 + 0.125 * (2 * (x % 2) - 1), reference.shape).astype("<f4").copy()
        )
        formula = "reference=.5; prediction=.5+.125*(2*(x%2)-1), independent_of_y"
    elif name in ("blurred_step", "clean_step_unsharp"):
        reference = step
        prediction = (
            _binomial3(step.astype(np.float64)).astype("<f4")
            if name == "blurred_step"
            else step.copy()
        )
        formula = (
            "R=G=B=(x>=8); prediction=binomial3(reference)"
            if name == "blurred_step"
            else "R=G=B=(x>=8); prediction=reference"
        )
    else:
        raise ValueError("unknown fixed study fixture")
    return reference, prediction, formula


def _retained_image(image):
    raw = image.tobytes(order="C")
    return {
        "encoding": "base64_raw_C_order",
        "dtype": "<f4",
        "shape": list(image.shape),
        "byte_count": len(raw),
        "content_sha256": content_digest(raw, dtype="<f4", shape=image.shape),
        "data_base64": base64.b64encode(raw).decode("ascii"),
    }


def run_synthetic_study(config):
    """Execute every pinned case once and retain all source and modified images.

    Configuration must exactly match default_study_config(), including JSON
    types. Every case gets before/after diagnostics and pooled RGB MSE/PSNR.
    No retry, tuning, training, external access or selection occurs. The ten
    second deadline is checked between each bounded image operation. An error
    interrupts the study; the CLI writes no complete receipt on failure.
    """
    if type(config) is not dict or _canonical(config) != _canonical(default_study_config()):
        raise ValueError("study config must exactly match the pinned original-artifact study")
    start, cpu_start = time.monotonic(), time.process_time()
    started_at = datetime.now(timezone.utc).isoformat()
    budget = config["budget"]
    rows = []

    def check_time():
        if time.monotonic() - start > budget["max_study_wall_seconds"]:
            raise TimeoutError("fixed artifact study exceeded its declared wall budget")

    for case in config["cases"]:
        check_time()
        reference, original, formula = _fixture(case["id"])
        kwargs = {
            "reference_contract": SDR_CONTRACT,
            "prediction_contract": SDR_CONTRACT,
            "phase_period": case["phase_period"],
        }
        before = evaluate_artifacts(reference, original, **kwargs)
        check_time()
        modified, transform = mitigate_artifacts(
            original,
            prediction_contract=SDR_CONTRACT,
            method=case["method"],
            phase_period=case["phase_period"],
        )
        check_time()
        after = evaluate_artifacts(reference, modified, **kwargs)
        check_time()
        delta = after["metrics"]["psnr"]["mse"] - before["metrics"]["psnr"]["mse"]
        rows.append(
            {
                "case": case.copy(),
                "fixture_formula": formula,
                "source_provenance": config["provenance"].copy(),
                "images": {
                    "reference": _retained_image(reference),
                    "original_prediction": _retained_image(original),
                    "modified_prediction": _retained_image(modified),
                },
                "before": before,
                "after": after,
                "transformation": transform,
                "distortion_change": {
                    "mse_after_minus_before": delta,
                    "mse_increased": delta > 0,
                    "interpretation": "numeric_distortion_change_only_not_perceptual_quality",
                },
            }
        )
    result = {
        "schema_version": 1,
        "status": "completed",
        "experiment_id": config["experiment_id"],
        "config": json.loads(_canonical(config)),
        "config_sha256": hashlib.sha256(_canonical(config).encode("utf-8")).hexdigest(),
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "started_at": started_at,
        "completed_cases": len(rows),
        "actual_metric_evaluations": 2 * len(rows),
        "actual_optimizer_updates": 0,
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "rows": rows,
        "wall_seconds": time.monotonic() - start,
        "process_cpu_seconds": time.process_time() - cpu_start,
        "limitations": config["limits"],
    }
    if len(_canonical(result).encode("utf-8")) > budget["max_retained_record_bytes"]:
        raise ValueError("retained study record exceeds its pinned byte budget")
    check_time()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; prior observations must not be overwritten")
    result = run_synthetic_study(json.loads(args.study.read_text()))
    # Exclusive creation also rejects a concurrent writer after the precheck.
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")
    print(
        f"Completed {result['completed_cases']} cases / {result['actual_metric_evaluations']} metric evaluations; no optimizer updates"
    )


if __name__ == "__main__":
    main()
