"""Independent analytic checks for original edge objectives and diagnostics.

No experiment training is hidden in this test suite. The separately invoked
frozen diagnostic records all 96 updates, source images and final outputs.
"""

import base64
import builtins
from dataclasses import replace
import importlib.util
import json
import math
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

import numpy as np

from repixel.evaluation.spatial_metrics import SDR_CONTRACT


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "a046_evaluation", ROOT / "evaluation/edge_preservation.py"
)
evaluation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evaluation)
TORCH_AVAILABLE = importlib.util.find_spec("torch") is not None
if TORCH_AVAILABLE:
    import torch

    from repixel.training.losses.edge import EdgeLoss, edge_loss, sobel_gradients


def rgb(grid):
    return np.repeat(np.asarray(grid, dtype="<f4")[None], 3, axis=0)


def measure(reference, prediction):
    return evaluation.evaluate_edges(
        reference,
        prediction,
        reference_contract=SDR_CONTRACT,
        prediction_contract=SDR_CONTRACT,
    )


class EvaluatorTests(unittest.TestCase):
    def test_ramp_magnitudes_and_border_half_response(self):
        y, x = np.indices((5, 7))
        image = rgb((x + 2 * y) / 32)
        expected_x = np.full((3, 5, 7), 1 / 32)
        expected_x[:, :, [0, -1]] = 1 / 64
        expected_y = np.full((3, 5, 7), 1 / 16)
        expected_y[:, [0, -1], :] = 1 / 32
        dx, dy = evaluation._gradients(image)
        np.testing.assert_array_equal(dx, expected_x)
        np.testing.assert_array_equal(dy, expected_y)
        record = measure(image, np.zeros_like(image))
        self.assertEqual(record["metrics"]["direction_error"], 1)
        self.assertEqual(record["metrics"]["missing_edge_fraction"], 1)
        self.assertEqual(record["metrics"]["strength_ratio"], 0)
        expected_magnitude = np.sqrt(expected_x**2 + expected_y**2).mean()
        self.assertAlmostEqual(record["metrics"]["magnitude_mae"], expected_magnitude)
        self.assertEqual(
            record["metrics"]["component_mse"], (expected_x**2 + expected_y**2).mean() / 2
        )

    def test_step_signed_direction_and_missing_edges(self):
        reference = rgb(np.tile([0, 0, 0, 1, 1, 1], (5, 1)))
        reversed_step = 1 - reference
        record = measure(reference, reversed_step)
        self.assertEqual(record["metrics"]["component_mse"], 1 / 6)
        self.assertEqual(record["metrics"]["magnitude_mae"], 0)
        self.assertEqual(record["metrics"]["direction_error"], 2)
        self.assertEqual(record["metrics"]["strength_ratio"], 1)
        self.assertEqual(record["metrics"]["reference_edge_sites"], 30)
        self.assertEqual(record["metrics"]["missing_edge_fraction"], 0)

    def test_impulse_has_hand_calculated_direction_and_magnitude(self):
        impulse = np.zeros((5, 5), dtype=np.float32)
        impulse[2, 2] = 1
        dx_expected = np.zeros((5, 5))
        dx_expected[1:4, 1:4] = [[1 / 8, 0, -1 / 8], [1 / 4, 0, -1 / 4], [1 / 8, 0, -1 / 8]]
        dy_expected = dx_expected.T
        dx, dy = evaluation._gradients(rgb(impulse))
        for channel in range(3):
            np.testing.assert_array_equal(dx[channel], dx_expected)
            np.testing.assert_array_equal(dy[channel], dy_expected)
        record = measure(rgb(impulse), np.zeros((3, 5, 5), dtype=np.float32))
        self.assertAlmostEqual(record["metrics"]["magnitude_mae"], (1 + math.sqrt(0.5)) / 25)
        self.assertEqual(record["metrics"]["component_mse"], 3 / 400)

    def test_corner_impulse_uses_replication_not_zero_padding(self):
        impulse = np.zeros((4, 4), dtype=np.float32)
        impulse[0, 0] = 1
        dx_expected = np.zeros((4, 4))
        dx_expected[:2, :2] = [[-3 / 8, -3 / 8], [-1 / 8, -1 / 8]]
        dx, dy = evaluation._gradients(rgb(impulse))
        np.testing.assert_array_equal(dx[0], dx_expected)
        np.testing.assert_array_equal(dy[0], dx_expected.T)
        self.assertEqual(dx[0, 0, 0], -3 / 8)
        self.assertEqual(dy[0, 0, 0], -3 / 8)

    def test_rotation_is_equivariant_including_nonsquare_borders(self):
        image = rgb([[0, 1 / 4, 0, 1, 1 / 2], [1, 0, 1 / 4, 0, 0], [0, 0, 1, 1 / 2, 0]])
        dx, dy = evaluation._gradients(image)
        rot_dx, rot_dy = evaluation._gradients(np.rot90(image, axes=(1, 2)))
        np.testing.assert_array_equal(rot_dx, np.rot90(dy, axes=(1, 2)))
        np.testing.assert_array_equal(rot_dy, -np.rot90(dx, axes=(1, 2)))
        self.assertEqual(
            measure(image, 1 - image)["metrics"],
            measure(np.rot90(image, axes=(1, 2)), np.rot90(1 - image, axes=(1, 2)))["metrics"],
        )

    def test_flat_edges_are_explicitly_undefined_for_direction(self):
        reference = np.zeros((3, 2, 4), dtype=np.float32)
        prediction = np.full_like(reference, 0.25)
        record = measure(reference, prediction)
        self.assertIsNone(record["metrics"]["direction_error"])
        self.assertIsNone(record["metrics"]["strength_ratio"])
        self.assertIsNone(record["metrics"]["missing_edge_fraction"])
        self.assertEqual(record["metrics"]["direction_status"], "unavailable_no_reference_edges")
        self.assertEqual(record["metrics"]["component_mse"], 0)
        self.assertEqual(record["metrics"]["mse"], 1 / 16)
        self.assertEqual(record["artifact_costs"]["false_edge_magnitude"], 0)
        json.dumps(record, allow_nan=False)

    def test_overshoot_and_high_frequency_costs_are_not_clipped(self):
        reference = np.full((3, 4, 4), 0.5, dtype=np.float32)
        y, x = np.indices((4, 4))
        prediction = rgb(np.where((x + y) % 2, 1.25, -0.25))
        record = measure(reference, prediction)
        self.assertEqual(record["metrics"]["mse"], 0.5625)
        self.assertEqual(record["artifact_costs"]["out_of_range_fraction"], 1)
        self.assertEqual(record["artifact_costs"]["excursion_mean"], 0.25)
        self.assertEqual(record["artifact_costs"]["excursion_max"], 0.25)
        self.assertEqual(record["artifact_costs"]["residual_neighbor_variation"], 1.5)
        self.assertGreater(record["artifact_costs"]["false_edge_magnitude"], 0)

    def test_singleton_axes_no_neighbors_and_strict_json(self):
        for height, width in ((1, 1), (1, 4), (4, 1)):
            with self.subTest(shape=(height, width)):
                image = np.zeros((3, height, width), dtype=np.float32)
                record = measure(image, image)
                self.assertEqual(record["metrics"]["component_mse"], 0)
                self.assertEqual(record["artifact_costs"]["residual_neighbor_variation"], 0)
                json.dumps(record, allow_nan=False)
        self.assertEqual(
            measure(image[:, :1, :1], image[:, :1, :1])["artifact_costs"]["neighbor_pairs"], 0
        )

    def test_all_finite_float32_predictions_are_measured_in_float64(self):
        reference = np.zeros((3, 2, 3), dtype=np.float32)
        prediction = np.full_like(reference, np.finfo(np.float32).max)
        prediction[:, :, 0] *= -1
        record = measure(reference, prediction)
        self.assertTrue(math.isfinite(record["metrics"]["mse"]))
        self.assertTrue(math.isfinite(record["metrics"]["component_mse"]))
        self.assertGreater(record["metrics"]["component_mse"], 1e75)
        json.dumps(record, allow_nan=False)

    def test_dtype_shape_finiteness_range_and_contract_are_strict(self):
        image = np.zeros((3, 3, 4), dtype=np.float32)
        bad_predictions = [
            image.astype(np.float64),
            image.astype(np.int32),
            image.tolist(),
            image[0],
            image[:2],
            image[:, :0],
            image[:, :2],
        ]
        for bad in bad_predictions:
            with self.subTest(kind=type(bad), shape=getattr(bad, "shape", None)):
                with self.assertRaises((TypeError, ValueError)):
                    measure(image, bad)
        for value in (math.nan, math.inf, -math.inf):
            bad = image.copy()
            bad[:, 0, 0] = value
            with self.subTest(nonfinite=value):
                with self.assertRaises(ValueError):
                    measure(image, bad)
                with self.assertRaises(ValueError):
                    measure(bad, image)
        for value in (-0.01, 1.01):
            bad = image.copy()
            bad[:, -1, -1] = value
            with self.assertRaises(ValueError):
                measure(bad, image)
        with self.assertRaises(ValueError):
            evaluation.evaluate_edges(
                image,
                image,
                reference_contract=replace(SDR_CONTRACT, color_profile="sRGB"),
                prediction_contract=SDR_CONTRACT,
            )

    def test_frozen_plan_split_identities_and_retention(self):
        plan = evaluation.default_protocol()
        self.assertEqual(plan["total_updates"], 96)
        self.assertEqual(plan["updates_per_objective"], 48)
        self.assertEqual(plan["max_wall_seconds"], 30)
        fixtures = evaluation.make_fixtures()
        self.assertEqual([f["id"] for f in fixtures], plan["train_ids"] + plan["heldout_ids"])
        self.assertEqual(
            len({evaluation.array_identity(f["reference"])["sha256"] for f in fixtures}), 8
        )
        self.assertEqual({f["reference"].shape for f in fixtures}, {(3, 12, 12)})
        # Independent corner-box oracle: replicated corner impulse contributes
        # four of nine taps, with one final FP32 narrowing.
        corner = np.zeros((3, 3, 3), dtype=np.float32)
        corner[:, 0, 0] = 1
        self.assertEqual(evaluation._box3(corner)[0, 0, 0], 4 / 9)
        for fixture in fixtures:
            retained = evaluation._stored_array(fixture["reference"])
            decoded = zlib.decompress(base64.b64decode(retained["payload"]))
            self.assertEqual(decoded, fixture["reference"].tobytes())
        plan["updates_per_objective"] = 100
        self.assertEqual(evaluation.default_protocol()["updates_per_objective"], 48)

    def test_cli_refuses_to_overwrite_an_existing_trial(self):
        with tempfile.TemporaryDirectory(prefix="a046-existing-") as directory:
            path = Path(directory) / "receipt.json"
            path.write_text("original evidence")
            process = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "evaluation/edge_preservation.py"),
                    "--experiment",
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertNotEqual(process.returncode, 0)
            self.assertIn("FileExistsError", process.stderr)
            self.assertEqual(path.read_text(), "original evidence")


