"""Bounded original CPU fixtures for the frozen Res16x3-R architecture.

The two SGD updates per native scale check gradient plumbing only. They do
not run S1, measure useful reconstruction quality, or access external assets.
"""

import builtins
import copy
from enum import IntEnum
import importlib.util
import json
import math
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "src/repixel/models/spatial/residual.py"
TORCH_AVAILABLE = importlib.util.find_spec("torch") is not None

if TORCH_AVAILABLE:
    import numpy as np
    import torch
    from torch import nn

    from repixel.models.spatial.residual import Res16x3R, build_model, default_config
    from repixel.models.spatial.upsampling import ResidualReconstructionHead, bilinear_baseline


def _at_path(value, path):
    for key in path:
        value = value[key]
    return value


def _walk(value, path=()):
    yield path, value
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _walk(item, (*path, key))
    elif isinstance(value, list):
        for key, item in enumerate(value):
            yield from _walk(item, (*path, key))


def _reference_convolution(features, convolution):
    """NumPy edge-padded cross-correlation, independent of Torch convolution."""
    weights = convolution.weight.detach().numpy().astype(np.float64)
    bias = convolution.bias.detach().numpy().astype(np.float64)
    padded = np.pad(features, ((0, 0), (0, 0), (1, 1), (1, 1)), mode="edge")
    height, width = features.shape[-2:]
    result = np.broadcast_to(
        bias[None, :, None, None], (features.shape[0], len(bias), height, width)
    )
    result = result.copy()
    for ky in range(3):
        for kx in range(3):
            result += np.einsum(
                "oc,nchw->nohw",
                weights[:, :, ky, kx],
                padded[:, :, ky : ky + height, kx : kx + width],
            )
    return result


def _reference_bilinear(rgb, scale):
    """Scalar half-pixel coordinates with independently clamped edge taps."""
    batch, channels, height, width = rgb.shape
    result = np.empty((batch, channels, height * scale, width * scale), dtype=np.float64)
    for y in range(height * scale):
        source_y = (y + 0.5) / scale - 0.5
        y0 = math.floor(source_y)
        fy = source_y - y0
        for x in range(width * scale):
            source_x = (x + 0.5) / scale - 0.5
            x0 = math.floor(source_x)
            fx = source_x - x0
            value = np.zeros((batch, channels))
            for dy, wy in ((0, 1 - fy), (1, fy)):
                for dx, wx in ((0, 1 - fx), (1, fx)):
                    iy = min(max(y0 + dy, 0), height - 1)
                    ix = min(max(x0 + dx, 0), width - 1)
                    value += wy * wx * rgb[:, :, iy, ix]
            result[:, :, y, x] = value
    return result


def _reference_model(rgb, model):
    features = _reference_convolution(rgb, model.stem)
    for block in model.blocks:
        update = _reference_convolution(features, block.conv1)
        update = _reference_convolution(np.maximum(update, 0), block.conv2)
        features = features + 0.1 * update
    phases = _reference_convolution(features, model.head.conv)
    result = _reference_bilinear(rgb, model.scale)
    for channel in range(3):
        for dy in range(model.scale):
            for dx in range(model.scale):
                phase = channel * model.scale**2 + dy * model.scale + dx
                result[:, channel, dy :: model.scale, dx :: model.scale] += phases[:, phase]
    return result


class OptionalDependencyTests(unittest.TestCase):
    def test_absent_torch_has_actionable_error(self):
        original_import = builtins.__import__

        def absent_torch(name, *args, **kwargs):
            if name == "torch":
                raise ModuleNotFoundError("No module named 'torch'", name="torch")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=absent_torch):
            with self.assertRaisesRegex(ImportError, r"optional PyTorch.*repixel\[train\]"):
                runpy.run_path(str(MODULE_PATH))

    def test_broken_torch_dependency_is_not_hidden(self):
        original_import = builtins.__import__

        def broken_torch(name, *args, **kwargs):
            if name == "torch":
                raise ModuleNotFoundError("Broken dependency", name="broken_dependency")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=broken_torch):
            with self.assertRaises(ModuleNotFoundError) as caught:
                runpy.run_path(str(MODULE_PATH))
        self.assertEqual(caught.exception.name, "broken_dependency")


