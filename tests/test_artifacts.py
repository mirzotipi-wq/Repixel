"""Original Apache-2.0 analytic fixtures and independent scalar metric oracles."""

import base64
from dataclasses import replace
from enum import IntEnum
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from repixel.evaluation import artifacts
from repixel.evaluation.spatial_metrics import SDR_CONTRACT, measure_psnr


def evaluate(reference, prediction, **kwargs):
    return artifacts.evaluate_artifacts(
        reference,
        prediction,
        reference_contract=SDR_CONTRACT,
        prediction_contract=SDR_CONTRACT,
        **kwargs,
    )


def mitigate(prediction, method, **kwargs):
    return artifacts.mitigate_artifacts(
        prediction, prediction_contract=SDR_CONTRACT, method=method, **kwargs
    )


def rgb(plane):
    return np.broadcast_to(np.asarray(plane, dtype="<f4"), (3, *np.shape(plane))).copy()


def step(height=12, width=16, low=0.25, high=0.75):
    out = np.full((3, height, width), low, dtype="<f4")
    out[:, :, width // 2 :] = high
    return out


def fraction(value):
    return Fraction.from_float(float(value))


def scalar_smoothing(reference, prediction):
    total, loss, predicted, count = Fraction(0), Fraction(0), Fraction(0), 0
    _, height, width = reference.shape
    for c in range(3):
        for y in range(height):
            for x in range(width):
                for ny, nx in ((y + 1, x), (y, x + 1)):
                    if ny < height and nx < width:
                        dr = abs(fraction(reference[c, ny, nx]) - fraction(reference[c, y, x]))
                        dp = abs(fraction(prediction[c, ny, nx]) - fraction(prediction[c, y, x]))
                        total += dr
                        predicted += dp
                        loss += max(dr - dp, 0)
                        count += 1
    return float(total), float(predicted), float(loss), count


def scalar_phase(reference, prediction, period):
    """Exact rational nested phase sums; no production reshaping/reductions."""
    height, width = reference.shape[1:]
    height, width = height // period * period, width // period * period
    energies = []
    for c in range(3):
        table = []
        for a in range(period):
            row = []
            for b in range(period):
                values = [
                    fraction(prediction[c, y, x]) - fraction(reference[c, y, x])
                    for y in range(a, height, period)
                    for x in range(b, width, period)
                ]
                row.append(sum(values) / len(values))
            table.append(row)
        grand = sum(sum(row) for row in table) / period**2
        for a in range(period):
            for b in range(period):
                row_mean = sum(table[a]) / period
                column_mean = sum(table[aa][b] for aa in range(period)) / period
                energies.append((table[a][b] - row_mean - column_mean + grand) ** 2)
    return math.sqrt(float(sum(energies) / len(energies)))


def scalar_ringing(reference, prediction):
    """Independent point/edge enumeration with exact rational differences."""
    _, height, width = reference.shape
    count, total, maximum, below_count, above_count = 0, Fraction(0), Fraction(0), 0, 0
    for c in range(3):
        edge_points = set()
        for y in range(height):
            for x in range(width):
                for ny, nx in ((y + 1, x), (y, x + 1)):
                    if ny < height and nx < width:
                        difference = abs(
                            fraction(reference[c, ny, nx]) - fraction(reference[c, y, x])
                        )
                        if difference >= Fraction(1, 4):
                            edge_points.update(((y, x), (ny, nx)))
        for y in range(height):
            for x in range(width):
                if not any(max(abs(y - ey), abs(x - ex)) <= 2 for ey, ex in edge_points):
                    continue
                neighborhood = [
                    fraction(
                        reference[
                            c, min(height - 1, max(0, y + dy)), min(width - 1, max(0, x + dx))
                        ]
                    )
                    for dy in range(-2, 3)
                    for dx in range(-2, 3)
                ]
                p = fraction(prediction[c, y, x])
                below, above = max(min(neighborhood) - p, 0), max(p - max(neighborhood), 0)
                total += below + above
                maximum = max(maximum, below + above)
                below_count += below > 0
                above_count += above > 0
                count += 1
    return count, float(total), float(maximum), below_count, above_count


def scalar_filter(image, method):
    """Explicit scalar replication, sort, and integer binomial coefficients."""
    output = np.empty(image.shape, dtype="<f4")
    _, height, width = image.shape
    for c in range(3):
        for y in range(height):
            for x in range(width):
                neighbors = [
                    float(image[c, min(height - 1, max(0, y + dy)), min(width - 1, max(0, x + dx))])
                    for dy in (-1, 0, 1)
                    for dx in (-1, 0, 1)
                ]
                if method == "median3":
                    value = sorted(neighbors)[4]
                else:
                    filtered = (
                        sum(v * w for v, w in zip(neighbors, (1, 2, 1, 2, 4, 2, 1, 2, 1))) / 16
                    )
                    value = float(image[c, y, x]) * 1.5 - filtered * 0.5
                output[c, y, x] = value
    return output


class ArtifactDetectorTests(unittest.TestCase):
    def test_ringing_positive_and_exact_negative_edge(self):
        reference = step()
        prediction = reference.copy()
        prediction[:, :, 6] -= np.float32(0.125)
        prediction[:, :, 9] += np.float32(0.125)
        score = evaluate(reference, prediction)["metrics"]["ringing"]
        self.assertIs(score["detected"], True)
        self.assertEqual(score["eligible_element_count"], 216)
        self.assertEqual(score["excess_sum"], 9)
        self.assertEqual(score["value"], 1 / 24)
        self.assertEqual(score["max_excess"], 0.125)
        self.assertEqual(score["above_envelope_count"], 36)
        self.assertEqual(score["below_envelope_count"], 36)
        pristine = evaluate(reference, reference)["metrics"]["ringing"]
        self.assertEqual(pristine["value"], 0)
        self.assertIs(pristine["detected"], False)

    def test_ringing_scalar_oracle_non_square_border_and_rgb(self):
        channel, y, x = np.indices((3, 7, 9))
        reference = (((3 * x + 7 * y + channel) % 9) / 8).astype("<f4")
        prediction = (reference.astype(np.float64) + ((x + y) % 3 - 1) / 8).astype("<f4")
        score = evaluate(reference, prediction)["metrics"]["ringing"]
        count, total, maximum, below, above = scalar_ringing(reference, prediction)
        self.assertEqual(
            (score["eligible_element_count"], score["excess_sum"], score["max_excess"]),
            (count, total, maximum),
        )
        self.assertEqual(
            (score["below_envelope_count"], score["above_envelope_count"]), (below, above)
        )

    def test_ringing_negative_real_texture_and_monotone_edge(self):
        y, x = np.indices((12, 16))
        texture = rgb(((x + y) % 2) * 0.5 + 0.25)
        monotone = rgb(np.broadcast_to(np.linspace(0, 1, 16), (12, 16)))
        for reference in (texture, step(low=0, high=1), monotone):
            with self.subTest(kind=float(reference[0, 0, 0]), contrast=float(reference.max())):
                score = evaluate(reference, reference)["metrics"]["ringing"]
                self.assertIn(score["detected"], (False, None))
                self.assertIn(score["value"], (0, None))

    def test_ringing_strict_threshold_and_missing_edges(self):
        reference = step()
        for amplitude, detected in ((1 / 64, False), (1 / 32, True)):
            with self.subTest(amplitude=amplitude):
                prediction = reference.copy()
                prediction[:, :, 6] -= np.float32(amplitude)
                self.assertIs(
                    evaluate(reference, prediction)["metrics"]["ringing"]["detected"], detected
                )
        flat = np.full((3, 4, 4), 0.5, dtype="<f4")
        record = evaluate(flat, flat)["metrics"]["ringing"]
        self.assertEqual(record["status"], "unavailable")
        self.assertIsNone(record["value"])
        self.assertEqual(record["eligible_element_count"], 0)

    def test_checkerboard_positive_for_native_two_and_four_phases(self):
        y, x = np.indices((12, 16))
        reference = np.full((3, 12, 16), 0.5, dtype="<f4")
        for period in (2, 4):
            with self.subTest(period=period):
                pattern = 2 * ((x // (period // 2) + y // (period // 2)) % 2) - 1
                prediction = rgb(0.5 + 0.125 * pattern)
                score = evaluate(reference, prediction, phase_period=period)["metrics"][
                    "checkerboard"
                ]
                self.assertEqual(score["value"], 0.125)
                self.assertIs(score["detected"], True)
                self.assertEqual(score["samples_per_channel_phase"], 192 // period**2)

    def test_checkerboard_negative_real_texture_edges_bias_and_stripes(self):
        y, x = np.indices((12, 16))
        texture = rgb(0.5 + 0.125 * (2 * ((x + y) % 2) - 1))
        flat = np.full_like(texture, 0.5)
        pairs = [
            (texture, texture),
            (step(), step()),
            (flat, flat + np.float32(0.125)),
            (flat, rgb(0.5 + 0.125 * (2 * (x % 2) - 1))),
            (flat, rgb(0.5 + 0.125 * (2 * (y % 2) - 1))),
            (flat, step()),
        ]
        for index, (reference, prediction) in enumerate(pairs):
            for period in (2, 4):
                with self.subTest(pair=index, period=period):
                    score = evaluate(reference, prediction, phase_period=period)["metrics"][
                        "checkerboard"
                    ]
                    self.assertEqual(score["value"], 0)
                    self.assertIs(score["detected"], False)

    def test_checkerboard_fraction_oracle_crop_odd_dimensions_and_rgb(self):
        c, y, x = np.indices((3, 9, 11))
        reference = ((x + 2 * y + c) % 17 / 16).astype("<f4")
        prediction = (reference.astype(np.float64) + ((3 * x + y + c) % 7 - 3) / 32).astype("<f4")
        for period in (2, 4):
            with self.subTest(period=period):
                score = evaluate(reference, prediction, crop_border=1, phase_period=period)[
                    "metrics"
                ]["checkerboard"]
                expected = scalar_phase(reference[:, 1:-1, 1:-1], prediction[:, 1:-1, 1:-1], period)
                self.assertAlmostEqual(score["value"], expected, places=16)
                self.assertEqual(score["phase_origin_in_input"], [1, 1])
                self.assertEqual(score["excluded_bottom_rows"], 7 % period)
                self.assertEqual(score["excluded_right_columns"], 9 % period)

    def test_checkerboard_excluded_border_is_still_measured_by_distortion(self):
        reference = np.full((3, 5, 7), 0.5, dtype="<f4")
        prediction = reference.copy()
        prediction[:, -1, :] = 2
        record = evaluate(reference, prediction, phase_period=4)
        self.assertEqual(record["metrics"]["checkerboard"]["value"], 0)
        self.assertGreater(record["metrics"]["psnr"]["mse"], 0)
        self.assertEqual(record["observed_values"]["prediction"]["above_range_count"], 21)

    def test_smoothing_positive_and_analytic_gradient_mass(self):
        reference = step(low=0, high=1)
        prediction = reference.copy()
        prediction[:, :, 7], prediction[:, :, 8] = 0.25, 0.75
        score = evaluate(reference, prediction)["metrics"]["smoothing"]
        self.assertEqual(score["reference_gradient_sum"], 36)
        self.assertEqual(score["prediction_gradient_sum"], 36)
        self.assertEqual(score["deficit_sum"], 18)
        self.assertEqual(score["value"], 0.5)
        self.assertIs(score["detected"], True)
        self.assertEqual(score["adjacency_element_count"], 3 * (11 * 16 + 12 * 15))

    def test_smoothing_negative_edges_texture_offset_and_contrast_gain(self):
        y, x = np.indices((12, 16))
        texture = rgb(0.5 + 0.125 * (2 * ((x + y) % 2) - 1))
        for reference in (step(), texture):
            for prediction in (
                reference.copy(),
                reference + np.float32(0.125),
                reference * np.float32(2),
            ):
                with self.subTest(mean=float(prediction.mean())):
                    record = evaluate(reference, prediction)["metrics"]["smoothing"]
                    self.assertEqual(record["value"], 0)
                    self.assertIs(record["detected"], False)

    def test_smoothing_fraction_oracle_non_square_channel_patterns(self):
        c, y, x = np.indices((3, 7, 9))
        reference = (((x + 5 * y + c) % 9) / 8).astype("<f4")
        prediction = (((3 * x + y + c) % 17) / 16).astype("<f4")
        score = evaluate(reference, prediction)["metrics"]["smoothing"]
        total, pred_total, deficit, count = scalar_smoothing(reference, prediction)
        self.assertEqual(
            (
                score["reference_gradient_sum"],
                score["prediction_gradient_sum"],
                score["deficit_sum"],
                score["adjacency_element_count"],
            ),
            (total, pred_total, deficit, count),
        )
        self.assertEqual(score["value"], deficit / total)

    def test_tiny_geometry_and_zero_texture_are_unavailable(self):
        for height, width in ((1, 1), (1, 8), (8, 1)):
            with self.subTest(shape=(height, width)):
                flat = np.full((3, height, width), 0.5, dtype="<f4")
                record = evaluate(flat, flat)
                for name in ("checkerboard", "ringing", "smoothing"):
                    self.assertEqual(record["metrics"][name]["status"], "unavailable")
                    self.assertIsNone(record["metrics"][name]["value"])
                self.assertEqual(record["metrics"]["psnr"]["value"], "infinity")

    def test_fp64_arithmetic_extreme_predictions_and_psnr_contract(self):
        reference = step(low=0, high=1)
        prediction = np.full_like(reference, np.finfo(np.float32).max)
        actual = evaluate(reference, prediction)
        expected = measure_psnr(
            reference, prediction, reference_contract=SDR_CONTRACT, prediction_contract=SDR_CONTRACT
        )
        self.assertEqual(actual["metrics"]["psnr"], expected["metrics"]["psnr"])
        self.assertTrue(math.isfinite(actual["metrics"]["psnr"]["mse"]))
        self.assertGreater(actual["metrics"]["ringing"]["max_excess"], 1e38)
        json.dumps(actual, allow_nan=False)

    def test_overshoot_is_retained_and_crop_does_not_hide_validation(self):
        reference = step(low=0, high=1)
        prediction = reference.copy()
        prediction[:, :, 6], prediction[:, :, 9] = -0.125, 1.125
        record = evaluate(reference, prediction)
        self.assertEqual(record["observed_values"]["prediction"]["below_range_count"], 36)
        self.assertEqual(record["observed_values"]["prediction"]["above_range_count"], 36)
        self.assertEqual(record["preprocessing"]["clipping"], "none")
        self.assertEqual(record["metrics"]["psnr"]["mse"], 1 / 512)
        prediction[:, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            evaluate(reference, prediction, crop_border=1)

    def test_contract_shape_dtype_range_and_option_rejections(self):
        reference = step()
        invalid = [
            reference.astype(np.float64),
            reference.astype(">f4"),
            reference[0],
            reference[:2],
            reference[:, :0],
            reference.tolist(),
        ]
        for value in invalid:
            with self.subTest(invalid=type(value).__name__):
                with self.assertRaises((ValueError, TypeError)):
                    evaluate(reference, value)
        with self.assertRaises(TypeError):
            artifacts.evaluate_artifacts(reference, reference)
        for contract in (
            None,
            {},
            replace(SDR_CONTRACT, layout="HWC"),
            replace(SDR_CONTRACT, exposure=2),
            replace(SDR_CONTRACT, color_profile="encoded_srgb"),
        ):
            with self.subTest(contract=str(contract)):
                with self.assertRaises((ValueError, TypeError)):
                    artifacts.evaluate_artifacts(
                        reference,
                        reference,
                        reference_contract=contract,
                        prediction_contract=SDR_CONTRACT,
                    )
        for bad in (True, -1, 6, 0.5):
            with self.subTest(crop=bad):
                with self.assertRaises((ValueError, TypeError)):
                    evaluate(reference, reference, crop_border=bad)
        with self.assertRaises(ValueError):
            evaluate(reference + np.float32(1), reference)
        with self.assertRaises(ValueError):
            evaluate(reference, reference[:, :-1])

    def test_period_rejects_bool_enum_coercion_and_unknown(self):
        class Phase(IntEnum):
            TWO = 2

        reference = step()
        for bad in (True, Phase.TWO, np.int64(2), 2.0, "2", 1, 3, 8):
            with self.subTest(value=str(bad)):
                with self.assertRaises((ValueError, TypeError)):
                    evaluate(reference, reference, phase_period=bad)
                with self.assertRaises((ValueError, TypeError)):
                    mitigate(reference, "median3", phase_period=bad)

    def test_allocation_caps_before_filtering(self):
        for shape in ((3, 513, 1), (3, 257, 256)):
            with (
                self.subTest(shape=shape),
                patch.object(
                    artifacts, "_windows", side_effect=AssertionError("should not filter")
                ),
            ):
                image = np.zeros(shape, dtype="<f4")
                with self.assertRaises(ValueError):
                    evaluate(image, image)
                with self.assertRaises(ValueError):
                    mitigate(image, "median3")


class MitigationTests(unittest.TestCase):
    def test_scalar_filter_oracles_borders_non_square_and_singleton(self):
        for shape in ((3, 1, 1), (3, 2, 7), (3, 5, 4)):
            c, y, x = np.indices(shape)
            image = (((c + 2 * x + 5 * y) % 17) / 16).astype("<f4")
            for method in ("median3", "unsharp3"):
                with self.subTest(shape=shape, method=method):
                    actual, record = mitigate(image, method)
                    np.testing.assert_array_equal(actual, scalar_filter(image, method))
                    self.assertEqual(record["arithmetic_dtype"], "float64")
                    self.assertEqual(record["narrowings"], 1)
                    self.assertIs(record["reference_used"], False)

    def test_phase_balance_exact_positive_two_four_and_genuine_texture_harm(self):
        y, x = np.indices((12, 16))
        for period in (2, 4):
            with self.subTest(period=period):
                image = rgb(0.5 + 0.125 * (2 * ((x // (period // 2) + y // (period // 2)) % 2) - 1))
                output, _ = mitigate(image, "phase_balance", phase_period=period)
                np.testing.assert_array_equal(output, np.full_like(image, 0.5))
                flat = np.full_like(image, 0.5)
                self.assertEqual(evaluate(flat, output)["metrics"]["psnr"]["mse"], 0)
                harm = evaluate(image, output)["metrics"]
                self.assertEqual(harm["psnr"]["mse"], 1 / 64)
                self.assertEqual(harm["smoothing"]["value"], 1)

    def test_phase_balance_independent_rational_oracle_odd_dimensions(self):
        c, y, x = np.indices((3, 7, 9))
        image = ((3 * x + 5 * y + c) % 17 / 16).astype("<f4")
        for period in (2, 4):
            with self.subTest(period=period):
                expected = image.astype(np.float64)
                height, width = 7 // period * period, 9 // period * period
                for channel in range(3):
                    table = [
                        [
                            sum(
                                fraction(image[channel, yy, xx])
                                for yy in range(a, height, period)
                                for xx in range(b, width, period)
                            )
                            / ((height // period) * (width // period))
                            for b in range(period)
                        ]
                        for a in range(period)
                    ]
                    grand = sum(sum(row) for row in table) / period**2
                    for yy in range(7):
                        for xx in range(9):
                            a, b = yy % period, xx % period
                            term = (
                                table[a][b]
                                - sum(table[a]) / period
                                - sum(table[aa][b] for aa in range(period)) / period
                                + grand
                            )
                            expected[channel, yy, xx] = float(
                                fraction(image[channel, yy, xx]) - term
                            )
                output, record = mitigate(image, "phase_balance", phase_period=period)
                np.testing.assert_array_equal(output, expected.astype("<f4"))
                self.assertEqual(record["balanced_shape"], [3, height, width])

    def test_median_removes_ringing_but_erases_clean_thin_line(self):
        reference = step()
        ringing = reference.copy()
        ringing[:, :, 6], ringing[:, :, 9] = 0.125, 0.875
        output, _ = mitigate(ringing, "median3")
        np.testing.assert_array_equal(output, reference)
        thin = np.full_like(reference, 0.25)
        thin[:, :, 8] = 0.75
        output, _ = mitigate(thin, "median3")
        score = evaluate(thin, output)["metrics"]
        self.assertEqual(score["psnr"]["mse"], 1 / 64)
        self.assertEqual(score["smoothing"]["value"], 1)

    def test_unsharp_improves_step_deficit_but_introduces_unclipped_halos(self):
        reference = step(low=0, high=1)
        blurred = reference.copy()
        blurred[:, :, 7], blurred[:, :, 8] = 0.25, 0.75
        output, transform = mitigate(blurred, "unsharp3")
        before, after = (
            evaluate(reference, blurred)["metrics"],
            evaluate(reference, output)["metrics"],
        )
        self.assertEqual(before["smoothing"]["value"], 0.5)
        self.assertEqual(after["smoothing"]["value"], 7 / 16)
        self.assertEqual(after["ringing"]["max_excess"], 1 / 32)
        self.assertEqual(transform["output_observed"]["minimum"], -1 / 32)
        self.assertEqual(transform["output_observed"]["maximum"], 33 / 32)
        self.assertLess(after["psnr"]["mse"], before["psnr"]["mse"])

    def test_mitigations_do_not_mutate_or_alias_inputs(self):
        image = step(low=0, high=1)[:, ::-1, ::-1]
        original = image.copy()
        for method in ("median3", "phase_balance", "unsharp3"):
            with self.subTest(method=method):
                output, _ = mitigate(image, method)
                np.testing.assert_array_equal(image, original)
                self.assertFalse(np.shares_memory(output, image))
                self.assertEqual(output.dtype, np.dtype("<f4"))

    def test_rejects_unknown_method_invalid_input_and_overflow_without_clipping(self):
        image = step()
        for method in ("clip", "median", None, 3):
            with self.subTest(method=method), self.assertRaises(ValueError):
                mitigate(image, method)
        with self.assertRaises(ValueError):
            mitigate(np.zeros((3, 1, 8), dtype="<f4"), "phase_balance")
        with self.assertRaises(TypeError):
            mitigate(image.astype(np.float64), "median3")
        image[:, :, 0] = np.finfo(np.float32).max
        image[:, :, 1] = -np.finfo(np.float32).max
        with self.assertRaises(ArithmeticError):
            mitigate(image, "unsharp3")


class FixedStudyTests(unittest.TestCase):
    def test_fixed_config_matches_file_and_rejects_budget_type_or_case_changes(self):
        path = Path(__file__).resolve().parents[1] / "configs/experiments/artifact_suppression.json"
        self.assertEqual(artifacts.default_study_config(), json.loads(path.read_text()))
        for field, value in (
            ("optimizer_updates", False),
            ("case_count", 9),
            ("max_study_wall_seconds", 11.0),
            ("max_total_metric_evaluations", 20.0),
        ):
            with self.subTest(field=field):
                config = artifacts.default_study_config()
                config["budget"][field] = value
                with self.assertRaises(ValueError):
                    artifacts.run_synthetic_study(config)
        config = artifacts.default_study_config()
        config["cases"].reverse()
        with self.assertRaises(ValueError):
            artifacts.run_synthetic_study(config)

    def test_deadline_stops_before_any_fixture_work(self):
        with (
            patch.object(artifacts.time, "monotonic", side_effect=[0.0, 11.0]),
            patch.object(
                artifacts, "_fixture", side_effect=AssertionError("no fixture should run")
            ),
        ):
            with self.assertRaises(TimeoutError):
                artifacts.run_synthetic_study(artifacts.default_study_config())

    def test_complete_study_retains_every_image_and_discloses_all_harms(self):
        result = artifacts.run_synthetic_study(artifacts.default_study_config())
        self.assertEqual(
            (
                result["completed_cases"],
                result["actual_metric_evaluations"],
                result["actual_optimizer_updates"],
            ),
            (10, 20, 0),
        )
        self.assertLess(result["wall_seconds"], 10)
        self.assertLess(len(json.dumps(result).encode()), 1048576)
        json.dumps(result, allow_nan=False)
        losses, improvements = [], []
        for row in result["rows"]:
            name = row["case"]["id"]
            images = {}
            for role, saved in row["images"].items():
                with self.subTest(case=name, image=role):
                    raw = base64.b64decode(saved["data_base64"], validate=True)
                    header = json.dumps(
                        {"dtype": saved["dtype"], "shape": saved["shape"]},
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode()
                    self.assertEqual(
                        hashlib.sha256(header + b"\n" + raw).hexdigest(), saved["content_sha256"]
                    )
                    self.assertEqual(len(raw), saved["byte_count"])
                    images[role] = np.frombuffer(raw, dtype=saved["dtype"]).reshape(saved["shape"])
            for role, measurement in (
                ("original_prediction", "before"),
                ("modified_prediction", "after"),
            ):
                with self.subTest(case=name, metric=measurement):
                    r, p = images["reference"].flat, images[role].flat
                    exact_mse = (
                        sum((fraction(a) - fraction(b)) ** 2 for a, b in zip(r, p))
                        / images[role].size
                    )
                    self.assertEqual(float(exact_mse), row[measurement]["metrics"]["psnr"]["mse"])
            if row["distortion_change"]["mse_increased"]:
                losses.append(name)
            if row["distortion_change"]["mse_after_minus_before"] < 0:
                improvements.append(name)
            self.assertEqual(row["source_provenance"]["license"], "Apache-2.0")
        self.assertEqual(
            losses,
            [
                "clean_thin_line",
                "genuine_checkerboard2",
                "genuine_checkerboard4",
                "clean_step_unsharp",
            ],
        )
        self.assertEqual(
            improvements,
            ["ringing_step", "checkerboard2_error", "checkerboard4_error", "blurred_step"],
        )
        restored = next(row for row in result["rows"] if row["case"]["id"] == "blurred_step")
        self.assertEqual(
            restored["after"]["observed_values"]["prediction"]["below_range_count"], 36
        )

    def test_cli_refuses_existing_receipt_before_any_study(self):
        with tempfile.TemporaryDirectory(prefix="repixel-a047-test-") as directory:
            path = Path(directory) / "existing.json"
            path.write_text("previous observations\n")
            with (
                patch("sys.argv", ["artifacts", "--study", "not-read.json", "--output", str(path)]),
                patch.object(
                    artifacts, "run_synthetic_study", side_effect=AssertionError("must not run")
                ),
            ):
                with self.assertRaises(SystemExit) as caught:
                    artifacts.main()
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(path.read_text(), "previous observations\n")


if __name__ == "__main__":
    unittest.main()
