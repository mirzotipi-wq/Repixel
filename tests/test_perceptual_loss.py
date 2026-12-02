"""Original scalar-oracle, boundary and finite-gradient proxy checks.

This file tests analytic diagnostics, never a learned perceptual metric.
The separate predeclared CLI study records its own actual optimizer updates.
"""

import builtins
from copy import deepcopy
from enum import IntEnum
import importlib.util
import json
import math
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "src/repixel/training/losses/perceptual.py"
TORCH_AVAILABLE = importlib.util.find_spec("torch") is not None
if TORCH_AVAILABLE:
    import torch

    from repixel.training.losses import perceptual as lossmod


class OptionalDependencyTests(unittest.TestCase):
    def test_absent_torch_is_actionable_and_broken_install_is_not_masked(self):
        original = builtins.__import__
        for missing in ("torch", "broken_dependency"):

            def intercepted(name, *args, **kwargs):
                if name == "torch":
                    raise ModuleNotFoundError("missing", name=missing)
                return original(name, *args, **kwargs)

            with self.subTest(missing=missing), patch("builtins.__import__", intercepted):
                if missing == "torch":
                    with self.assertRaisesRegex(ImportError, r"optional PyTorch.*repixel\[train\]"):
                        runpy.run_path(str(MODULE))
                else:
                    with self.assertRaises(ModuleNotFoundError) as caught:
                        runpy.run_path(str(MODULE))
                    self.assertEqual(caught.exception.name, missing)


def scalar_box(grid, size):
    height, width = len(grid), len(grid[0])
    radius = size // 2
    return [
        [
            sum(
                grid[min(max(y + dy, 0), height - 1)][min(max(x + dx, 0), width - 1)]
                for dy in range(-radius, radius + 1)
                for dx in range(-radius, radius + 1)
            )
            / (size * size)
            for x in range(width)
        ]
        for y in range(height)
    ]


def scalar_proxy(grid):
    b3, b5 = scalar_box(grid, 3), scalar_box(grid, 5)
    return sum(
        0.5 * b3[y][x] ** 2 + 0.375 * b5[y][x] ** 2 + 0.125 * (value - b3[y][x]) ** 2
        for y, row in enumerate(grid)
        for x, value in enumerate(row)
    ) / (len(grid) * len(grid[0]))


