"""Original CPU fixtures; four tiny SGD updates verify plumbing, not quality."""

import builtins
from copy import deepcopy
from enum import IntEnum
import importlib.util
import io
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "src/repixel/models/experimental/window_transformer.py"
TORCH_AVAILABLE = importlib.util.find_spec("torch") is not None

if TORCH_AVAILABLE:
    import torch

    from repixel.models.experimental.window_transformer import (
        Window16x2W4R,
        _partition,
        allocation_plan,
        build_model,
        default_config,
    )
    from repixel.models.spatial.upsampling import bilinear_baseline, pixel_shuffle


class OptionalDependencyTests(unittest.TestCase):
    def test_missing_torch_error_and_unrelated_import_failure(self):
        original_import = builtins.__import__
        for missing in ("torch", "broken_torch_dependency"):

            def without_torch(name, *args, **kwargs):
                if name == "torch":
                    raise ModuleNotFoundError("fixture import failure", name=missing)
                return original_import(name, *args, **kwargs)

            with self.subTest(missing=missing), patch("builtins.__import__", without_torch):
                if missing == "torch":
                    with self.assertRaisesRegex(ImportError, r"optional PyTorch.*repixel\[train\]"):
                        runpy.run_path(str(MODULE_PATH))
                else:
                    with self.assertRaises(ModuleNotFoundError) as caught:
                        runpy.run_path(str(MODULE_PATH))
                    self.assertEqual(caught.exception.name, missing)


