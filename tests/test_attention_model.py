"""Original bounded CPU fixtures; these checks make no image-quality claim."""

import builtins
import copy
import importlib.util
import json
import math
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "src/repixel/models/experimental/attention.py"
TORCH_AVAILABLE = importlib.util.find_spec("torch") is not None
if TORCH_AVAILABLE:
    import torch
    from torch import nn

    from repixel.models.experimental.attention import (
        LightweightAttentionSR,
        build_model,
        default_config,
        estimate_cost,
    )
    from repixel.models.spatial.residual import Res16x3R
    from repixel.models.spatial.upsampling import bilinear_baseline


def _walk(value, path=()):
    yield path, value
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _walk(item, (*path, key))
    elif isinstance(value, list):
        for key, item in enumerate(value):
            yield from _walk(item, (*path, key))


def _at_path(value, path):
    for key in path:
        value = value[key]
    return value


class OptionalDependencyTests(unittest.TestCase):
    def test_missing_torch_error_is_actionable_and_nested_errors_survive(self):
        original_import = builtins.__import__
        for dependency in ("torch", "broken_torch_dependency"):

            def unavailable(name, *args, **kwargs):
                if name == "torch":
                    raise ModuleNotFoundError("Unavailable", name=dependency)
                return original_import(name, *args, **kwargs)

            with self.subTest(dependency=dependency):
                with patch("builtins.__import__", side_effect=unavailable):
                    if dependency == "torch":
                        with self.assertRaisesRegex(
                            ImportError, r"optional PyTorch.*repixel\[train\]"
                        ):
                            runpy.run_path(str(MODULE_PATH))
                    else:
                        with self.assertRaises(ModuleNotFoundError) as caught:
                            runpy.run_path(str(MODULE_PATH))
                        self.assertEqual(caught.exception.name, dependency)


