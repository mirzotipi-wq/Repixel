"""Original analytic and independent high-precision spatial metric fixtures."""

from dataclasses import FrozenInstanceError, replace
from decimal import Decimal, localcontext
import json
import math
import subprocess
import sys
import unittest

import numpy as np

from repixel.evaluation.spatial_metrics import (
    COLOR_PROFILE,
    ImageContract,
    PROTOCOL_ID,
    PSNR_PROTOCOL,
    SDR_CONTRACT,
    SSIM_PROTOCOL,
    evaluate_spatial,
    measure_psnr,
    measure_ssim,
)


def measure(function, reference, prediction, **kwargs):
    return function(
        reference,
        prediction,
        reference_contract=SDR_CONTRACT,
        prediction_contract=SDR_CONTRACT,
        **kwargs,
    )


def original_pattern():
    """All entries are exactly representable binary fractions; no external data."""
    channel, y, x = np.indices((3, 13, 15))
    reference = ((3 * x + 5 * y + 7 * channel) % 33).astype(np.float32) / 32
    prediction = np.roll(reference, 1, axis=2) * np.float32(0.75) + np.float32(0.125)
    return reference, prediction


def decimal_ssim_reference(reference, prediction):
    """Independent 60-digit, scalar, uncentered-moment oracle for tiny fixtures.

    This does not import production weights, statistics, window traversal or
    reduction helpers. Decimal exponential and exact stored FP32 values make
    this a reference calculation rather than a second NumPy filter path.
    """
    with localcontext() as context:
        context.prec = 60
        weights = [
            (-Decimal(y * y + x * x) / Decimal("4.5")).exp()
            for y in range(-5, 6)
            for x in range(-5, 6)
        ]
        normalization = sum(weights)
        weights = [weight / normalization for weight in weights]
        c1, c2 = Decimal("0.0001"), Decimal("0.0009")
        channels = []
        for channel in range(3):
            scores = []
            for row in range(reference.shape[1] - 10):
                for column in range(reference.shape[2] - 10):
                    left = [
                        Decimal.from_float(float(reference[channel, row + y, column + x]))
                        for y in range(11)
                        for x in range(11)
                    ]
                    right = [
                        Decimal.from_float(float(prediction[channel, row + y, column + x]))
                        for y in range(11)
                        for x in range(11)
                    ]
                    mx = sum(w * x for w, x in zip(weights, left))
                    my = sum(w * y for w, y in zip(weights, right))
                    vx = sum(w * x * x for w, x in zip(weights, left)) - mx * mx
                    vy = sum(w * y * y for w, y in zip(weights, right)) - my * my
                    covariance = sum(w * x * y for w, x, y in zip(weights, left, right)) - mx * my
                    scores.append(
                        (2 * mx * my + c1)
                        * (2 * covariance + c2)
                        / ((mx * mx + my * my + c1) * (vx + vy + c2))
                    )
            channels.append(sum(scores) / len(scores))
        return float(sum(channels) / 3), [float(value) for value in channels]