@unittest.skipUnless(TORCH_AVAILABLE, "optional PyTorch absent; neural checks unavailable")
class WindowTransformerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def setUp(self):
        self.rng_state = torch.get_rng_state()
        torch.random.default_generator.manual_seed(43)

    def tearDown(self):
        torch.set_rng_state(self.rng_state)

    def test_exact_counts_and_fixed_structure(self):
        for scale, count in ((2, 9152), (4, 14372)):
            with self.subTest(scale=scale):
                model = Window16x2W4R(scale)
                self.assertEqual(sum(p.numel() for p in model.parameters()), count)
                self.assertEqual(default_config(scale)["parameter_count"], count)
                self.assertEqual(len(model.blocks), 2)
                self.assertEqual(sum(p.numel() for p in model.blocks[0].parameters()), 2322)
                self.assertEqual(sum(p.numel() for p in model.stem.parameters()), 448)
                self.assertEqual(sum(p.numel() for p in model.fusion.parameters()), 2320)
                self.assertEqual(model.head.conv.weight.count_nonzero().item(), 0)
                self.assertEqual(model.head.conv.bias.count_nonzero().item(), 0)
                for block in model.blocks:
                    self.assertEqual(block.attention.relative_bias.shape, (49, 2))
                    self.assertEqual(block.attention.relative_bias.count_nonzero().item(), 0)
                    self.assertEqual(block.attention.relative_index.min().item(), 0)
                    self.assertEqual(block.attention.relative_index.max().item(), 48)
                    self.assertEqual(block.norm1.eps, 1e-5)
                for conv in (model.stem, model.fusion, model.head.conv):
                    self.assertEqual(conv.padding_mode, "replicate")
                    self.assertEqual(conv.kernel_size, (3, 3))

    def test_tiny_odd_and_window_boundary_shapes_baseline_and_finite_gradients(self):
        shapes = ((1, 1), (1, 5), (5, 1), (3, 3), (4, 4), (4, 5), (5, 4), (7, 9), (8, 8))
        for scale in (2, 4):
            model = Window16x2W4R(scale)
            for height, width in shapes:
                with self.subTest(scale=scale, height=height, width=width):
                    rgb = torch.linspace(0, 1, 6 * height * width).reshape(2, 3, height, width)
                    rgb.requires_grad_()
                    model.zero_grad(set_to_none=True)
                    prediction = model(rgb)
                    self.assertEqual(prediction.shape, (2, 3, height * scale, width * scale))
                    self.assertTrue(torch.equal(prediction, bilinear_baseline(rgb, scale)))
                    prediction.square().mean().backward()
                    self.assertTrue(torch.isfinite(rgb.grad).all())
                    for parameter in model.parameters():
                        self.assertIsNotNone(parameter.grad)
                        self.assertTrue(torch.isfinite(parameter.grad).all())

    def test_head_update_opens_nonzero_attention_and_mlp_gradient_paths(self):
        for scale in (2, 4):
            with self.subTest(scale=scale):
                model = Window16x2W4R(scale)
                rgb = torch.linspace(0.05, 0.95, 3 * 5 * 7).reshape(1, 3, 5, 7)
                target = torch.full((1, 3, scale * 5, scale * 7), 0.25)
                optimizer = torch.optim.SGD(model.parameters(), lr=1e-3)
                for step in range(2):
                    optimizer.zero_grad(set_to_none=True)
                    loss = (model(rgb) - target).square().mean()
                    self.assertTrue(torch.isfinite(loss))
                    loss.backward()
                    for name, parameter in model.named_parameters():
                        self.assertTrue(torch.isfinite(parameter.grad).all(), name)
                        magnitude = parameter.grad.abs().sum().item()
                        if step == 0 and not name.startswith("head."):
                            self.assertEqual(magnitude, 0, name)
                        if step == 1:
                            self.assertGreater(magnitude, 0, name)
                    optimizer.step()
                self.assertFalse(torch.equal(model(rgb), bilinear_baseline(rgb, scale)))

    def test_padding_mask_isolates_keys_and_zeroes_queries_and_gradients(self):
        attention = Window16x2W4R(2).blocks[0].attention
        tokens = torch.randn(2, 16, 16, requires_grad=True)
        valid = torch.zeros(2, 16, dtype=torch.bool)
        valid[0, :7] = True
        valid[1, [0, 4, 8, 12]] = True
        changed = tokens.detach().clone()
        changed[~valid] = torch.randn_like(changed[~valid]) * 1000
        original_output = attention(tokens, valid)
        changed_output = attention(changed, valid)
        self.assertTrue(torch.equal(original_output[valid], changed_output[valid]))
        self.assertEqual(original_output[~valid].count_nonzero().item(), 0)
        original_output.square().sum().backward()
        self.assertEqual(tokens.grad[~valid].count_nonzero().item(), 0)
        self.assertGreater(tokens.grad[valid].abs().sum().item(), 0)
        self.assertTrue(torch.isfinite(tokens.grad).all())

    def test_attention_isolates_windows_and_has_no_cyclic_wrap(self):
        attention = Window16x2W4R(2).blocks[0].attention
        grid = torch.randn(1, 16, 4, 8, requires_grad=True)
        tokens = _partition(grid)
        valid = torch.ones(2, 16, dtype=torch.bool)
        output = attention(tokens, valid)
        changed = tokens.detach().clone()
        changed[1] += 25
        other = attention(changed, valid)
        self.assertTrue(torch.equal(output[0], other[0]))
        self.assertFalse(torch.equal(output[1], other[1]))
        output[0].sum().backward()
        self.assertGreater(grid.grad[:, :, :, :4].abs().sum().item(), 0)
        self.assertEqual(grid.grad[:, :, :, 4:].count_nonzero().item(), 0)

    def test_attention_mask_has_independent_uniform_mean_oracle(self):
        attention = Window16x2W4R(2).blocks[0].attention
        with torch.no_grad():
            attention.qkv.weight.zero_()
            attention.qkv.bias.zero_()
            attention.qkv.weight[32:] = torch.eye(16)
            attention.projection.weight.copy_(torch.eye(16))
            attention.projection.bias.zero_()
        tokens = torch.arange(16 * 16, dtype=torch.float32).reshape(1, 16, 16) / 256
        valid = torch.zeros(1, 16, dtype=torch.bool)
        valid[0, [0, 3, 15]] = True
        output = attention(tokens, valid)
        expected = (tokens[0, 0] + tokens[0, 3] + tokens[0, 15]) / 3
        for index in (0, 3, 15):
            torch.testing.assert_close(output[0, index], expected, rtol=1e-6, atol=1e-7)
        self.assertEqual(output[~valid].count_nonzero().item(), 0)

    def test_all_invalid_or_malformed_attention_mask_rejects(self):
        attention = Window16x2W4R(2).blocks[0].attention
        tokens = torch.zeros(1, 16, 16)
        for valid in (torch.zeros(1, 16, dtype=torch.bool), torch.ones(1, 16), torch.ones(1, 15)):
            with self.subTest(shape=valid.shape, dtype=valid.dtype), self.assertRaises(ValueError):
                attention(tokens, valid)

    def test_partition_order_and_actual_padding_mask(self):
        grid = torch.arange(32, dtype=torch.float32).reshape(1, 1, 4, 8)
        tokens = _partition(grid)
        self.assertEqual(
            tokens[0, :, 0].tolist(), [0, 1, 2, 3, 8, 9, 10, 11, 16, 17, 18, 19, 24, 25, 26, 27]
        )
        model = Window16x2W4R(2)
        seen = []

        def capture(module, args):
            seen.append(args[1].clone())

        hook = model.blocks[0].register_forward_pre_hook(capture)
        try:
            model(torch.rand(1, 3, 3, 5))
        finally:
            hook.remove()
        self.assertEqual(seen[0].sum(dim=1).tolist(), [12, 3])
        self.assertEqual(seen[0][1].nonzero().flatten().tolist(), [0, 4, 8])

    def test_one_baseline_and_one_native_shuffle_and_unclipped_output(self):
        for scale in (2, 4):
            model = Window16x2W4R(scale)
            with torch.no_grad():
                model.head.conv.bias.fill_(1.25)
            rgb = torch.full((1, 3, 3, 5), 0.5)
            with (
                patch(
                    "repixel.models.spatial.upsampling.bilinear_baseline", wraps=bilinear_baseline
                ) as baseline,
                patch(
                    "repixel.models.spatial.upsampling.pixel_shuffle", wraps=pixel_shuffle
                ) as shuffle,
            ):
                output = model(rgb)
            self.assertEqual(baseline.call_count, 1)
            self.assertEqual(shuffle.call_count, 1)
            self.assertEqual(shuffle.call_args.args[1], scale)
            self.assertTrue(torch.equal(output, torch.full_like(output, 1.75)))

    def test_limits_and_exact_score_memory_accounting(self):
        plan = allocation_plan(1, 128, 128, 4)
        self.assertEqual(plan["windows"], 1024)
        self.assertEqual(plan["score_elements_per_block"], 1024 * 2 * 16 * 16)
        self.assertEqual(plan["score_bytes_per_tensor"], 2097152)
        self.assertEqual(plan["output_elements"], 786432)
        self.assertEqual(allocation_plan(4, 64, 64, 2)["input_pixels"], 16384)
        self.assertEqual(allocation_plan(1, 1, 1, 2)["padded_pixels"], 16)
        for shape, error in (
            ((5, 1, 1), "batch"),
            ((1, 1, 257), "side"),
            ((1, 129, 129), "input pixels"),
            ((1, 127, 129), "padded pixels"),
        ):
            with self.subTest(shape=shape), self.assertRaisesRegex(ValueError, error):
                allocation_plan(*shape, 2)
        for args in ((True, 1, 1, 2), (1, 0, 1, 2), (1, 1, 1, 3), (1, 1, 1, 2.0)):
            with self.subTest(args=args), self.assertRaises((TypeError, ValueError)):
                allocation_plan(*args)

    def test_limits_reject_before_stem_or_value_scan(self):
        model = Window16x2W4R(4)
        for shape in ((5, 3, 1, 1), (1, 3, 1, 257), (1, 3, 129, 129), (1, 3, 127, 129)):
            rgb = torch.zeros(1).expand(shape)
            with self.subTest(shape=shape), patch.object(model.stem, "forward") as stem:
                with patch("torch.isfinite") as finite, self.assertRaises(ValueError):
                    model(rgb)
                stem.assert_not_called()
                finite.assert_not_called()

    def test_bad_inputs_reject(self):
        model = Window16x2W4R(2)
        inputs = [
            None,
            torch.zeros(3, 4, 4),
            torch.zeros(0, 3, 4, 4),
            torch.zeros(1, 4, 4, 4),
            torch.zeros(1, 3, 4, 4, dtype=torch.float64),
            torch.zeros(1, 3, 4, 4, device="meta"),
        ]
        for value in (float("nan"), float("inf"), -0.01, 1.01):
            inputs.append(torch.full((1, 3, 2, 2), value))
        for index, rgb in enumerate(inputs):
            with self.subTest(index=index), self.assertRaises((TypeError, ValueError)):
                model(rgb)
        model.double()
        with self.assertRaisesRegex(ValueError, "parameters"):
            model(torch.zeros(1, 3, 2, 2))

    def test_config_exact_roundtrip_freshness_and_experiment_budget(self):
        record = json.loads((ROOT / "configs/experiments/window_transformer.json").read_text())
        for scale in (2, 4):
            config = default_config(scale)
            model = build_model(json.loads(json.dumps(config)))
            self.assertEqual(model.to_config(), config)
            self.assertEqual(record["models"][str(scale)], config)
            config["settings"]["input"]["range"][0] = -1.0
            self.assertEqual(model.to_config()["settings"]["input"]["range"], [0.0, 1.0])
        self.assertEqual(record["promotion"]["status"], "blocked_pending_comparative_evidence")
        self.assertEqual(record["comparison_budget"]["max_parameters_per_model"], 24576)
        self.assertEqual(record["comparison_budget"]["max_updates_per_model_scale_seed"], 32)

    def test_config_rejections_do_not_consume_rng(self):
        class IntegerScale(IntEnum):
            TWO = 2

        for scale in (True, 2.0, "2", IntegerScale.TWO, 0, 1, 3, 8):
            for builder in (default_config, Window16x2W4R):
                with (
                    self.subTest(scale=scale, builder=builder.__name__),
                    self.assertRaises((TypeError, ValueError)),
                ):
                    builder(scale)
        base = default_config(2)
        invalid = [
            None,
            {},
            {**base, "extra": 1},
            {**base, "parameter_count": 1},
            {**base, "architecture": "Res16x3-R"},
            {**base, "schema_version": True},
        ]
        for field, value in (
            ("window_size", 8),
            ("window_shift", 2),
            ("dropout", 0),
            ("residual_scaling", 1),
            ("limits", {}),
        ):
            config = deepcopy(base)
            config["settings"][field] = value
            invalid.append(config)
        for config in invalid:
            rng = torch.get_rng_state().clone()
            with self.assertRaises((TypeError, ValueError)):
                build_model(config)
            self.assertTrue(torch.equal(torch.get_rng_state(), rng))

    def test_cpu_fp32_construction_ignores_changed_global_defaults(self):
        previous = torch.get_default_dtype()
        try:
            torch.set_default_dtype(torch.float64)
            with torch.device("meta"):
                model = build_model(default_config(4))
            for parameter in model.parameters():
                self.assertEqual(parameter.dtype, torch.float32)
                self.assertEqual(parameter.device.type, "cpu")
            for buffer in model.buffers():
                self.assertEqual(buffer.device.type, "cpu")
        finally:
            torch.set_default_dtype(previous)

    def test_nonzero_state_dict_roundtrip_both_scales(self):
        for scale in (2, 4):
            model = Window16x2W4R(scale)
            with torch.no_grad():
                model.head.conv.weight.normal_(std=0.01)
                model.blocks[0].attention.relative_bias.normal_(std=0.02)
            rgb = torch.rand(1, 3, 5, 9)
            expected = model(rgb).detach()
            stream = io.BytesIO()
            torch.save(model.state_dict(), stream)
            stream.seek(0)
            restored = build_model(model.to_config())
            restored.load_state_dict(torch.load(stream, weights_only=True), strict=True)
            self.assertTrue(torch.equal(expected, restored(rgb)))
            self.assertNotEqual(model.stem.weight.data_ptr(), restored.stem.weight.data_ptr())


if __name__ == "__main__":
    unittest.main()
