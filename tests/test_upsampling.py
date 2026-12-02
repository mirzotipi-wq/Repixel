"""Original fixtures for selected spatial operators, plus an opt-in CPU timing.

Run ``python tests/test_upsampling.py --benchmark`` for bounded operator timings;
ordinary test collection does not run a benchmark or access a GPU.
"""

import builtins
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import resource
import runpy
import statistics
import sys
import time
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "src/repixel/models/spatial/upsampling.py"
TORCH_AVAILABLE = importlib.util.find_spec("torch") is not None

if TORCH_AVAILABLE:
    import torch

    from repixel.models.spatial.upsampling import (
        PROTOCOL_ID,
        ResidualReconstructionHead,
        bilinear_baseline,
        make_conv3x3,
        pixel_shuffle,
        validate_scale,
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


@unittest.skipUnless(TORCH_AVAILABLE, "optional PyTorch is absent; CPU neural checks unavailable")
class UpsamplingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def setUp(self):
        self.rng_state = torch.get_rng_state()
        torch.random.default_generator.manual_seed(33)

    def tearDown(self):
        torch.set_rng_state(self.rng_state)

    def test_scale_contract_rejects_coercions_and_non_native_values(self):
        self.assertEqual(PROTOCOL_ID, "ReplicateResidual-SDR-v1")
        for scale in (2, 4):
            self.assertEqual(validate_scale(scale), scale)
        for scale in (True, False, None, "2", 2.0, 4.0, 0, 1, 3, -2, 8):
            for operation in (
                lambda: validate_scale(scale),
                lambda: bilinear_baseline(None, scale),
                lambda: pixel_shuffle(None, scale),
                lambda: ResidualReconstructionHead(1, scale),
            ):
                with self.subTest(scale=scale), self.assertRaises((TypeError, ValueError)):
                    operation()

    def test_handwritten_shuffle_fixtures_at_both_scales(self):
        phases2 = torch.tensor(
            [[[[0, 1]], [[10, 11]], [[20, 21]], [[30, 31]]]], dtype=torch.float32
        )
        expected2 = torch.tensor([[[[0, 10, 1, 11], [20, 30, 21, 31]]]], dtype=torch.float32)
        self.assertTrue(torch.equal(pixel_shuffle(phases2, 2), expected2))
        phases4 = torch.arange(16, dtype=torch.float32).reshape(1, 16, 1, 1)
        expected4 = torch.tensor(
            [[[[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11], [12, 13, 14, 15]]]],
            dtype=torch.float32,
        )
        self.assertTrue(torch.equal(pixel_shuffle(phases4, 4), expected4))

    def test_shuffle_channels_batches_and_odd_spatial_coordinates(self):
        for scale in (2, 4):
            shape = (2, 3 * scale**2, 3, 5)
            features = torch.arange(math.prod(shape), dtype=torch.float32).reshape(shape) - 500
            result = pixel_shuffle(features, scale)
            expected = torch.empty(2, 3, 3 * scale, 5 * scale)
            # Scalar indexing is independent of Torch shuffle/reshape/permute.
            for n in range(2):
                for c in range(3):
                    for y in range(3):
                        for x in range(5):
                            for a in range(scale):
                                for b in range(scale):
                                    expected[n, c, scale * y + a, scale * x + b] = features[
                                        n, c * scale**2 + a * scale + b, y, x
                                    ]
            with self.subTest(scale=scale):
                self.assertTrue(torch.equal(result, expected))
                transposed = features.transpose(-1, -2)
                self.assertFalse(transposed.is_contiguous())
                torch.testing.assert_close(
                    pixel_shuffle(transposed, scale),
                    pixel_shuffle(transposed.contiguous(), scale),
                    rtol=0,
                    atol=0,
                )

    def test_explicit_rgb_impulses_reach_declared_phase_and_position(self):
        for scale, channel, target in ((2, 11, (2, 3, 5)), (4, 27, (1, 6, 11))):
            phases = torch.zeros(2, 3 * scale**2, 3, 5)
            phases[1, channel, 1, 2] = 1
            output = pixel_shuffle(phases, scale)
            with self.subTest(scale=scale):
                self.assertEqual(output.count_nonzero().item(), 1)
                self.assertEqual(output[(1, *target)].item(), 1)

    def test_shuffle_backward_is_finite_and_preserves_permutation_norm(self):
        for scale in (2, 4):
            phases = torch.randn(2, 3 * scale**2, 3, 5, requires_grad=True)
            output = pixel_shuffle(phases, scale)
            output.square().sum().backward()
            with self.subTest(scale=scale):
                self.assertTrue(torch.isfinite(phases.grad).all())
                self.assertTrue(torch.equal(phases.grad, 2 * phases.detach()))

    def test_half_pixel_bilinear_has_handwritten_edge_weights(self):
        source = torch.tensor([0.0, 1.0]).reshape(1, 1, 1, 2).expand(1, 3, 1, 2)
        expected_rows = {
            2: [0.0, 0.25, 0.75, 1.0],
            4: [0.0, 0.0, 0.125, 0.375, 0.625, 0.875, 1.0, 1.0],
        }
        for scale, row in expected_rows.items():
            with self.subTest(scale=scale):
                expected = torch.tensor(row).reshape(1, 1, 1, -1).expand(1, 3, scale, -1)
                self.assertTrue(torch.equal(bilinear_baseline(source, scale), expected))

    def test_bilinear_matches_independent_scalar_oracle_on_tiny_and_odd_inputs(self):
        for scale in (2, 4):
            for height, width in ((1, 1), (1, 5), (3, 1), (3, 5)):
                source = torch.rand(2, 3, height, width)
                expected = torch.empty(2, 3, scale * height, scale * width)
                for n in range(2):
                    for c in range(3):
                        for oy in range(height * scale):
                            sy = (oy + 0.5) / scale - 0.5
                            y0 = math.floor(sy)
                            fy = sy - y0
                            for ox in range(width * scale):
                                sx = (ox + 0.5) / scale - 0.5
                                x0 = math.floor(sx)
                                fx = sx - x0
                                value = 0.0
                                for dy, wy in ((0, 1 - fy), (1, fy)):
                                    for dx, wx in ((0, 1 - fx), (1, fx)):
                                        y = min(max(y0 + dy, 0), height - 1)
                                        x = min(max(x0 + dx, 0), width - 1)
                                        value += float(source[n, c, y, x]) * wy * wx
                                expected[n, c, oy, ox] = value
                with self.subTest(scale=scale, size=(height, width)):
                    actual = bilinear_baseline(source, scale)
                    self.assertEqual(tuple(actual.shape), (2, 3, scale * height, scale * width))
                    self.assertEqual(actual.dtype, torch.float32)
                    self.assertEqual(actual.device.type, "cpu")
                    # The scalar oracle accumulates in float64, whereas the
                    # operator rounds its FP32 weighted sums. Keep a two-eps
                    # absolute bound in [0,1]; dyadic edge fixtures stay exact.
                    torch.testing.assert_close(
                        actual, expected, rtol=0, atol=2 * torch.finfo(torch.float32).eps
                    )

    def test_bilinear_preserves_constants_and_finite_input_gradients(self):
        for scale in (2, 4):
            source = torch.full((2, 3, 3, 5), 0.375, requires_grad=True)
            output = bilinear_baseline(source, scale)
            self.assertTrue(torch.equal(output, torch.full_like(output, 0.375)))
            output.sum().backward()
            self.assertTrue(torch.equal(source.grad, torch.full_like(source, scale**2)))

    def test_rgb_input_contract_rejects_shape_dtype_range_and_nonfinite(self):
        bad = [
            None,
            [[0.5]],
            torch.empty(3, 3, 5),
            torch.empty(0, 3, 3, 5),
            torch.empty(1, 3, 0, 5),
            torch.empty(1, 3, 3, 0),
            torch.zeros(1, 1, 3, 5),
            torch.zeros(1, 4, 3, 5),
            torch.zeros(1, 3, 3, 5, dtype=torch.float64),
            torch.zeros(1, 3, 3, 5, dtype=torch.int64),
            torch.zeros(1, 3, 1, 1).to_sparse(),
            torch.empty(1, 3, 1, 1, device="meta"),
        ]
        bad += [torch.full((1, 3, 1, 1), value) for value in (-0.01, 1.01, math.inf, math.nan)]
        for index, source in enumerate(bad):
            with self.subTest(index=index), self.assertRaises((TypeError, ValueError)):
                bilinear_baseline(source, 2)

    def test_feature_contract_rejects_invalid_tensors_without_sdr_range_restriction(self):
        signed = torch.tensor([-100.0, -1.0, 2.0, 100.0]).reshape(1, 4, 1, 1)
        self.assertTrue(torch.equal(pixel_shuffle(signed, 2).flatten(), signed.flatten()))
        for features in (
            None,
            torch.zeros(4, 1, 1),
            torch.zeros(1, 5, 1, 1),
            torch.zeros(1, 4, 0, 1),
            torch.zeros(0, 4, 1, 1),
            torch.zeros(1, 0, 1, 1),
            torch.zeros(1, 4, 1, 1, dtype=torch.float64),
            torch.full((1, 4, 1, 1), math.inf),
            torch.full((1, 4, 1, 1), math.nan),
        ):
            with self.subTest(shape=getattr(features, "shape", None)):
                with self.assertRaises((TypeError, ValueError)):
                    pixel_shuffle(features, 2)

    def test_convolution_contract_and_gaussian_initialization(self):
        convolution = make_conv3x3(128, 128)
        self.assertEqual(convolution.kernel_size, (3, 3))
        self.assertEqual(convolution.stride, (1, 1))
        self.assertEqual(convolution.padding, (1, 1))
        self.assertEqual(convolution.dilation, (1, 1))
        self.assertEqual(convolution.groups, 1)
        self.assertEqual(convolution.padding_mode, "replicate")
        self.assertEqual(convolution.weight.dtype, torch.float32)
        self.assertEqual(convolution.weight.device.type, "cpu")
        self.assertTrue(torch.equal(convolution.bias, torch.zeros(128)))
        selected_std = math.sqrt(2 / (9 * 128))
        self.assertLess(abs(float(convolution.weight.detach().mean())), selected_std * 0.02)
        self.assertAlmostEqual(
            float(convolution.weight.detach().std()) / selected_std, 1.0, delta=0.02
        )

    def test_replication_border_fixture_including_singleton_dimensions(self):
        convolution = make_conv3x3(1, 1)
        with torch.no_grad():
            convolution.weight.fill_(1)
        for rows, expected_rows in (
            ([[1, 2], [3, 4]], [[18, 21], [24, 27]]),
            ([[2]], [[18]]),
            ([[1, 2, 3]], [[12, 18, 24]]),
            ([[1], [2], [3]], [[12], [18], [24]]),
        ):
            source = torch.tensor(rows, dtype=torch.float32)[None, None]
            expected = torch.tensor(expected_rows, dtype=torch.float32)[None, None]
            with self.subTest(rows=rows):
                self.assertTrue(torch.equal(convolution(source), expected))
        with torch.no_grad():
            convolution.weight.fill_(1 / 9)
        source = torch.ones(1, 1, 3, 5)
        torch.testing.assert_close(convolution(source), source, rtol=0, atol=1e-6)

    def test_parameter_construction_overrides_global_dtype_and_device(self):
        previous_dtype = torch.get_default_dtype()
        previous_device = torch.get_default_device()
        try:
            torch.set_default_dtype(torch.float64)
            torch.set_default_device("meta")
            modules = (make_conv3x3(2, 3), ResidualReconstructionHead(2, 4))
            for module in modules:
                for parameter in module.parameters():
                    self.assertEqual(parameter.device.type, "cpu")
                    self.assertEqual(parameter.dtype, torch.float32)
        finally:
            torch.set_default_device(previous_device)
            torch.set_default_dtype(previous_dtype)

    def test_channels_and_initialization_options_reject_coercions(self):
        for value in (0, -1, True, 1.0, "3", None):
            for operation in (
                lambda: make_conv3x3(value, 1),
                lambda: make_conv3x3(1, value),
                lambda: ResidualReconstructionHead(value, 2),
            ):
                with self.subTest(value=value), self.assertRaises((TypeError, ValueError)):
                    operation()
        for value in (0, 1, None, "zero"):
            with self.subTest(zero_init=value), self.assertRaises(TypeError):
                make_conv3x3(1, 1, zero_init=value)

    def test_zero_head_matches_baseline_exactly_for_selected_widths_and_shapes(self):
        for scale in (2, 4):
            for channels in (16, 24):
                head = ResidualReconstructionHead(channels, scale)
                self.assertEqual(head.conv.out_channels, 3 * scale**2)
                self.assertEqual(
                    sum(p.numel() for p in head.parameters()), 3 * scale**2 * (9 * channels + 1)
                )
                self.assertEqual(set(head.state_dict()), {"conv.weight", "conv.bias"})
                self.assertEqual(head.conv.weight.count_nonzero().item(), 0)
                self.assertEqual(head.conv.bias.count_nonzero().item(), 0)
                for height, width in ((1, 1), (1, 5), (3, 1), (3, 5)):
                    rgb = torch.rand(2, 3, height, width)
                    features = torch.randn(2, channels, height, width) * 10
                    with self.subTest(scale=scale, channels=channels, size=(height, width)):
                        self.assertTrue(
                            torch.equal(head(features, rgb), bilinear_baseline(rgb, scale))
                        )

    def test_head_predictions_are_unclipped_and_state_dict_is_restorable(self):
        for scale in (2, 4):
            head = ResidualReconstructionHead(2, scale)
            features = torch.full((1, 2, 3, 5), -4.0)
            rgb = torch.full((1, 3, 3, 5), 0.5)
            with torch.no_grad():
                head.conv.bias[: scale**2].fill_(-2)
                head.conv.bias[scale**2 : 2 * scale**2].fill_(2)
            output = head(features, rgb)
            self.assertTrue(torch.equal(output[:, 0], torch.full_like(output[:, 0], -1.5)))
            self.assertTrue(torch.equal(output[:, 1], torch.full_like(output[:, 1], 2.5)))
            self.assertTrue(torch.equal(output[:, 2], torch.full_like(output[:, 2], 0.5)))
            restored = ResidualReconstructionHead(2, scale)
            restored.load_state_dict(head.state_dict())
            self.assertTrue(torch.equal(restored(features, rgb), output))

    def test_zero_first_trunk_gradient_then_finite_nonzero_gradient_after_head_update(self):
        for scale in (2, 4):
            trunk = make_conv3x3(3, 4)
            with torch.no_grad():
                trunk.weight.fill_(0.01)
                trunk.bias.fill_(0.1)
            head = ResidualReconstructionHead(4, scale)
            parameters = list(trunk.parameters()) + list(head.parameters())
            optimizer = torch.optim.SGD(parameters, lr=0.01)
            rgb = torch.full((2, 3, 3, 5), 0.25)
            target = torch.full((2, 3, 3 * scale, 5 * scale), 0.75)
            for step in range(2):
                optimizer.zero_grad(set_to_none=True)
                prediction = head(trunk(rgb), rgb)
                loss = (prediction - target).square().mean()
                self.assertTrue(torch.isfinite(loss))
                loss.backward()
                for parameter in parameters:
                    self.assertIsNotNone(parameter.grad)
                    self.assertTrue(torch.isfinite(parameter.grad).all())
                for parameter in trunk.parameters():
                    if step == 0:
                        self.assertEqual(parameter.grad.count_nonzero().item(), 0)
                    else:
                        self.assertGreater(parameter.grad.count_nonzero().item(), 0)
                self.assertGreater(head.conv.weight.grad.count_nonzero().item(), 0)
                optimizer.step()
                self.assertGreater(head.conv.weight.count_nonzero().item(), 0)

    def test_head_rejects_misaligned_features_and_parameter_dtype(self):
        head = ResidualReconstructionHead(2, 2)
        rgb = torch.full((1, 3, 3, 5), 0.5)
        for features in (
            torch.zeros(1, 3, 3, 5),
            torch.zeros(2, 2, 3, 5),
            torch.zeros(1, 2, 5, 3),
            torch.zeros(1, 2, 3, 5, dtype=torch.float64),
            torch.full((1, 2, 3, 5), math.nan),
        ):
            with self.subTest(shape=features.shape), self.assertRaises(ValueError):
                head(features, rgb)
        head.double()
        with self.assertRaisesRegex(ValueError, "head parameters must retain FP32"):
            head(torch.zeros(1, 2, 3, 5), rgb)


def _benchmark_cpu():
    """Measure only CPU calls, with finite cases/repeats and a checked deadline."""
    if not TORCH_AVAILABLE:
        raise RuntimeError("optional PyTorch is absent; CPU timing unavailable")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.random.default_generator.manual_seed(33)
    started = time.perf_counter()
    warmups, repeats, wall_limit = 3, 15, 20.0
    configuration = {
        "protocol": PROTOCOL_ID,
        "device": "cpu",
        "dtype": "float32",
        "layout": "contiguous NCHW",
        "scales": [2, 4],
        "feature_shapes": [[1, 16, 3, 5], [1, 24, 31, 47]],
        "warmups_per_case": warmups,
        "timed_repeats_per_case": repeats,
        "intraop_threads": 1,
        "interop_threads": 1,
        "seed": 33,
        "grad_mode": "inference_mode",
        "initialization": "zero residual head",
        "timer": "time.perf_counter_ns",
        "checked_wall_limit_seconds_after_import": wall_limit,
        "measurement": "One call per sample, including eager validation/allocation; excludes setup.",
    }
    rows = []
    with torch.inference_mode():
        for n, channels, height, width in configuration["feature_shapes"]:
            for scale in configuration["scales"]:
                rgb = torch.rand(n, 3, height, width, device="cpu", dtype=torch.float32)
                features = torch.randn(
                    n, channels, height, width, device="cpu", dtype=torch.float32
                )
                phases = torch.randn(
                    n, 3 * scale**2, height, width, device="cpu", dtype=torch.float32
                )
                head = ResidualReconstructionHead(channels, scale).eval()
                assert torch.equal(head(features, rgb), bilinear_baseline(rgb, scale))
                operations = (
                    ("pixel_shuffle", lambda: pixel_shuffle(phases, scale)),
                    ("bilinear_baseline", lambda: bilinear_baseline(rgb, scale)),
                    ("residual_head_with_baseline", lambda: head(features, rgb)),
                )
                for name, operation in operations:
                    for _ in range(warmups):
                        if time.perf_counter() - started > wall_limit:
                            raise TimeoutError("CPU benchmark exceeded checked wall limit")
                        operation()
                    samples = []
                    for _ in range(repeats):
                        if time.perf_counter() - started > wall_limit:
                            raise TimeoutError("CPU benchmark exceeded checked wall limit")
                        tick = time.perf_counter_ns()
                        operation()
                        samples.append(time.perf_counter_ns() - tick)
                    rows.append(
                        {
                            "operator": name,
                            "scale": scale,
                            "feature_shape": [n, channels, height, width],
                            "rgb_shape": list(rgb.shape),
                            "phase_shape": list(phases.shape),
                            "output_shape": [n, 3, height * scale, width * scale],
                            "samples_ns": samples,
                            "minimum_ms": min(samples) / 1e6,
                            "median_ms": statistics.median(samples) / 1e6,
                            "mean_ms": statistics.mean(samples) / 1e6,
                            "maximum_ms": max(samples) / 1e6,
                        }
                    )
    source_paths = (
        "src/repixel/models/spatial/upsampling.py",
        "tests/test_upsampling.py",
        "research/implementation_spec.md",
        "configs/research/experiment_matrix.json",
        "research/references/subpixel_upsampling.json",
    )
    cpu_model = next(
        (
            line.split(":", 1)[1].strip()
            for line in Path("/proc/cpuinfo").read_text().splitlines()
            if line.startswith("model name")
        ),
        "unreported",
    )
    return {
        "configuration": configuration,
        "configuration_sha256": hashlib.sha256(
            json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "source_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in source_paths
        },
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "cpu_model": cpu_model,
            "torch_cuda_build": torch.version.cuda,
            "intraop_threads": torch.get_num_threads(),
            "interop_threads": torch.get_num_interop_threads(),
            "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
        },
        "cpu": rows,
        "measured_wall_seconds_after_import": time.perf_counter() - started,
        "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "gpu": {
            "status": "unavailable",
            "timings": None,
            "reason": "Only the declared CPU path is measured; no GPU benchmark authorized or executed.",
        },
        "limitations": [
            "Tiny synthetic operator-only cases; no complete model, training-quality or real-time claim.",
            "Timing includes eager validation and allocation, with one fixed case order on a shared host.",
            "Checked deadline is cooperative; invoking command must also enforce an outer wall timeout.",
            "Peak RSS covers the whole process, including imports, and is not per-operator memory.",
        ],
    }


if __name__ == "__main__":
    if sys.argv[1:] == ["--benchmark"]:
        print(json.dumps(_benchmark_cpu(), indent=2, allow_nan=False))
    else:
        unittest.main()