class PSNRTests(unittest.TestCase):
    def test_identity_is_labeled_infinity_and_strict_json(self):
        reference, _ = original_pattern()
        result = measure(measure_psnr, reference, reference.copy())
        metric = result["metrics"]["psnr"]
        self.assertEqual(metric["value"], "infinity")
        self.assertEqual(metric["status"], "infinite")
        self.assertEqual(metric["reason"], "zero_mse")
        self.assertEqual(metric["mse"], 0.0)
        self.assertEqual(metric["squared_error_sum"], 0.0)
        self.assertEqual(metric["element_count"], 3 * 13 * 15)
        self.assertEqual(metric["protocol"], PSNR_PROTOCOL)
        self.assertEqual(result, json.loads(json.dumps(result, allow_nan=False)))

    def test_known_constant_error_and_one_impulse(self):
        reference = np.zeros((3, 2, 5), dtype=np.float32)
        prediction = np.full_like(reference, 0.25)
        metric = measure(measure_psnr, reference, prediction)["metrics"]["psnr"]
        self.assertEqual(metric["mse"], 1 / 16)
        self.assertAlmostEqual(metric["value"], 12.041199826559248, places=13)
        prediction.fill(0)
        prediction[1, 1, 4] = 1
        metric = measure(measure_psnr, reference, prediction)["metrics"]["psnr"]
        self.assertEqual(metric["mse"], 1 / 30)
        self.assertAlmostEqual(metric["value"], 14.771212547196624, places=13)

    def test_rgb_pooling_precedes_logarithm(self):
        reference = np.zeros((3, 1, 1), dtype=np.float32)
        prediction = np.array([0.25, 0.5, 1], dtype=np.float32).reshape(3, 1, 1)
        metric = measure(measure_psnr, reference, prediction)["metrics"]["psnr"]
        self.assertEqual(metric["mse"], 7 / 16)
        self.assertAlmostEqual(metric["value"], -10 * math.log10(7 / 16), places=14)
        channel_log_average = (12.041199826559248 + 6.020599913279624 + 0) / 3
        self.assertGreater(abs(metric["value"] - channel_log_average), 2)

    def test_unclipped_overshoot_is_measured_and_negative_db_is_valid(self):
        reference = np.full((3, 1, 1), 0.5, dtype=np.float32)
        prediction = np.array([-0.5, 1.5, 2], dtype=np.float32).reshape(3, 1, 1)
        result = measure(measure_psnr, reference, prediction)
        metric = result["metrics"]["psnr"]
        self.assertEqual(metric["mse"], 17 / 12)
        self.assertLess(metric["value"], 0)
        self.assertEqual(metric["status"], "ok")
        self.assertEqual(
            result["observed_values"]["prediction"],
            {
                "minimum": -0.5,
                "maximum": 2.0,
                "below_range_count": 1,
                "above_range_count": 2,
                "element_count": 3,
            },
        )
        self.assertEqual(result["preprocessing"]["clipping"], "none")

    def test_cast_precedes_subtraction_squaring_and_reduction(self):
        reference = np.zeros((3, 2, 2), dtype=np.float32)
        prediction = np.full_like(reference, 2**-14)
        prediction[0, 0, 0] = 1
        metric = measure(measure_psnr, reference, prediction)["metrics"]["psnr"]
        self.assertEqual(metric["squared_error_sum"], 1 + 11 * 2**-28)
        self.assertEqual(metric["mse"], (1 + 11 * 2**-28) / 12)
        self.assertNotEqual(metric["squared_error_sum"], float(np.square(prediction).sum()))

    def test_smallest_and_largest_finite_float32_predictions(self):
        reference = np.zeros((3, 1, 1), dtype=np.float32)
        for value in (np.float32(2**-149), np.finfo(np.float32).max):
            with self.subTest(value=value), np.errstate(all="raise"):
                prediction = np.full_like(reference, value)
                result = measure(measure_psnr, reference, prediction)
                metric = result["metrics"]["psnr"]
                self.assertEqual(metric["status"], "ok")
                self.assertEqual(metric["mse"], float(value) ** 2)
                self.assertTrue(math.isfinite(metric["value"]))
                json.dumps(result, allow_nan=False)

    def test_crop_changes_denominator_and_preserves_original_excursions(self):
        reference = np.zeros((3, 5, 7), dtype=np.float32)
        prediction = reference.copy()
        prediction[:, 0, :] = 2
        full = measure(measure_psnr, reference, prediction)
        cropped = measure(measure_psnr, reference, prediction, crop_border=np.int64(1))
        self.assertEqual(full["metrics"]["psnr"]["mse"], 4 / 5)
        self.assertEqual(cropped["metrics"]["psnr"]["value"], "infinity")
        self.assertEqual(cropped["metrics"]["psnr"]["element_count"], 3 * 3 * 5)
        self.assertEqual(cropped["preprocessing"]["input_shape"], [3, 5, 7])
        self.assertEqual(cropped["preprocessing"]["evaluated_shape"], [3, 3, 5])
        self.assertEqual(cropped["observed_values"]["prediction"]["above_range_count"], 21)
        self.assertEqual(cropped["observed_values"]["evaluated_prediction"]["above_range_count"], 0)