@unittest.skipUnless(TORCH_AVAILABLE, "optional PyTorch absent")
class AttentionModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def setUp(self):
        self.rng = torch.get_rng_state()
        torch.manual_seed(42)

    def tearDown(self):
        torch.set_rng_state(self.rng)

    def test_shapes_exact_initial_baseline_and_finite_input_gradients(self):
        for scale in (2, 4):
            for attention in (False, True):
                model = LightweightAttentionSR(scale, attention=attention)
                for height, width in ((1, 1), (1, 7), (7, 1), (5, 7), (8, 8), (9, 9), (17, 19)):
                    with self.subTest(scale=scale, attention=attention, shape=(height, width)):
                        rgb = torch.rand(2, 3, height, width, requires_grad=True)
                        result = model(rgb)
                        self.assertEqual(result.shape, (2, 3, scale * height, scale * width))
                        self.assertTrue(torch.equal(result, bilinear_baseline(rgb, scale)))
                        self.assertTrue(torch.isfinite(result).all())
                        gradient = torch.autograd.grad(result.sum(), rgb)[0]
                        self.assertTrue(torch.isfinite(gradient).all())
                        self.assertGreater(float(gradient.abs().sum()), 0)

    def test_parameter_accounting_geometry_and_storage(self):
        for scale in (2, 4):
            for attention in (False, True):
                with self.subTest(scale=scale, attention=attention):
                    model = LightweightAttentionSR(scale, attention=attention)
                    count = (16108 if scale == 2 else 21328) + (444 if attention else 0)
                    self.assertEqual(sum(p.numel() for p in model.parameters()), count)
                    self.assertEqual(model.to_config()["parameter_count"], count)
                    self.assertEqual(len(model.blocks), 3)
                    self.assertEqual(len(model.gates), 3)
                    self.assertEqual(
                        sum(p.numel() for p in model.gates.parameters()), 444 if attention else 0
                    )
                    convs = [m for m in model.modules() if isinstance(m, nn.Conv2d)]
                    self.assertEqual(len(convs), 8)
                    for conv in convs:
                        self.assertEqual(conv.padding_mode, "replicate")
                        self.assertEqual(conv.kernel_size, (3, 3))
                        self.assertEqual(conv.stride, (1, 1))
                        self.assertEqual(conv.groups, 1)
                    self.assertEqual(model.head.conv.out_channels, 3 * scale**2)
                    params = list(model.parameters())
                    self.assertEqual(len({p.data_ptr() for p in params}), len(params))
                    self.assertFalse(list(model.buffers()))
                    self.assertEqual(int(torch.count_nonzero(model.head.conv.weight)), 0)
                    for name, parameter in model.named_parameters():
                        if name.endswith("bias"):
                            self.assertEqual(int(torch.count_nonzero(parameter)), 0)

    def test_gate_formula_matches_independent_scalar_linear_reference(self):
        model = LightweightAttentionSR(2)
        gate = model.gates[0]
        features = torch.linspace(-0.3, 0.8, 2 * 16 * 3 * 5).reshape(2, 16, 3, 5)
        with torch.no_grad():
            gate.expand.weight.uniform_(-0.1, 0.1)
            gate.expand.bias.uniform_(-0.1, 0.1)
        result = gate(features)
        expected = torch.empty_like(features)
        for batch in range(2):
            means = [sum(float(v) for v in features[batch, c].flatten()) / 15 for c in range(16)]
            hidden = [
                max(
                    0.0,
                    sum(float(gate.reduce.weight[j, c].detach()) * means[c] for c in range(16))
                    + float(gate.reduce.bias[j].detach()),
                )
                for j in range(4)
            ]
            for c in range(16):
                logit = sum(
                    float(gate.expand.weight[c, j].detach()) * hidden[j] for j in range(4)
                ) + float(gate.expand.bias[c].detach())
                expected[batch, c] = features[batch, c] * (2.0 / (1.0 + math.exp(-logit)))
        torch.testing.assert_close(result, expected, rtol=1e-6, atol=1e-7)

    def test_ablation_isolates_only_gates_and_common_rng_initialization(self):
        for scale in (2, 4):
            with self.subTest(scale=scale):
                torch.manual_seed(42)
                enabled = LightweightAttentionSR(scale)
                torch.manual_seed(42)
                disabled = LightweightAttentionSR(scale, attention=False)
                common = disabled.state_dict()
                for name, tensor in common.items():
                    self.assertTrue(torch.equal(tensor, enabled.state_dict()[name]), name)
                self.assertEqual(
                    set(enabled.state_dict()) - set(common),
                    {
                        f"gates.{i}.{layer}.{param}"
                        for i in range(3)
                        for layer in ("reduce", "expand")
                        for param in ("weight", "bias")
                    },
                )
                rgb = torch.rand(1, 3, 5, 7)
                with torch.no_grad():
                    enabled.head.conv.weight.normal_(0, 0.01)
                    disabled.head.load_state_dict(enabled.head.state_dict())
                self.assertTrue(torch.equal(enabled(rgb), disabled(rgb)))
                with torch.no_grad():
                    enabled.gates[0].expand.bias.fill_(math.log(3))
                self.assertFalse(torch.equal(enabled(rgb), disabled(rgb)))
                self.assertTrue(all(isinstance(gate, nn.Identity) for gate in disabled.gates))
                self.assertNotEqual(
                    enabled.to_config()["architecture"], disabled.to_config()["architecture"]
                )

    def test_no_attention_matches_accepted_residual_trunk_when_weights_copied(self):
        candidate = LightweightAttentionSR(4, attention=False)
        reference = Res16x3R(4)
        with torch.no_grad():
            candidate.head.conv.weight.normal_(0, 0.01)
        reference.load_state_dict(candidate.state_dict(), strict=True)
        rgb = torch.rand(1, 3, 5, 7)
        self.assertTrue(torch.equal(candidate(rgb), reference(rgb)))

    def test_real_updates_open_zero_head_then_gate_and_trunk_gradients(self):
        # Three updates per variant/scale: 12 actual tiny SGD steps total.
        for scale in (2, 4):
            for attention in (False, True):
                with self.subTest(scale=scale, attention=attention):
                    torch.manual_seed(42)
                    model = LightweightAttentionSR(scale, attention=attention)
                    rgb = torch.rand(2, 3, 5, 7)
                    optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
                    for step in range(3):
                        optimizer.zero_grad(set_to_none=True)
                        model(rgb).square().mean().backward()
                        for name, parameter in model.named_parameters():
                            self.assertIsNotNone(parameter.grad, name)
                            self.assertTrue(torch.isfinite(parameter.grad).all(), name)
                        if step == 0:
                            self.assertEqual(float(model.stem.weight.grad.abs().sum()), 0)
                            self.assertGreater(float(model.head.conv.weight.grad.abs().sum()), 0)
                        if step >= 1:
                            self.assertGreater(float(model.stem.weight.grad.abs().sum()), 0)
                            for block in model.blocks:
                                self.assertGreater(float(block.conv1.weight.grad.abs().sum()), 0)
                                self.assertGreater(float(block.conv2.weight.grad.abs().sum()), 0)
                            if attention:
                                for gate in model.gates:
                                    self.assertGreater(
                                        float(gate.expand.weight.grad.abs().sum()), 0
                                    )
                        if step == 2 and attention:
                            for gate in model.gates:
                                self.assertGreater(float(gate.reduce.weight.grad.abs().sum()), 0)
                        optimizer.step()
                    self.assertTrue(torch.isfinite(model(rgb)).all())
                    restored = build_model(json.loads(json.dumps(model.to_config())))
                    restored.load_state_dict(model.state_dict(), strict=True)
                    self.assertTrue(torch.equal(restored(rgb), model(rgb)))

    def test_complete_config_roundtrip_freshness_and_cross_variant_rejection(self):
        for scale in (2, 4):
            for attention in (False, True):
                config = default_config(scale, attention=attention)
                model = build_model(json.loads(json.dumps(config)))
                self.assertEqual(model.to_config(), config)
                config["settings"]["input"]["range"][0] = -1.0
                self.assertEqual(model.to_config()["settings"]["input"]["range"], [0.0, 1.0])
                recipe = model.to_config()
                recipe["attention"] = not attention
                with self.assertRaises(ValueError):
                    build_model(recipe)

    def test_every_config_field_is_strict_before_rng_consumption(self):
        original = default_config(2)
        for path, value in _walk(original):
            modifications = []
            if isinstance(value, dict):
                extra = copy.deepcopy(original)
                _at_path(extra, path)["unexpected"] = None
                modifications.append(extra)
                for key in value:
                    missing = copy.deepcopy(original)
                    del _at_path(missing, path)[key]
                    modifications.append(missing)
            elif path:
                changed = copy.deepcopy(original)
                replacements = {
                    bool: 1,
                    int: float(value) if type(value) is int else None,
                    float: 0,
                    str: "unknown",
                    type(None): False,
                    list: tuple(value) if isinstance(value, list) else None,
                }
                _at_path(changed, path[:-1])[path[-1]] = replacements[type(value)]
                modifications.append(changed)
            for malformed in modifications:
                with self.subTest(path=path):
                    before = torch.get_rng_state().clone()
                    with self.assertRaises((TypeError, ValueError)):
                        build_model(malformed)
                    self.assertTrue(torch.equal(before, torch.get_rng_state()))

    def test_constructor_rejects_coercions_and_unsupported_scale(self):
        for scale in (True, False, 2.0, "2", None, 1, 3, -2):
            with self.subTest(scale=scale), self.assertRaises((TypeError, ValueError)):
                LightweightAttentionSR(scale)
        for attention in (0, 1, "true", None):
            with self.subTest(attention=attention), self.assertRaises(TypeError):
                default_config(2, attention=attention)

    def test_constructor_forces_cpu_fp32_under_changed_defaults(self):
        previous = torch.get_default_dtype()
        try:
            torch.set_default_dtype(torch.float64)
            with torch.device("meta"):
                model = LightweightAttentionSR(2)
            for parameter in model.parameters():
                self.assertEqual(parameter.dtype, torch.float32)
                self.assertEqual(parameter.device.type, "cpu")
        finally:
            torch.set_default_dtype(previous)

    def test_invalid_inputs_reject_before_trunk(self):
        model = LightweightAttentionSR(4)
        values = [
            None,
            torch.zeros(3, 2, 2),
            torch.zeros(0, 3, 2, 2),
            torch.zeros(1, 1, 2, 2),
            torch.zeros(1, 3, 2, 2, dtype=torch.float64),
            torch.full((1, 3, 2, 2), float("nan")),
            torch.full((1, 3, 2, 2), float("inf")),
            torch.full((1, 3, 2, 2), -0.1),
            torch.full((1, 3, 2, 2), 1.1),
            torch.zeros(1, 3, 1, 1, device="meta"),
            torch.zeros(1, 3, 2, 2).to_sparse(),
            torch.zeros(1, 3, 257, 256),
        ]
        with patch.object(model.stem, "forward", side_effect=AssertionError("trunk executed")):
            for value in values:
                with (
                    self.subTest(value=str(type(value))),
                    self.assertRaises((TypeError, ValueError)),
                ):
                    model(value)
        model.double()
        with self.assertRaisesRegex(ValueError, "parameters must be FP32"):
            model(torch.zeros(1, 3, 1, 1))

    def test_batch_limit_and_cost_reject_before_allocating_large_features(self):
        model = LightweightAttentionSR(2)
        with patch.object(model.stem, "forward", side_effect=AssertionError("trunk executed")):
            with self.assertRaisesRegex(ValueError, "pixel limits"):
                model(torch.zeros(5, 3, 256, 256))
        for kwargs in (
            {"batch": True, "height": 1, "width": 1},
            {"batch": 1, "height": 0, "width": 1},
            {"batch": 1, "height": 512, "width": 513},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises((TypeError, ValueError)):
                estimate_cost(default_config(2), **kwargs)

    def test_cost_arithmetic_against_independent_parameter_and_layer_counts(self):
        for scale in (2, 4):
            for attention in (False, True):
                model = LightweightAttentionSR(scale, attention=attention)
                result = estimate_cost(model.to_config(), batch=2, height=5, width=7)
                conv_weights = sum(
                    m.weight.numel() for m in model.modules() if isinstance(m, nn.Conv2d)
                )
                dense_weights = sum(
                    m.weight.numel() for m in model.modules() if isinstance(m, nn.Linear)
                )
                self.assertEqual(result["convolution_macs"], 70 * conv_weights)
                self.assertEqual(result["gate_dense_macs"], 2 * dense_weights)
                self.assertEqual(
                    result["parameter_bytes_fp32"],
                    sum(p.numel() * p.element_size() for p in model.parameters()),
                )
                self.assertEqual(result["gate_pool_additions"], 3264 if attention else 0)
                self.assertEqual(result["gate_feature_multiplications"], 3360 if attention else 0)
                self.assertEqual(result["one_lr_feature_tensor_bytes_fp32"], 4480)
                self.assertEqual(result["one_rgb_output_tensor_bytes_fp32"], 840 * scale**2)
                self.assertEqual(
                    result["one_gate_weight_tensor_bytes_fp32"], 128 if attention else 0
                )
                self.assertIn("not_runtime", result["kind"])

    def test_global_pooling_is_per_sample_and_uses_unpadded_original_pixels(self):
        gate = LightweightAttentionSR(2).gates[0]
        with torch.no_grad():
            gate.reduce.weight.fill_(1 / 16)
            gate.expand.weight.fill_(1 / 4)
        features = torch.cat((torch.zeros(1, 16, 1, 3), torch.ones(1, 16, 1, 3)), dim=0)
        result = gate(features)
        for index in range(2):
            self.assertTrue(
                torch.equal(result[index : index + 1], gate(features[index : index + 1]))
            )
        # Entire-image statistics differ from ordinary independent tiles.
        mixed = torch.cat((torch.ones(1, 16, 1, 1), torch.zeros(1, 16, 1, 2)), dim=3)
        self.assertFalse(torch.equal(gate(mixed)[..., :1], gate(mixed[..., :1])))

    def test_output_is_unclipped_and_strided_input_supported(self):
        model = LightweightAttentionSR(2)
        with torch.no_grad():
            model.head.conv.bias.fill_(2)
        rgb = torch.zeros(1, 3, 3, 5).transpose(2, 3)
        self.assertFalse(rgb.is_contiguous())
        self.assertTrue(torch.equal(model(rgb), torch.full((1, 3, 10, 6), 2.0)))

    def test_experiment_config_contains_four_exact_variants_and_bounded_protocol(self):
        document = json.loads((ROOT / "configs/experiments/attention.json").read_text())
        self.assertEqual(len(document["models"]), 4)
        for config in document["models"]:
            self.assertEqual(build_model(config).to_config(), config)
        self.assertEqual(document["measurement_protocol"]["warmups_per_variant"], 5)
        self.assertEqual(document["measurement_protocol"]["timed_iterations_per_variant"], 20)
        self.assertEqual(document["training_quality_run"], "not_executed")


if __name__ == "__main__":
    unittest.main()