@unittest.skipUnless(TORCH_AVAILABLE, "optional PyTorch is absent; CPU model checks unavailable")
class SpatialResidualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def setUp(self):
        self.rng_state = torch.get_rng_state()
        torch.random.default_generator.manual_seed(32)

    def tearDown(self):
        torch.set_rng_state(self.rng_state)

    def test_exact_architecture_geometry_counts_and_storage_independence(self):
        for scale, count in ((2, 16108), (4, 21328)):
            with self.subTest(scale=scale):
                model = Res16x3R(scale)
                self.assertEqual(sum(parameter.numel() for parameter in model.parameters()), count)
                self.assertEqual(model.to_config()["parameter_count"], count)
                self.assertEqual(len(model.blocks), 3)
                self.assertIsInstance(model.stem, nn.Conv2d)
                self.assertEqual((model.stem.in_channels, model.stem.out_channels), (3, 16))
                self.assertIsInstance(model.head, ResidualReconstructionHead)
                self.assertEqual(model.head.conv.out_channels, 3 * scale**2)
                convolutions = [
                    module for module in model.modules() if isinstance(module, nn.Conv2d)
                ]
                activations = [module for module in model.modules() if isinstance(module, nn.ReLU)]
                self.assertEqual(len(convolutions), 8)
                self.assertEqual(len(activations), 3)
                self.assertFalse(list(model.buffers()))
                for convolution in convolutions:
                    self.assertEqual(convolution.kernel_size, (3, 3))
                    self.assertEqual(convolution.stride, (1, 1))
                    self.assertEqual(convolution.padding, (1, 1))
                    self.assertEqual(convolution.padding_mode, "replicate")
                    self.assertEqual(convolution.dilation, (1, 1))
                    self.assertEqual(convolution.groups, 1)
                    self.assertIsNotNone(convolution.bias)
                parameters = list(model.parameters())
                self.assertEqual(len(parameters), 16)
                self.assertEqual(len({parameter.data_ptr() for parameter in parameters}), 16)
                other = Res16x3R(scale)
                self.assertFalse(
                    {p.data_ptr() for p in model.parameters()}
                    & {p.data_ptr() for p in other.parameters()}
                )

    def test_initialization_calls_selected_normal_and_zero_head(self):
        original_normal = nn.init.normal_
        with patch("torch.nn.init.normal_", wraps=original_normal) as normal:
            model = Res16x3R(4)
        self.assertEqual(normal.call_count, 7)
        expected_channels = [3] + [16] * 6
        for call, in_channels in zip(normal.call_args_list, expected_channels, strict=True):
            self.assertEqual(call.kwargs, {"mean": 0.0, "std": math.sqrt(2 / (9 * in_channels))})
            self.assertGreater(int(torch.count_nonzero(call.args[0])), 0)
        for name, parameter in model.named_parameters():
            if name.endswith("bias") or name.startswith("head."):
                self.assertEqual(int(torch.count_nonzero(parameter)), 0)

    def test_constructor_uses_cpu_fp32_despite_global_defaults(self):
        previous_dtype = torch.get_default_dtype()
        try:
            torch.set_default_dtype(torch.float64)
            with torch.device("meta"):
                model = build_model(default_config(2))
            for parameter in model.parameters():
                self.assertEqual(parameter.dtype, torch.float32)
                self.assertEqual(parameter.device.type, "cpu")
        finally:
            torch.set_default_dtype(previous_dtype)

    def test_blocks_preserve_signed_values_and_identity_gradient_when_update_is_zero(self):
        model = Res16x3R(2)
        features = torch.linspace(-1, 1, 16 * 3 * 5).reshape(1, 16, 3, 5).requires_grad_()
        for index, block in enumerate(model.blocks):
            with self.subTest(block=index):
                with torch.no_grad():
                    block.conv2.weight.zero_()
                    block.conv2.bias.zero_()
                result = block(features)
                self.assertEqual(result.shape, features.shape)
                self.assertTrue(torch.equal(result, features))
                gradient = torch.autograd.grad(result.sum(), features)[0]
                self.assertTrue(torch.equal(gradient, torch.ones_like(features)))

    def test_linear_stem_and_no_post_add_relu_with_signed_features(self):
        model = Res16x3R(2)
        with torch.no_grad():
            model.stem.weight.zero_()
            model.stem.bias.fill_(-0.5)
            for block in model.blocks:
                block.conv2.weight.zero_()
                block.conv2.bias.zero_()
            model.head.conv.weight.zero_()
            model.head.conv.weight[:, 0, 1, 1] = 1
        rgb = torch.zeros(1, 3, 1, 3)
        result = model(rgb)
        self.assertTrue(torch.equal(result, torch.full_like(result, -0.5)))

    def test_complete_model_matches_independent_numpy_reference(self):
        for scale in (2, 4):
            model = Res16x3R(scale)
            with torch.no_grad():
                model.head.conv.weight.normal_(0, 0.02)
                model.head.conv.bias.copy_(torch.linspace(-0.1, 0.1, 3 * scale**2))
            for height, width in ((1, 3), (3, 5)):
                with self.subTest(scale=scale, shape=(height, width)):
                    rgb = torch.rand(2, 3, height, width)
                    expected = _reference_model(rgb.numpy().astype(np.float64), model)
                    actual = model(rgb).detach().numpy()
                    np.testing.assert_allclose(actual, expected, rtol=3e-5, atol=2e-6)

    def test_initial_output_exactly_shared_baseline_for_odd_and_singleton_shapes(self):
        for scale in (2, 4):
            model = Res16x3R(scale)
            for height, width in ((1, 1), (1, 5), (3, 1), (3, 5)):
                with self.subTest(scale=scale, shape=(height, width)):
                    rgb = torch.rand(2, 3, height, width)
                    actual = model(rgb)
                    self.assertEqual(tuple(actual.shape), (2, 3, height * scale, width * scale))
                    self.assertTrue(torch.equal(actual, bilinear_baseline(rgb, scale)))
                    np.testing.assert_allclose(
                        actual.detach().numpy(),
                        _reference_bilinear(rgb.numpy().astype(np.float64), scale),
                        rtol=0,
                        atol=2e-7,
                    )

    def test_first_update_only_changes_head_then_trunk_gradients_and_weights_change(self):
        for scale in (2, 4):
            with self.subTest(scale=scale):
                model = Res16x3R(scale)
                rgb = torch.rand(2, 3, 3, 5)
                target = torch.zeros(2, 3, 3 * scale, 5 * scale)
                optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
                before = {name: value.detach().clone() for name, value in model.named_parameters()}
                loss = (model(rgb) - target).square().mean()
                self.assertTrue(bool(torch.isfinite(loss)))
                loss.backward()
                for name, parameter in model.named_parameters():
                    self.assertIsNotNone(parameter.grad)
                    self.assertTrue(bool(torch.isfinite(parameter.grad).all()))
                    if name.startswith("head."):
                        self.assertGreater(int(torch.count_nonzero(parameter.grad)), 0)
                    else:
                        self.assertEqual(int(torch.count_nonzero(parameter.grad)), 0)
                optimizer.step()
                for name, parameter in model.named_parameters():
                    self.assertEqual(
                        torch.equal(parameter, before[name]), not name.startswith("head.")
                    )
                optimizer.zero_grad(set_to_none=True)
                next_loss = (model(rgb) - target).square().mean()
                self.assertTrue(bool(torch.isfinite(next_loss)))
                next_loss.backward()
                for parameter in model.parameters():
                    self.assertTrue(bool(torch.isfinite(parameter.grad).all()))
                    self.assertGreater(int(torch.count_nonzero(parameter.grad)), 0)
                optimizer.step()
                for name, parameter in model.named_parameters():
                    self.assertFalse(torch.equal(parameter, before[name]))

    def test_output_is_unclipped_and_native_shuffle_preserves_phase_order(self):
        for scale in (2, 4):
            with self.subTest(scale=scale):
                model = Res16x3R(scale)
                phases = torch.linspace(-2, 2, 3 * scale**2)
                with torch.no_grad():
                    model.head.conv.bias.copy_(phases)
                rgb = torch.full((1, 3, 1, 1), 0.5)
                actual = model(rgb)
                expected = torch.empty_like(actual)
                for channel in range(3):
                    for dy in range(scale):
                        for dx in range(scale):
                            phase = channel * scale**2 + dy * scale + dx
                            expected[0, channel, dy, dx] = 0.5 + phases[phase]
                self.assertTrue(torch.equal(actual, expected))
                self.assertLess(float(actual.min().detach()), 0)
                self.assertGreater(float(actual.max().detach()), 1)

    def test_noncontiguous_and_channels_last_inputs_preserve_results(self):
        model = Res16x3R(2)
        rgb = torch.rand(2, 3, 3, 5)
        with torch.no_grad():
            model.head.conv.weight.normal_(0, 0.01)
        for view in (rgb.transpose(-1, -2), rgb.to(memory_format=torch.channels_last)):
            with self.subTest(stride=view.stride()):
                torch.testing.assert_close(
                    model(view), model(view.contiguous()), rtol=1e-5, atol=1e-6
                )

    def test_complete_json_roundtrip_and_fresh_config_instances(self):
        file_config = json.loads((ROOT / "configs/models/spatial_residual.json").read_text())
        self.assertEqual(file_config, default_config(2))
        for scale in (2, 4):
            with self.subTest(scale=scale):
                config = json.loads(json.dumps(default_config(scale), allow_nan=False))
                model = build_model(config)
                self.assertEqual(model.to_config(), config)
                config["settings"]["input"]["range"][0] = -1.0
                returned = model.to_config()
                returned["settings"]["stem"]["activation"] = "relu"
                self.assertEqual(model.to_config(), default_config(scale))

    def test_all_missing_and_unknown_keys_reject_before_consuming_rng(self):
        original = default_config(2)
        rng_before = torch.get_rng_state()
        for path, value in _walk(original):
            if not isinstance(value, dict):
                continue
            for key in value:
                changed = copy.deepcopy(original)
                del _at_path(changed, path)[key]
                with self.subTest(path=path, missing=key), self.assertRaises(ValueError):
                    build_model(changed)
            changed = copy.deepcopy(original)
            _at_path(changed, path)["unknown_setting"] = None
            with self.subTest(path=path, unknown=True), self.assertRaises(ValueError):
                build_model(changed)
        self.assertTrue(torch.equal(torch.get_rng_state(), rng_before))

    def test_every_scalar_value_and_json_type_is_strict(self):
        original = default_config(2)
        rng_before = torch.get_rng_state()
        for path, value in _walk(original):
            if isinstance(value, (dict, list)):
                continue
            if type(value) is bool:
                wrong_type, wrong_value = int(value), not value
            elif type(value) is int:
                wrong_type, wrong_value = float(value), value + 1
            elif type(value) is float:
                wrong_type, wrong_value = int(value), value + 1.0
            elif type(value) is str:
                wrong_type, wrong_value = None, value + "_invalid"
            else:
                wrong_type, wrong_value = False, None
            changed = copy.deepcopy(original)
            _at_path(changed, path[:-1])[path[-1]] = wrong_type
            with self.subTest(path=path, kind="type"), self.assertRaises(TypeError):
                build_model(changed)
            if value is not None:
                _at_path(changed, path[:-1])[path[-1]] = wrong_value
                with self.subTest(path=path, kind="value"), self.assertRaises(ValueError):
                    build_model(changed)
        self.assertTrue(torch.equal(torch.get_rng_state(), rng_before))

    def test_config_container_corruption_nonfinite_and_scale_disagreement_reject(self):
        for value in (None, [], "Res16x3-R", 2):
            with self.subTest(top=value), self.assertRaises(TypeError):
                build_model(value)
        mutations = [
            (("settings",), []),
            (("settings", "input", "range"), (0.0, 1.0)),
            (("settings", "input", "range"), [0.0]),
            (("settings", "input", "range"), [0.0, 1.0, 2.0]),
            (("settings", "residual_scaling"), math.nan),
            (("settings", "residual_scaling"), math.inf),
            (("scale",), 4),
        ]
        for path, value in mutations:
            config = default_config(2)
            _at_path(config, path[:-1])[path[-1]] = value
            with self.subTest(path=path, value=value), self.assertRaises((TypeError, ValueError)):
                build_model(config)

    def test_native_scale_contract_is_consistent_for_all_construction_apis(self):
        class Scale(IntEnum):
            TWO = 2

        for scale in (True, False, None, "2", 2.0, 4.0, 0, 1, 3, 8, -2, Scale.TWO):
            for operation in (Res16x3R, default_config):
                with (
                    self.subTest(scale=scale, api=operation),
                    self.assertRaises((TypeError, ValueError)),
                ):
                    operation(scale)

    def test_invalid_inputs_reject_without_cast_or_batch_insertion(self):
        model = Res16x3R(2)
        valid = torch.full((1, 3, 3, 5), 0.5)
        invalid = [
            None,
            valid.tolist(),
            valid.squeeze(0),
            torch.empty(0, 3, 3, 5),
            torch.empty(1, 3, 0, 5),
            torch.empty(1, 3, 3, 0),
            torch.zeros(1, 1, 3, 5),
            torch.zeros(1, 4, 3, 5),
            valid.double(),
            valid.half(),
            valid.long(),
            valid.to(torch.complex64),
            valid.to_sparse(),
            torch.empty(1, 3, 3, 5, device="meta"),
        ]
        for index, value in enumerate(invalid):
            with self.subTest(case=index), self.assertRaises((TypeError, ValueError)):
                model(value)
        for value in (math.nan, math.inf, -math.inf, -0.001, 1.001):
            corrupted = valid.clone()
            corrupted[0, 0, 0, 0] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                model(corrupted)

    def test_parameter_dtype_device_and_nonfinite_state_reject(self):
        rgb = torch.rand(1, 3, 3, 5)
        with self.assertRaisesRegex(ValueError, "parameters must retain FP32"):
            Res16x3R(2).double()(rgb)
        with self.assertRaisesRegex(ValueError, "same device"):
            Res16x3R(2).to("meta")(rgb)
        for parameter_name in ("stem.weight", "blocks.1.conv2.bias", "head.conv.weight"):
            with self.subTest(parameter=parameter_name):
                model = Res16x3R(2)
                with torch.no_grad():
                    dict(model.named_parameters())[parameter_name].flatten()[0] = math.nan
                with self.assertRaisesRegex(ValueError, "finite"):
                    model(rgb)

    def test_state_dict_roundtrip_and_corruption_rejection(self):
        rgb = torch.rand(1, 3, 3, 5)
        for scale in (2, 4):
            with self.subTest(scale=scale):
                model = Res16x3R(scale)
                with torch.no_grad():
                    model.head.conv.weight.normal_(0, 0.01)
                state = copy.deepcopy(model.state_dict())
                restored = build_model(model.to_config())
                restored.load_state_dict(state, strict=True)
                self.assertTrue(torch.equal(model(rgb), restored(rgb)))
                incomplete = copy.deepcopy(state)
                del incomplete["head.conv.weight"]
                with self.assertRaisesRegex(RuntimeError, "Missing key"):
                    restored.load_state_dict(incomplete, strict=True)
                extra = copy.deepcopy(state)
                extra["unrecognized.weight"] = torch.zeros(1)
                with self.assertRaisesRegex(RuntimeError, "Unexpected key"):
                    restored.load_state_dict(extra, strict=True)
                with self.assertRaisesRegex(RuntimeError, "size mismatch"):
                    Res16x3R(6 - scale).load_state_dict(state, strict=True)


if __name__ == "__main__":
    unittest.main()