class SSIMTests(unittest.TestCase):
    def test_random_identity_is_exact_without_clamping(self):
        # Coordinator-found regression: consistent multiplication order is
        # required for covariance and variance to be bit-identical at identity.
        reference = np.random.default_rng(24).random((3, 11, 11), dtype=np.float32)
        metric = measure(measure_ssim, reference, reference)["metrics"]["ssim"]
        self.assertEqual(metric["value"], 1.0)
        self.assertEqual(metric["per_channel"], [1.0, 1.0, 1.0])

    def test_identity_and_valid_window_counts(self):
        for height, width in ((11, 11), (13, 15), (257, 11)):
            with self.subTest(shape=(height, width)):
                reference = np.linspace(0, 1, 3 * height * width, dtype=np.float32).reshape(
                    3, height, width
                )
                result = measure(measure_ssim, reference, reference)
                metric = result["metrics"]["ssim"]
                self.assertEqual(metric["value"], 1.0)
                self.assertEqual(metric["per_channel"], [1.0, 1.0, 1.0])
                self.assertEqual(metric["windows_per_channel"], (height - 10) * (width - 10))
                self.assertEqual(metric["map_shape_per_channel"], [height - 10, width - 10])
                self.assertFalse(metric["automatic_downsampling"])
                self.assertEqual(metric["protocol"], SSIM_PROTOCOL)

    def test_constant_black_and_white_have_analytic_luminance_score(self):
        reference = np.zeros((3, 11, 11), dtype=np.float32)
        prediction = np.ones_like(reference)
        metric = measure(measure_ssim, reference, prediction)["metrics"]["ssim"]
        self.assertAlmostEqual(metric["value"], 1 / 10001, places=16)
        self.assertEqual(metric["status"], "ok")

    def test_equal_channel_mean_does_not_convert_to_grayscale(self):
        reference = np.empty((3, 11, 12), dtype=np.float32)
        prediction = reference.copy()
        reference[:] = np.array([0, 0.25, 0.5], dtype=np.float32)[:, None, None]
        prediction[:] = np.array([0, 0.5, 1], dtype=np.float32)[:, None, None]
        metric = measure(measure_ssim, reference, prediction)["metrics"]["ssim"]
        expected = [1, (0.25 + 0.0001) / (0.3125 + 0.0001), (1 + 0.0001) / (1.25 + 0.0001)]
        np.testing.assert_allclose(metric["per_channel"], expected, rtol=0, atol=2e-15)
        self.assertAlmostEqual(metric["value"], sum(expected) / 3, places=14)

    def test_nontrivial_original_pattern_matches_independent_decimal_reference(self):
        reference, prediction = original_pattern()
        expected, channels = decimal_ssim_reference(reference, prediction)
        # Frozen outputs of the independently evaluated 60-digit scalar oracle.
        self.assertEqual(expected, 0.48403110015950773)
        self.assertEqual(channels, [0.5256368857844822, 0.4805765058834933, 0.4458799088105477])
        metric = measure(measure_ssim, reference, prediction)["metrics"]["ssim"]
        self.assertAlmostEqual(metric["value"], expected, places=14)
        np.testing.assert_allclose(metric["per_channel"], channels, rtol=0, atol=2e-14)
        reverse = measure(measure_ssim, prediction, reference)["metrics"]["ssim"]
        self.assertAlmostEqual(reverse["value"], expected, places=14)

    def test_center_and_corner_impulses_verify_gaussian_weighting_and_valid_border(self):
        reference = np.zeros((3, 11, 11), dtype=np.float32)
        values = []
        for y, x, golden in ((5, 5, 0.0002643743162066148), (0, 0, 0.998826296357299)):
            with self.subTest(impulse=(y, x)):
                prediction = reference.copy()
                prediction[:, y, x] = 1
                expected, _ = decimal_ssim_reference(reference, prediction)
                self.assertEqual(expected, golden)
                metric = measure(measure_ssim, reference, prediction)["metrics"]["ssim"]
                self.assertAlmostEqual(metric["value"], expected, places=14)
                self.assertEqual(metric["windows_per_channel"], 1)
                values.append(metric["value"])
        self.assertGreater(values[1], values[0])

    def test_negative_ssim_is_preserved_for_inverse_checkerboards(self):
        y, x = np.indices((11, 11))
        reference = np.broadcast_to(((y + x) % 2).astype(np.float32), (3, 11, 11)).copy()
        prediction = 1 - reference
        expected, _ = decimal_ssim_reference(reference, prediction)
        self.assertEqual(expected, -0.9964064683569568)
        metric = measure(measure_ssim, reference, prediction)["metrics"]["ssim"]
        self.assertLess(metric["value"], -0.99)
        self.assertAlmostEqual(metric["value"], expected, places=14)

    def test_extreme_unclipped_constants_keep_zero_variance(self):
        reference = np.full((3, 11, 11), 0.25, dtype=np.float32)
        for value in (2, -2, np.finfo(np.float32).max, -np.finfo(np.float32).max):
            with self.subTest(value=value), np.errstate(all="raise"):
                prediction = np.full_like(reference, value)
                result = measure(measure_ssim, reference, prediction)
                actual = result["metrics"]["ssim"]["value"]
                value = float(prediction[0, 0, 0])
                expected = (0.5 * value + 0.0001) / (0.0625 + value**2 + 0.0001)
                self.assertAlmostEqual(actual / expected, 1.0, places=14)
                json.dumps(result, allow_nan=False)

    def test_nearly_constant_high_prediction_matches_decimal_population_moments(self):
        reference = np.full((3, 11, 11), 0.5, dtype=np.float32)
        prediction = np.full_like(reference, 2**30)
        prediction[:, 5, 5] += np.float32(2**7)
        expected, _ = decimal_ssim_reference(reference, prediction)
        actual = measure(measure_ssim, reference, prediction)["metrics"]["ssim"]["value"]
        self.assertAlmostEqual(actual / expected, 1.0, places=13)

    def test_tiny_images_are_unavailable_without_changing_window(self):
        for shape, border in (((3, 1, 1), 0), ((3, 10, 12), 0), ((3, 12, 10), 0), ((3, 12, 12), 1)):
            with self.subTest(shape=shape, border=border):
                reference = np.zeros(shape, dtype=np.float32)
                result = measure(evaluate_spatial, reference, reference, crop_border=border)
                metric = result["metrics"]["ssim"]
                self.assertIsNone(metric["value"])
                self.assertEqual(metric["status"], "unavailable")
                self.assertEqual(metric["reason"], "retained_image_smaller_than_11x11")
                self.assertEqual(metric["window"]["shape"], [11, 11])
                self.assertEqual(metric["windows_per_channel"], 0)
                self.assertEqual(result["metrics"]["psnr"]["value"], "infinity")
                json.dumps(result, allow_nan=False)

    def test_explicit_crop_changes_ssim_extent(self):
        reference = np.zeros((3, 13, 13), dtype=np.float32)
        prediction = reference.copy()
        prediction[:, 0, :] = 1
        full = measure(measure_ssim, reference, prediction)
        cropped = measure(measure_ssim, reference, prediction, crop_border=1)
        self.assertLess(full["metrics"]["ssim"]["value"], 1.0)
        self.assertEqual(cropped["metrics"]["ssim"]["value"], 1.0)
        self.assertEqual(cropped["metrics"]["ssim"]["map_shape_per_channel"], [1, 1])


