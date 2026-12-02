"""Original bounded CPU fixtures for the fixed Plain24-R architecture.

Four tiny SGD updates in total verify gradient plumbing. They do not train a
useful reconstruction model or constitute the deferred S1 experiment.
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
MODULE_PATH = ROOT / "src/repixel/models/spatial/cnn.py"
TORCH_AVAILABLE = importlib.util.find_spec("torch") is not None

if TORCH_AVAILABLE:
    import torch
    from torch import nn

    from repixel.models.spatial.cnn import Plain24R, build_model, default_config
    from repixel.models.spatial.upsampling import (
        ResidualReconstructionHead,
        bilinear_baseline,
        pixel_shuffle,
    )


class OptionalDependencyTests(unittest.TestCase):
    def test_missing_torch_has_actionable_import_error(self):
        original_import = builtins.__import__

        def without_torch(name, *args, **kwargs):
            if name == "torch":
                raise ModuleNotFoundError("No module named 'torch'", name="torch")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=without_torch):
            with self.assertRaisesRegex(ImportError, r"optional PyTorch.*repixel\[train\]"):
                runpy.run_path(str(MODULE_PATH))

    def test_broken_torch_installation_is_not_reported_as_absent(self):
        original_import = builtins.__import__

        def broken_torch(name, *args, **kwargs):
            if name == "torch":
                raise ModuleNotFoundError("broken Torch dependency", name="broken_dependency")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=broken_torch):
            with self.assertRaises(ModuleNotFoundError) as caught:
                runpy.run_path(str(MODULE_PATH))
        self.assertEqual(caught.exception.name, "broken_dependency")


def _replicated_sum(grid):
    """Independent scalar 3x3 box sum with clamped integer taps."""
    height, width = len(grid), len(grid[0])
    return [
        [
            sum(
                grid[min(max(y + dy, 0), height - 1)][min(max(x + dx, 0), width - 1)]
                for dy in (-1, 0, 1)
                for dx in (-1, 0, 1)
            )
            for x in range(width)
        ]
        for y in range(height)
    ]


@unittest.skipUnless(TORCH_AVAILABLE, "optional PyTorch is absent; CPU neural checks unavailable")
class Plain24RTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def setUp(self):
        self.rng_state = torch.get_rng_state()
        torch.random.default_generator.manual_seed(31)

    def tearDown(self):
        torch.set_rng_state(self.rng_state)

    def test_native_shapes_initial_baseline_and_backward_on_tiny_and_odd_inputs(self):
        for scale in (2, 4):
            model = Plain24R(scale)
            for height, width in ((1, 1), (1, 5), (3, 1), (3, 5), (7, 9)):
                with self.subTest(scale=scale, height=height, width=width):
                    # Different batch/color values also make 1x1 inputs nonconstant.
                    rgb = torch.linspace(0, 1, 2 * 3 * height * width).reshape(2, 3, height, width)
                    rgb.requires_grad_()
                    model.zero_grad(set_to_none=True)
                    prediction = model(rgb)
                    self.assertEqual(prediction.shape, (2, 3, scale * height, scale * width))
                    self.assertEqual(prediction.dtype, torch.float32)
                    self.assertTrue(torch.equal(prediction, bilinear_baseline(rgb, scale)))
                    self.assertTrue(torch.isfinite(prediction).all())
                    prediction.square().mean().backward()
                    self.assertTrue(torch.isfinite(rgb.grad).all())
                    for parameter in model.parameters():
                        self.assertIsNotNone(parameter.grad)
                        self.assertTrue(torch.isfinite(parameter.grad).all())

    def test_fixed_structure_and_actual_parameter_counts(self):
        for scale, count, head_weight_count in ((2, 13692, 2592), (4, 21504, 10368)):
            with self.subTest(scale=scale):
                model = Plain24R(scale)
                self.assertIsInstance(model, nn.Module)
                self.assertIsInstance(model.head, ResidualReconstructionHead)
                leaves = [module for module in model.modules() if not list(module.children())]
                self.assertEqual(
                    [type(module) for module in leaves],
                    [nn.Conv2d, nn.ReLU, nn.Conv2d, nn.ReLU, nn.Conv2d, nn.ReLU, nn.Conv2d],
                )
                convolutions = [module for module in leaves if isinstance(module, nn.Conv2d)]
                self.assertEqual(
                    [(conv.in_channels, conv.out_channels) for conv in convolutions],
                    [(3, 24), (24, 24), (24, 24), (24, 3 * scale**2)],
                )
                for conv in convolutions:
                    self.assertEqual(conv.kernel_size, (3, 3))
                    self.assertEqual(conv.stride, (1, 1))
                    self.assertEqual(conv.padding, (1, 1))
                    self.assertEqual(conv.dilation, (1, 1))
                    self.assertEqual(conv.groups, 1)
                    self.assertEqual(conv.padding_mode, "replicate")
                    self.assertIsNotNone(conv.bias)
                self.assertEqual(
                    [parameter.numel() for parameter in model.parameters()],
                    [648, 24, 5184, 24, 5184, 24, head_weight_count, 3 * scale**2],
                )
                self.assertEqual(sum(parameter.numel() for parameter in model.parameters()), count)
                self.assertTrue(all(parameter.requires_grad for parameter in model.parameters()))
                self.assertEqual(model.to_config()["parameter_count"], count)

    def test_gaussian_trunk_and_exact_zero_head_initialization(self):
        for scale in (2, 4):
            with self.subTest(scale=scale):
                with patch("torch.nn.init.normal_", wraps=nn.init.normal_) as normal:
                    model = Plain24R(scale)
                self.assertEqual(normal.call_count, 3)
                for call, conv in zip(normal.call_args_list, model.trunk[::2], strict=True):
                    self.assertIs(call.args[0], conv.weight)
                    self.assertEqual(call.kwargs["mean"], 0.0)
                    self.assertEqual(call.kwargs["std"], math.sqrt(2 / (9 * conv.in_channels)))
                    self.assertGreater(conv.weight.count_nonzero().item(), 0)
                    self.assertEqual(conv.bias.count_nonzero().item(), 0)
                self.assertEqual(model.head.conv.weight.count_nonzero().item(), 0)
                self.assertEqual(model.head.conv.bias.count_nonzero().item(), 0)

    def test_constructor_ignores_global_dtype_and_meta_device_defaults(self):
        original_dtype = torch.get_default_dtype()
        try:
            torch.set_default_dtype(torch.float64)
            with torch.device("meta"):
                models = [Plain24R(2), build_model(default_config(4))]
            for model in models:
                with self.subTest(scale=model.scale):
                    for parameter in model.parameters():
                        self.assertEqual(parameter.device.type, "cpu")
                        self.assertEqual(parameter.dtype, torch.float32)
        finally:
            torch.set_default_dtype(original_dtype)

    def test_one_native_shuffle_and_one_shared_baseline_call(self):
        rgb = torch.rand(1, 3, 3, 5)
        for scale in (2, 4):
            model = Plain24R(scale)
            with self.subTest(scale=scale):
                with (
                    patch(
                        "repixel.models.spatial.upsampling.bilinear_baseline",
                        wraps=bilinear_baseline,
                    ) as baseline,
                    patch(
                        "repixel.models.spatial.upsampling.pixel_shuffle", wraps=pixel_shuffle
                    ) as shuffle,
                ):
                    prediction = model(rgb)
                self.assertEqual(baseline.call_count, 1)
                self.assertIs(baseline.call_args.args[0], rgb)
                self.assertEqual(baseline.call_args.args[1], scale)
                self.assertEqual(shuffle.call_count, 1)
                self.assertEqual(shuffle.call_args.args[0].shape, (1, 3 * scale**2, 3, 5))
                self.assertEqual(shuffle.call_args.args[1], scale)
                self.assertTrue(torch.equal(prediction, bilinear_baseline(rgb, scale)))

    def test_scalar_residual_oracle_checks_borders_relu_phases_and_unclipped_output(self):
        for scale in (2, 4):
            for grid in ([[0.0]], [[1.0]], [[1.0, 0.0, 0.0, 0.25, 0.0]] * 3):
                height, width = len(grid), len(grid[0])
                with self.subTest(scale=scale, grid=grid):
                    model = Plain24R(scale)
                    rgb = torch.zeros(1, 3, height, width)
                    rgb[0, 0] = torch.tensor(grid)
                    features = grid
                    with torch.no_grad():
                        for conv in model.trunk[::2]:
                            conv.weight.zero_()
                            conv.bias.zero_()
                            conv.weight[0, 0].fill_(1)
                            conv.bias[0] = -0.5
                            features = [
                                [max(0.0, value - 0.5) for value in row]
                                for row in _replicated_sum(features)
                            ]
                        head_features = _replicated_sum(features)
                        residual = torch.empty(1, 3, height * scale, width * scale)
                        for channel, coefficient in enumerate((1 / 2048, -1 / 2048, 1 / 4096)):
                            for a in range(scale):
                                for b in range(scale):
                                    phase = channel * scale**2 + a * scale + b
                                    bias = (a * scale + b - (scale**2 - 1) / 2) / 16
                                    model.head.conv.weight[phase, 0].fill_(coefficient)
                                    model.head.conv.bias[phase] = bias
                                    for y in range(height):
                                        for x in range(width):
                                            residual[0, channel, scale * y + a, scale * x + b] = (
                                                coefficient * head_features[y][x] + bias
                                            )
                        expected = bilinear_baseline(rgb, scale) + residual
                        prediction = model(rgb)
                    torch.testing.assert_close(prediction, expected, rtol=0, atol=0)
                    self.assertLess(prediction.min().item(), 0)
                    if grid == [[1.0]]:
                        self.assertGreater(prediction.max().item(), 1)

    def test_first_head_update_unlocks_finite_nonzero_trunk_gradients(self):
        for scale in (2, 4):
            with self.subTest(scale=scale):
                model = Plain24R(scale)
                rgb = torch.linspace(0.05, 0.95, 2 * 3 * 3 * 5).reshape(2, 3, 3, 5)
                target = 0.6 * bilinear_baseline(rgb, scale)
                optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
                initial_trunk = [
                    parameter.detach().clone() for parameter in model.trunk.parameters()
                ]
                initial_head = [parameter.detach().clone() for parameter in model.head.parameters()]

                loss = (model(rgb) - target).square().mean()
                loss.backward()
                self.assertTrue(torch.isfinite(loss))
                for parameter in model.trunk.parameters():
                    self.assertIsNotNone(parameter.grad)
                    self.assertEqual(parameter.grad.count_nonzero().item(), 0)
                for parameter in model.head.parameters():
                    self.assertTrue(torch.isfinite(parameter.grad).all())
                    self.assertGreater(parameter.grad.count_nonzero().item(), 0)
                optimizer.step()
                for before, after in zip(initial_trunk, model.trunk.parameters(), strict=True):
                    self.assertTrue(torch.equal(before, after))
                for before, after in zip(initial_head, model.head.parameters(), strict=True):
                    self.assertFalse(torch.equal(before, after))

                optimizer.zero_grad(set_to_none=True)
                second_loss = (model(rgb) - target).square().mean()
                self.assertTrue(torch.isfinite(second_loss))
                second_loss.backward()
                for parameter in model.parameters():
                    self.assertTrue(torch.isfinite(parameter.grad).all())
                    self.assertGreater(parameter.grad.count_nonzero().item(), 0)
                optimizer.step()
                self.assertTrue(
                    any(
                        not torch.equal(before, after)
                        for before, after in zip(
                            initial_trunk, model.trunk.parameters(), strict=True
                        )
                    )
                )

    def test_noncontiguous_input_and_restored_state_keep_nonzero_predictions(self):
        for scale in (2, 4):
            with self.subTest(scale=scale):
                model = Plain24R(scale)
                with torch.no_grad():
                    model.head.conv.weight.normal_(std=0.01)
                    model.head.conv.bias.fill_(0.125)
                rgb = torch.rand(2, 3, 3, 5).transpose(-1, -2)
                self.assertFalse(rgb.is_contiguous())
                expected = model(rgb.contiguous())
                self.assertTrue(torch.equal(model(rgb), expected))
                self.assertFalse(torch.equal(expected, bilinear_baseline(rgb, scale)))
                serialized = json.loads(json.dumps(model.to_config(), allow_nan=False))
                restored = build_model(serialized)
                restored.load_state_dict(model.state_dict(), strict=True)
                self.assertTrue(torch.equal(restored(rgb), expected))
                for name, value in model.state_dict().items():
                    self.assertTrue(torch.equal(restored.state_dict()[name], value))

    def test_instances_own_independent_native_scale_parameters(self):
        models = [Plain24R(2), Plain24R(2), Plain24R(4)]
        pointers = [parameter.data_ptr() for model in models for parameter in model.parameters()]
        self.assertEqual(len(pointers), len(set(pointers)))
        original_second = models[1].trunk[0].weight.detach().clone()
        with torch.no_grad():
            models[0].trunk[0].weight.add_(1)
        self.assertTrue(torch.equal(models[1].trunk[0].weight, original_second))
        with self.assertRaises(RuntimeError):
            models[2].load_state_dict(models[0].state_dict(), strict=True)

    def test_scale_rejects_coercions_and_unsupported_values(self):
        class Scale(IntEnum):
            TWO = 2

        for scale in (True, False, None, "2", 2.0, 4.0, 0, 1, 3, -2, 8, Scale.TWO):
            for operation in (Plain24R, default_config):
                with self.subTest(scale=scale, operation=operation.__name__):
                    with self.assertRaises((TypeError, ValueError)):
                        operation(scale)
            record = default_config(2)
            record["scale"] = scale
            with self.subTest(scale=scale, operation="build_model"):
                with self.assertRaises((TypeError, ValueError)):
                    build_model(record)

    def test_input_structure_dtype_and_storage_mismatches_reject(self):
        cases = (
            torch.zeros(3, 3, 5),
            torch.zeros(1, 4, 3, 5),
            torch.zeros(0, 3, 3, 5),
            torch.zeros(1, 3, 0, 5),
            torch.zeros(1, 3, 3, 0),
            torch.zeros(1, 3, 3, 5, dtype=torch.float64),
            torch.zeros(1, 3, 3, 5, dtype=torch.float16),
            torch.zeros(1, 3, 3, 5, dtype=torch.int64),
            torch.zeros(1, 3, 3, 5).to_sparse(),
            torch.empty(1, 3, 3, 5, device="meta"),
        )
        model = Plain24R(2)
        for rgb in cases:
            with self.subTest(shape=tuple(rgb.shape), dtype=rgb.dtype, layout=rgb.layout):
                with self.assertRaises(ValueError):
                    model(rgb)
        for rgb in (None, [], {"rgb": [0]}, "image"):
            with self.subTest(value=rgb):
                with self.assertRaisesRegex(TypeError, "PyTorch tensor"):
                    model(rgb)

    def test_source_nonfinite_and_out_of_range_values_reject(self):
        for scale in (2, 4):
            model = Plain24R(scale)
            for value in (float("nan"), float("inf"), -float("inf"), -0.01, 1.01):
                rgb = torch.zeros(1, 3, 3, 5)
                rgb[0, 2, 1, 2] = value
                with self.subTest(scale=scale, value=value):
                    with self.assertRaises(ValueError):
                        model(rgb)

    def test_parameter_dtype_and_device_mismatches_reject_without_fallback(self):
        rgb = torch.rand(1, 3, 3, 5)
        for model in (Plain24R(2).double(), Plain24R(4).to("meta")):
            with self.subTest(scale=model.scale):
                with self.assertRaisesRegex(ValueError, "parameters"):
                    model(rgb)
        mixed = Plain24R(2)
        mixed.trunk[2].double()
        with self.assertRaisesRegex(ValueError, "FP32"):
            mixed(rgb)

    def test_repository_config_is_complete_and_directly_buildable(self):
        record = json.loads((ROOT / "configs/models/spatial_cnn.json").read_text())
        self.assertEqual(record, default_config(2))
        self.assertEqual(
            set(record),
            {"schema_version", "architecture", "protocol", "scale", "parameter_count", "settings"},
        )
        self.assertEqual(record["architecture"], "Plain24-R")
        self.assertEqual(record["protocol"], "ReplicateResidual-SDR-v1")
        self.assertEqual(record["settings"]["input"]["color_profile"], "linear_srgb_d65_sdr_v1")
        for scale, count, phases in ((2, 13692, 12), (4, 21504, 48)):
            with self.subTest(scale=scale):
                config = json.loads(json.dumps(default_config(scale), allow_nan=False))
                model = build_model(config)
                self.assertEqual(model.scale, scale)
                self.assertEqual(model.to_config(), config)
                self.assertEqual(config["parameter_count"], count)
                self.assertEqual(config["settings"]["reconstruction"]["head_channels"], phases)
                self.assertEqual(sum(parameter.numel() for parameter in model.parameters()), count)

    def test_config_copies_and_supplied_records_never_alias_model(self):
        record = default_config(2)
        original = deepcopy(record)
        model = build_model(record)
        record["settings"]["feature_channels"] = 32
        record["settings"]["input"]["range"][0] = -1.0
        exported = model.to_config()
        exported["settings"]["convolution"]["padding_mode"] = "reflect"
        exported["settings"]["input"]["range"][1] = 2.0
        self.assertEqual(default_config(2), original)
        self.assertEqual(model.to_config(), original)
        self.assertEqual(model.trunk[0].out_channels, 24)
        with torch.no_grad():
            model.head.conv.bias.fill_(1)
        self.assertEqual(model.to_config(), original)

    def test_config_rejects_changed_identity_architecture_or_contract(self):
        cases = (
            (("schema_version",), 2),
            (("schema_version",), True),
            (("architecture",), "Plain32-R"),
            (("protocol",), "other-protocol"),
            (("parameter_count",), 13691),
            (("parameter_count",), 13692.0),
            (("scale",), 4),  # Other scale-dependent fields remain 2x and must reject.
            (("settings", "input_channels"), 4),
            (("settings", "output_channels"), 4),
            (("settings", "feature_channels"), 32),
            (("settings", "trunk_convolutions"), 2),
            (("settings", "activation"), "gelu"),
            (("settings", "convolution", "kernel_size"), 1),
            (("settings", "convolution", "padding"), 0),
            (("settings", "convolution", "padding_mode"), "reflect"),
            (("settings", "convolution", "stride"), 2),
            (("settings", "convolution", "dilation"), 2),
            (("settings", "convolution", "groups"), 3),
            (("settings", "convolution", "bias"), False),
            (("settings", "convolution", "bias"), 1),
            (("settings", "initialization", "non_head_weights"), "kaiming_uniform"),
            (("settings", "initialization", "non_head_bias"), 1.0),
            (("settings", "initialization", "head_weights"), 0.01),
            (("settings", "initialization", "head_bias"), float("nan")),
            (("settings", "reconstruction", "head_channels"), 48),
            (("settings", "reconstruction", "pixel_shuffle_scale"), 4),
            (("settings", "reconstruction", "pixel_shuffle_stages"), 2),
            (("settings", "reconstruction", "baseline"), "bicubic"),
            (("settings", "reconstruction", "align_corners"), True),
            (("settings", "reconstruction", "antialias"), True),
            (("settings", "reconstruction", "baseline_additions"), 2),
            (("settings", "input", "layout"), "NHWC"),
            (("settings", "input", "dtype"), "float16"),
            (("settings", "input", "color_profile"), "encoded_srgb"),
            (("settings", "input", "range"), [-1.0, 1.0]),
            (("settings", "input", "range"), (0.0, 1.0)),
            (("settings", "input", "range"), [0.0, 1.0, 2.0]),
            (("settings", "input", "exposure"), 2.0),
            (("settings", "output_clamp"), True),
            (("settings", "normalization"), "batch_norm"),
            (("settings", "dropout"), True),
        )
        for path, value in cases:
            config = default_config(2)
            container = config
            for key in path[:-1]:
                container = container[key]
            container[path[-1]] = value
            rng_before = torch.get_rng_state()
            with self.subTest(path=path, value=value):
                with self.assertRaises((TypeError, ValueError)):
                    build_model(config)
                self.assertTrue(torch.equal(torch.get_rng_state(), rng_before))

    def test_config_rejects_missing_extra_and_wrong_container_fields(self):
        for path in ((), ("settings",), ("settings", "convolution"), ("settings", "input")):
            for change in ("missing", "extra", "wrong_container"):
                config = default_config(2)
                container = config
                for key in path:
                    container = container[key]
                if change == "missing":
                    container.pop(next(iter(container)))
                elif change == "extra":
                    container["unrecognized"] = 1
                elif path:
                    parent = config
                    for key in path[:-1]:
                        parent = parent[key]
                    parent[path[-1]] = []
                else:
                    config = []
                with self.subTest(path=path, change=change):
                    with self.assertRaises((TypeError, ValueError)):
                        build_model(config)
        missing_scale = default_config(2)
        del missing_scale["scale"]
        with self.assertRaisesRegex(ValueError, "scale"):
            build_model(missing_scale)
        for config in (None, "{}", [], 2):
            with self.subTest(config=config):
                with self.assertRaisesRegex(TypeError, "JSON object"):
                    build_model(config)


if __name__ == "__main__":
    unittest.main()