@unittest.skipUnless(
    TORCH_AVAILABLE, "optional PyTorch absent; diagnostic neural checks unavailable"
)
class FixedFeatureProxyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.threads)

    def pair(self, shape=(1, 3, 3, 5), dtype=None):
        dtype = dtype or torch.float32
        target = torch.linspace(0.1, 0.8, torch.tensor(shape).prod().item(), dtype=dtype).reshape(
            shape
        )
        return target.clone().requires_grad_(), target

    def test_scalar_oracle_including_singletons_odd_borders_and_impulses(self):
        grids = [
            [[1.0]],
            [[0.0, 0.0, 1.0]],
            [[1.0], [0.0], [-1.0]],
            [[1.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
            [[0.25, -0.5, 0.75, 0.0, 1.0]] * 3,
        ]
        proxy = lossmod.FixedFeatureProxyLoss(mse_weight=0.0, proxy_weight=1.0)
        for grid in grids:
            with self.subTest(grid=grid):
                pred = torch.tensor(grid, dtype=torch.float64)[None, None].repeat(1, 3, 1, 1)
                pred.requires_grad_()
                value = proxy(pred, torch.zeros_like(pred))
                self.assertAlmostEqual(float(value.detach()), scalar_proxy(grid), places=13)
                value.backward()
                self.assertTrue(torch.isfinite(pred.grad).all())

    def test_constant_error_exact_dc_normalization_and_unclipped_gradient(self):
        loss = lossmod.FixedFeatureProxyLoss(mse_weight=0.0, proxy_weight=1.0)
        for height, width in ((1, 1), (1, 5), (3, 1), (3, 5)):
            for value in (-4.0, -0.25, 1.5, 4.0):
                with self.subTest(shape=(height, width), value=value):
                    pred = torch.full(
                        (1, 3, height, width), value, dtype=torch.float64, requires_grad=True
                    )
                    result = loss(pred, torch.zeros_like(pred))
                    self.assertAlmostEqual(float(result.detach()), 0.875 * value**2, places=12)
                    result.backward()
                    self.assertAlmostEqual(float(pred.grad.sum()), 1.75 * value, places=12)

    def test_equal_images_have_exact_zero_value_and_gradient(self):
        for dtype in (torch.float32, torch.float64):
            pred, target = self.pair(dtype=dtype)
            parts = lossmod.FixedFeatureProxyLoss().components(pred, target)
            for value in parts.values():
                self.assertEqual(value.item(), 0.0)
            parts["total"].backward()
            self.assertEqual(torch.count_nonzero(pred.grad).item(), 0)

    def test_gradcheck_odd_and_singleton_shapes(self):
        loss = lossmod.FixedFeatureProxyLoss()
        for shape in ((1, 3, 1, 1), (1, 3, 2, 3), (1, 3, 1, 3)):
            with self.subTest(shape=shape):
                pred, target = self.pair(shape, dtype=torch.float64)
                pred = (pred.detach() + 0.07).requires_grad_()
                self.assertTrue(
                    torch.autograd.gradcheck(
                        lambda x: loss(x, target), (pred,), eps=1e-6, atol=1e-6, rtol=1e-4
                    )
                )

    def test_component_combination_batch_channel_reduction_and_target_detach(self):
        pred, target = self.pair()
        pred = (pred.detach() + 0.1).requires_grad_()
        target.requires_grad_()
        loss = lossmod.FixedFeatureProxyLoss(mse_weight=0.5, proxy_weight=2.0)
        parts = loss.components(pred, target)
        torch.testing.assert_close(parts["total"], 0.5 * parts["mse"] + 2.0 * parts["proxy"])
        torch.testing.assert_close(
            loss(pred.repeat(2, 1, 1, 1), target.repeat(2, 1, 1, 1)), parts["total"]
        )
        parts["total"].backward()
        self.assertIsNone(target.grad)
        self.assertTrue(torch.isfinite(pred.grad).all())

    def test_parameter_free_config_is_fresh_no_rng_or_asset_access(self):
        state = torch.get_rng_state().clone()
        with patch("builtins.open", side_effect=AssertionError("unexpected external file")):
            loss = lossmod.build_loss(lossmod.default_config())
        self.assertTrue(torch.equal(state, torch.get_rng_state()))
        self.assertEqual(list(loss.parameters()), [])
        self.assertEqual(list(loss.buffers()), [])
        self.assertEqual(dict(loss.state_dict()), {})
        config = loss.to_config()
        self.assertFalse(config["provenance"]["learned_weights"])
        self.assertEqual(config["provenance"]["external_assets"], [])
        self.assertEqual(config["provenance"]["license"], "Apache-2.0")
        config["features"]["squared_error_weights"][0] = 999.0
        self.assertEqual(loss.to_config()["features"]["squared_error_weights"][0], 0.5)

    def test_invalid_weights_reject_bool_int_nonfinite_and_unbounded(self):
        class Number(IntEnum):
            ONE = 1

        for name in ("mse_weight", "proxy_weight"):
            for value in (True, 1, Number.ONE, "1", None, float("nan"), float("inf"), -0.01, 4.01):
                with self.subTest(name=name, value=value):
                    with self.assertRaises((TypeError, ValueError)):
                        lossmod.default_config(**{name: value})
        with self.assertRaises(ValueError):
            lossmod.default_config(mse_weight=0.0, proxy_weight=0.0)

    def test_strict_full_config_and_no_caller_mutation(self):
        config = lossmod.default_config()
        pristine = deepcopy(config)
        loss = lossmod.build_loss(config)
        self.assertEqual(config, pristine)
        self.assertEqual(loss.to_config(), pristine)
        changes = [
            ("schema_version", True),
            ("protocol", "LPIPS"),
            ("extra", 1),
            ("provenance", {"learned_weights": True}),
            ("input", {**config["input"], "normalization": "encoded_sRGB"}),
            ("features", {**config["features"], "squared_error_weights": [0.4, 0.4, 0.2]}),
        ]
        for key, value in changes:
            broken = deepcopy(config)
            broken[key] = value
            with self.subTest(key=key), self.assertRaises((TypeError, ValueError)):
                lossmod.build_loss(broken)
        for key in config:
            broken = deepcopy(config)
            del broken[key]
            with self.subTest(missing=key), self.assertRaises((TypeError, ValueError)):
                lossmod.build_loss(broken)

    def test_invalid_tensor_types_shapes_devices_dtypes_and_ranges(self):
        good = torch.zeros(1, 3, 3, 5)
        invalid = [
            None,
            good.tolist(),
            torch.zeros(3, 3, 5),
            torch.zeros(1, 1, 3, 5),
            torch.zeros(1, 3, 0, 5),
            good.to(torch.float16),
            good.to(torch.bfloat16),
            good.to(torch.int64),
            good.to(torch.complex64),
            good.to("meta"),
            good.to_sparse(),
            torch.full_like(good, float("nan")),
            torch.full_like(good, float("inf")),
            torch.full_like(good, float("-inf")),
        ]
        loss = lossmod.FixedFeatureProxyLoss()
        for index, value in enumerate(invalid):
            for target_bad in (False, True):
                with self.subTest(index=index, target_bad=target_bad):
                    with self.assertRaises((TypeError, ValueError)):
                        loss(good, value) if target_bad else loss(value, good)
        for pred, target in (
            (good.double(), good),
            (good[:, :, :, :4], good),
            (good - 4.01, good),
            (good + 4.01, good),
            (good, good - 0.001),
            (good, good + 1.001),
        ):
            with self.subTest(shape=pred.shape), self.assertRaises(ValueError):
                loss(pred, target)

    def test_size_budgets_reject_before_feature_allocation(self):
        for shape in ((5, 3, 1, 1), (1, 3, 513, 1), (1, 3, 1, 513), (2, 3, 256, 256)):
            pred = torch.zeros(shape)
            with self.subTest(shape=shape), patch.object(lossmod, "_box") as box:
                with self.assertRaisesRegex(ValueError, "geometry budget"):
                    lossmod.FixedFeatureProxyLoss()(pred, pred)
                box.assert_not_called()

    def test_noncontiguous_inputs_and_cpu_autocast_preserve_declared_precision(self):
        pred, target = self.pair()
        loss = lossmod.FixedFeatureProxyLoss()
        with torch.autocast("cpu", dtype=torch.bfloat16):
            result = loss(pred.transpose(-1, -2), target.transpose(-1, -2))
        self.assertEqual(result.dtype, torch.float32)
        result.backward()
        self.assertTrue(torch.isfinite(pred.grad).all())

    def test_native_2x_4x_models_have_finite_loss_and_parameter_gradients(self):
        from repixel.models.spatial.cnn import Plain24R

        with torch.random.fork_rng(devices=[]):
            for scale in (2, 4):
                torch.manual_seed(45)
                model = Plain24R(scale)
                lr, hr = lossmod._fixtures(scale, [0, 1])
                pred = model(lr)
                self.assertEqual(pred.shape, hr.shape)
                value = lossmod.FixedFeatureProxyLoss()(pred, hr)
                value.backward()
                self.assertTrue(torch.isfinite(value))
                self.assertTrue(
                    all(
                        p.grad is not None and torch.isfinite(p.grad).all()
                        for p in model.parameters()
                    )
                )
                self.assertGreater(torch.count_nonzero(model.head.conv.weight.grad).item(), 0)

    def test_study_config_matches_file_and_rejects_budget_or_protocol_changes(self):
        config = json.loads((ROOT / "configs/experiments/loss_ablation.json").read_text())
        self.assertEqual(config, lossmod.default_ablation_config())
        for key, value in (("scales", [2]), ("seeds", [45]), ("model", "other")):
            broken = deepcopy(config)
            broken[key] = value
            with self.subTest(key=key), patch("torch.optim.SGD") as optimizer:
                with self.assertRaises(ValueError):
                    lossmod.run_diagnostic_ablation(broken)
                optimizer.assert_not_called()
        broken = deepcopy(config)
        broken["budget"]["max_total_optimizer_updates"] = 145
        with self.assertRaises(ValueError):
            lossmod.run_diagnostic_ablation(broken)

    def test_study_fixtures_are_distinct_reproducible_original_and_exactly_paired(self):
        for scale in (2, 4):
            lr, hr = lossmod._fixtures(scale, [0, 1])
            hold_lr, hold_hr = lossmod._fixtures(scale, [2, 3])
            self.assertFalse(torch.equal(hr, hold_hr))
            self.assertFalse(torch.equal(lr, hold_lr))
            self.assertTrue((hr >= 0).all() and (hr <= 1).all())
            again = lossmod._fixtures(scale, [0, 1])
            self.assertTrue(torch.equal(lr, again[0]) and torch.equal(hr, again[1]))
            for row, column in ((0, 0), (5, 7)):
                expected = (
                    hr[:, :, row * scale : (row + 1) * scale, column * scale : (column + 1) * scale]
                    .mean(dim=(-1, -2), dtype=torch.float64)
                    .to(torch.float32)
                )
                self.assertTrue(torch.equal(lr[:, :, row, column], expected))

    def test_acquisition_exact_scalar_oracle_distinguishes_fp32_from_fp64_accumulation(self):
        from repixel.data.degradation import make_pair

        for scale in (2, 4):
            for phases in ([0, 1], [2, 3]):
                with self.subTest(scale=scale, phases=phases):
                    lr, hr = lossmod._fixtures(scale, phases)
                    stored = hr.tolist()
                    # Independent Python scalar sum of the stored FP32 values,
                    # followed by one tensor-construction narrowing to FP32.
                    expected = torch.tensor(
                        [
                            [
                                [
                                    [
                                        math.fsum(
                                            stored[n][c][y * scale + dy][x * scale + dx]
                                            for dy in range(scale)
                                            for dx in range(scale)
                                        )
                                        / scale**2
                                        for x in range(8)
                                    ]
                                    for y in range(6)
                                ]
                                for c in range(3)
                            ]
                            for n in range(2)
                        ],
                        dtype=torch.float32,
                    )
                    self.assertTrue(torch.equal(lr, expected))
                    fp32_mean = hr.reshape(2, 3, 6, scale, 8, scale).mean(dim=(3, 5))
                    self.assertGreater(torch.count_nonzero(lr != fp32_mean).item(), 0)
                    for index in range(2):
                        accepted_lr, accepted_hr, metadata = make_pair(
                            hr[index].numpy(),
                            scale=scale,
                            source_id="A045-original-regression",
                            seed=45,
                        )
                        self.assertTrue(torch.equal(lr[index], torch.from_numpy(accepted_lr)))
                        self.assertTrue(torch.equal(hr[index], torch.from_numpy(accepted_hr)))
                        self.assertEqual(metadata["parameters"]["accumulation_dtype"], "float64")

    def test_study_wall_budget_stops_before_first_optimizer_and_restores_rng(self):
        state = torch.get_rng_state().clone()
        with patch.object(lossmod.time, "monotonic", side_effect=[0.0, 0.0, 61.0]):
            with patch("torch.optim.SGD") as optimizer:
                with self.assertRaisesRegex(TimeoutError, "study wall"):
                    lossmod.run_diagnostic_ablation(lossmod.default_ablation_config())
                optimizer.assert_not_called()
        self.assertTrue(torch.equal(state, torch.get_rng_state()))

    def test_measurement_uses_unclipped_values_and_mse_psnr_contract(self):
        pred = torch.full((1, 3, 2, 3), 1.5)
        record = lossmod._measure(pred, torch.ones_like(pred))
        self.assertEqual(record["mse"], 0.25)
        self.assertAlmostEqual(record["psnr_db"], 6.020599913279624)
        self.assertEqual(record["overshoot_values"], 18)
        self.assertEqual(pred.min().item(), 1.5)

    def test_reported_metrics_use_fp64_arithmetic_and_match_accepted_psnr(self):
        from repixel.evaluation.spatial_metrics import SDR_CONTRACT, measure_psnr

        pred = torch.tensor(
            [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9], dtype=torch.float32
        ).reshape(1, 3, 1, 3)
        target = torch.zeros_like(pred)
        record = lossmod._measure(pred, target)
        expected_mse = math.fsum(x * x for x in pred.flatten().tolist()) / pred.numel()
        self.assertNotEqual(expected_mse, pred.square().mean().item())
        self.assertEqual(record["arithmetic_dtype"], "float64")
        self.assertAlmostEqual(record["mse"], expected_mse, places=16)
        expected_proxy = sum(scalar_proxy(channel) for channel in pred[0].tolist()) / 3
        self.assertAlmostEqual(record["fixed_feature_proxy"], expected_proxy, places=15)
        accepted = measure_psnr(
            target[0].numpy(),
            pred[0].numpy(),
            reference_contract=SDR_CONTRACT,
            prediction_contract=SDR_CONTRACT,
        )["metrics"]["psnr"]
        self.assertAlmostEqual(record["mse"], accepted["mse"], places=16)
        self.assertAlmostEqual(record["psnr_db"], accepted["value"], places=14)


if __name__ == "__main__":
    unittest.main()