class SpatialContractTests(unittest.TestCase):
    def setUp(self):
        self.reference = np.zeros((3, 13, 15), dtype=np.float32)

    def test_explicit_contracts_are_required_and_immutable(self):
        for function in (measure_psnr, measure_ssim, evaluate_spatial):
            with self.subTest(function=function.__name__), self.assertRaises(TypeError):
                function(self.reference, self.reference)
        with self.assertRaises(FrozenInstanceError):
            SDR_CONTRACT.layout = "HWC"
        self.assertEqual(SDR_CONTRACT, ImageContract())

    def test_unknown_or_mismatched_domains_and_ranges_are_rejected(self):
        for field, value in (
            ("protocol_id", "other"),
            ("color_profile", "encoded_srgb"),
            ("color_profile", None),
            ("layout", "HWC"),
            ("channel_order", "BGR"),
            ("data_range", (0, 255)),
            ("data_range", (-0.5, 0.5)),
            ("data_range", (0, float("nan"))),
            ("data_range", (0, float("inf"))),
            ("data_range", (0, 10**400)),
            ("exposure", 2),
            ("exposure", float("nan")),
        ):
            for name in ("reference_contract", "prediction_contract"):
                with self.subTest(field=field, value=value, name=name):
                    contracts = {
                        "reference_contract": SDR_CONTRACT,
                        "prediction_contract": SDR_CONTRACT,
                    }
                    contracts[name] = replace(SDR_CONTRACT, **{field: value})
                    with self.assertRaises(ValueError):
                        evaluate_spatial(self.reference, self.reference, **contracts)

    def test_contract_type_errors_are_not_coerced(self):
        for contract in (
            None,
            {},
            "linear_srgb_d65_sdr_v1",
            replace(SDR_CONTRACT, data_range=[0, 1]),
            replace(SDR_CONTRACT, data_range=(0,)),
            replace(SDR_CONTRACT, data_range=(False, True)),
            replace(SDR_CONTRACT, data_range=(0, "1")),
            replace(SDR_CONTRACT, exposure=True),
        ):
            with self.subTest(contract=contract), self.assertRaises(TypeError):
                measure_psnr(
                    self.reference,
                    self.reference,
                    reference_contract=SDR_CONTRACT,
                    prediction_contract=contract,
                )

    def test_non_array_subclasses_and_dtypes_are_rejected(self):
        bad = [self.reference.tolist(), np.ma.array(self.reference)]
        bad.extend(
            self.reference.astype(dtype)
            for dtype in (np.float16, np.float64, np.uint8, bool, np.complex64, object, ">f4")
        )
        for image in bad:
            for left, right in ((image, self.reference), (self.reference, image)):
                with (
                    self.subTest(dtype=getattr(image, "dtype", None)),
                    self.assertRaises(TypeError),
                ):
                    measure(evaluate_spatial, left, right)

    def test_shape_layout_empty_and_broadcast_cases_are_rejected(self):
        for shape in (
            (13, 15, 3),
            (1, 3, 13, 15),
            (1, 13, 15),
            (4, 13, 15),
            (3, 0, 15),
            (3, 13, 0),
            (3, 1, 15),
        ):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                measure(evaluate_spatial, self.reference, np.zeros(shape, dtype=np.float32))

    def test_nonfinite_inputs_are_rejected_even_when_cropped_out(self):
        for value in (float("nan"), float("inf"), -float("inf")):
            image = self.reference.copy()
            image[0, 0, 0] = value
            for left, right in ((image, self.reference), (self.reference, image)):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    measure(evaluate_spatial, left, right, crop_border=1)

    def test_reference_range_is_checked_before_crop(self):
        for value in (-np.float32(2**-149), np.float32(1 + 2**-23)):
            reference = self.reference.copy()
            reference[1, 0, 0] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                measure(evaluate_spatial, reference, self.reference, crop_border=1)

    def test_invalid_crop_types_values_and_ssim_switch(self):
        for border in (True, np.bool_(False), 1.0, "1", (1, 1)):
            with self.subTest(border=border), self.assertRaises(TypeError):
                measure(evaluate_spatial, self.reference, self.reference, crop_border=border)
        for border in (-1, 7, 100):
            with self.subTest(border=border), self.assertRaises(ValueError):
                measure(evaluate_spatial, self.reference, self.reference, crop_border=border)
        for include_ssim in (None, 1, np.bool_(True)):
            with self.subTest(include_ssim=include_ssim), self.assertRaises(TypeError):
                measure(evaluate_spatial, self.reference, self.reference, include_ssim=include_ssim)

    def test_records_preserve_contract_precision_preprocessing_and_exclusion(self):
        result = measure(evaluate_spatial, self.reference, self.reference, include_ssim=False)
        self.assertEqual(result["contracts"]["reference"], result["contracts"]["prediction"])
        self.assertEqual(result["contracts"]["reference"]["protocol_id"], PROTOCOL_ID)
        self.assertEqual(result["contracts"]["reference"]["color_profile"], COLOR_PROFILE)
        self.assertEqual(result["contracts"]["reference"]["data_range"], [0.0, 1.0])
        self.assertEqual(result["contracts"]["reference"]["exposure"], 1.0)
        preprocessing = result["preprocessing"]
        self.assertEqual(preprocessing["crop_border"], 0)
        self.assertEqual(preprocessing["accumulation_dtype"], "float64")
        for key in ("clipping", "color_conversion", "resampling", "quantization"):
            self.assertEqual(preprocessing[key], "none")
        self.assertIsNone(result["metrics"]["ssim"]["value"])
        self.assertEqual(result["metrics"]["ssim"]["status"], "not_requested")
        self.assertEqual(result["metrics"]["ssim"]["reason"], "include_ssim_false")
        self.assertEqual(result, json.loads(json.dumps(result, allow_nan=False)))
        result["contracts"]["reference"]["data_range"][1] = 255
        next_result = measure(measure_psnr, self.reference, self.reference)
        self.assertEqual(next_result["contracts"]["reference"]["data_range"], [0.0, 1.0])

    def test_strided_readonly_inputs_are_unchanged_and_match_contiguous_inputs(self):
        reference, prediction = original_pattern()
        reference = reference[:, ::-1, ::-1]
        prediction = prediction[:, ::-1, ::-1]
        reference.setflags(write=False)
        prediction.setflags(write=False)
        before = (reference.tobytes(), prediction.tobytes())
        result = measure(evaluate_spatial, reference, prediction)
        contiguous = measure(evaluate_spatial, reference.copy(), prediction.copy())
        self.assertEqual(result, contiguous)
        self.assertEqual(before, (reference.tobytes(), prediction.tobytes()))
        self.assertFalse(reference.flags.writeable)
        self.assertFalse(prediction.flags.writeable)

    def test_combined_and_individual_measurements_agree(self):
        reference, prediction = original_pattern()
        combined = measure(evaluate_spatial, reference, prediction, crop_border=1)
        for name, function in (("psnr", measure_psnr), ("ssim", measure_ssim)):
            individual = measure(function, reference, prediction, crop_border=1)
            self.assertEqual(combined["metrics"][name], individual["metrics"][name])
            self.assertEqual(combined["preprocessing"], individual["preprocessing"])

    def test_numpy_metrics_do_not_import_torch(self):
        command = [
            sys.executable,
            "-c",
            (
                "import sys; import numpy as np; "
                "from repixel.evaluation.spatial_metrics import evaluate_spatial, SDR_CONTRACT; "
                "x=np.zeros((3,11,11), dtype=np.float32); "
                "evaluate_spatial(x,x,reference_contract=SDR_CONTRACT,prediction_contract=SDR_CONTRACT); "
                "assert 'torch' not in sys.modules"
            ),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