class OptionalDependencyTests(unittest.TestCase):
    def test_missing_torch_actionable_and_broken_install_not_hidden(self):
        original = builtins.__import__
        for missing in ("torch", "missing_internal_dependency"):

            def without_torch(name, *args, **kwargs):
                if name == "torch":
                    raise ModuleNotFoundError("missing", name=missing)
                return original(name, *args, **kwargs)

            with (
                self.subTest(missing=missing),
                patch("builtins.__import__", side_effect=without_torch),
            ):
                if missing == "torch":
                    with self.assertRaisesRegex(ImportError, r"optional PyTorch.*repixel\[train\]"):
                        runpy.run_path(str(ROOT / "src/repixel/training/losses/edge.py"))
                else:
                    with self.assertRaises(ModuleNotFoundError) as caught:
                        runpy.run_path(str(ROOT / "src/repixel/training/losses/edge.py"))
                    self.assertEqual(caught.exception.name, missing)


@unittest.skipUnless(TORCH_AVAILABLE, "optional CPU PyTorch unavailable")
class EdgeLossTests(unittest.TestCase):
    def test_hand_computed_ramp_step_and_impulse_match_torch(self):
        ramp = rgb(np.tile(np.arange(5) / 8, (3, 1)))
        impulse = np.zeros((3, 5, 5), dtype=np.float32)
        impulse[:, 2, 2] = 1
        step = rgb(np.tile([0, 0, 0, 1, 1, 1], (5, 1)))
        for image in (ramp, impulse, step):
            with self.subTest(shape=image.shape):
                tensor = torch.from_numpy(image[None])
                dx, dy = sobel_gradients(tensor)
                nx, ny = evaluation._gradients(image)
                np.testing.assert_array_equal(dx.numpy()[0], nx)
                np.testing.assert_array_equal(dy.numpy()[0], ny)
                self.assertEqual(
                    float(edge_loss(torch.zeros_like(tensor), tensor)),
                    measure(image, np.zeros_like(image))["metrics"]["component_mse"],
                )
        expected = np.repeat(np.array([1 / 16, 1 / 8, 1 / 8, 1 / 8, 1 / 16])[None], 3, axis=0)
        np.testing.assert_array_equal(
            sobel_gradients(torch.from_numpy(ramp[None]))[0][0, 0].numpy(), expected
        )
        self.assertEqual(
            float(edge_loss(torch.from_numpy((1 - step)[None]), torch.from_numpy(step[None]))),
            1 / 6,
        )

    def test_corner_and_rotation_borders_and_noncontiguous_tensors(self):
        image = torch.zeros(1, 3, 4, 5, dtype=torch.float64)
        image[:, :, 0, 0] = 1
        dx, dy = sobel_gradients(image)
        expected = torch.zeros_like(dx)
        expected[:, :, :2, :2] = torch.tensor([[-3 / 8, -3 / 8], [-1 / 8, -1 / 8]])
        torch.testing.assert_close(dx, expected, rtol=0, atol=0)
        rotated = torch.rot90(image, dims=(-2, -1))
        self.assertFalse(rotated.is_contiguous())
        rdx, rdy = sobel_gradients(rotated)
        torch.testing.assert_close(rdx, torch.rot90(dy, dims=(-2, -1)), rtol=0, atol=0)
        torch.testing.assert_close(rdy, -torch.rot90(dx, dims=(-2, -1)), rtol=0, atol=0)

    def test_loss_normalization_batch_replication_and_channel_scaling(self):
        image = torch.tensor(rgb([[0, 0, 1, 1], [0, 0, 1, 1]])[None])
        zero = torch.zeros_like(image)
        loss = edge_loss(zero, image)
        self.assertEqual(float(loss), 1 / 16)
        self.assertEqual(
            float(edge_loss(zero.repeat(3, 1, 1, 1), image.repeat(3, 1, 1, 1))), float(loss)
        )
        self.assertEqual(float(edge_loss(zero, image * 0.5)), float(loss) / 4)
        self.assertEqual(float(EdgeLoss()(zero, image)), float(loss))

    def test_gradcheck_finite_identity_and_zero_edge_gradients(self):
        generator = torch.Generator().manual_seed(46)
        reference = torch.rand((1, 3, 2, 3), generator=generator, dtype=torch.float64)
        prediction = (reference * 0.75 + 0.1).requires_grad_()
        self.assertTrue(
            torch.autograd.gradcheck(
                lambda image: edge_loss(image, reference),
                (prediction,),
                eps=1e-6,
                atol=1e-7,
                rtol=1e-5,
            )
        )
        prediction = reference.clone().requires_grad_()
        loss = edge_loss(prediction, reference)
        loss.backward()
        self.assertEqual(float(loss.detach()), 0)
        self.assertEqual(int(torch.count_nonzero(prediction.grad)), 0)
        for height, width in ((1, 1), (1, 5), (5, 1)):
            with self.subTest(shape=(height, width)):
                constant = torch.full((1, 3, height, width), 0.25, requires_grad=True)
                zero = torch.zeros_like(constant)
                loss = edge_loss(constant, zero)
                loss.backward()
                self.assertEqual(float(loss.detach()), 0)
                self.assertTrue(bool(torch.isfinite(constant.grad).all()))

    def test_unclipped_float32_extremes_have_finite_loss_and_gradients(self):
        reference = torch.zeros(1, 3, 2, 3)
        prediction = torch.full_like(reference, torch.finfo(torch.float32).max)
        prediction[:, :, :, 0] *= -1
        prediction.requires_grad_()
        loss = edge_loss(prediction, reference)
        self.assertEqual(loss.dtype, torch.float64)
        self.assertTrue(bool(torch.isfinite(loss)))
        loss.backward()
        self.assertTrue(bool(torch.isfinite(prediction.grad).all()))
        self.assertGreater(float(prediction.grad.abs().sum(dtype=torch.float64)), 0)

    def test_strict_dtype_shape_device_layout_and_reference_range(self):
        image = torch.zeros(1, 3, 3, 4)
        invalid = [
            image.tolist(),
            image.to(torch.int64),
            image.to(torch.float16),
            image.to(torch.complex64),
            image.to_sparse(),
            image[0],
            image[:, :2],
            image[:0],
            image[:, :, :0],
            image[:, :, :2],
            torch.empty(1, 3, 3, 4, device="meta"),
        ]
        for value in invalid:
            with self.subTest(kind=type(value), shape=getattr(value, "shape", None)):
                with self.assertRaises((TypeError, ValueError)):
                    edge_loss(value, image)
        with self.assertRaises(TypeError):
            edge_loss(image.to(torch.float64), image)
        for value in (-0.01, 1.01):
            invalid_reference = image.clone()
            invalid_reference[:, :, -1, -1] = value
            with self.assertRaises(ValueError):
                edge_loss(image, invalid_reference)
            self.assertTrue(bool(torch.isfinite(edge_loss(invalid_reference, image))))
        for value in (math.nan, math.inf, -math.inf):
            invalid = image.clone()
            invalid[:, :, 0, 0] = value
            with self.assertRaises(ValueError):
                edge_loss(invalid, image)
            with self.assertRaises(ValueError):
                edge_loss(image, invalid)

    def test_extreme_float64_overflow_fails_explicitly(self):
        image = torch.full((1, 3, 2, 3), torch.finfo(torch.float64).max, dtype=torch.float64)
        image[:, :, :, 0] *= -1
        with self.assertRaises(ArithmeticError):
            edge_loss(image, torch.zeros_like(image))


if __name__ == "__main__":
    unittest.main()
