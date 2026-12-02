"""Original CPU correctness fixtures; the bounded updates prove plumbing only."""

import builtins
import copy
from enum import IntEnum
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random
import runpy
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from repixel.data.degradation import make_pair
from repixel.data.manifests import content_digest, validate_manifest
from repixel.data.synthetic import generate_spatial
from repixel.training.checkpoint import load_checkpoint, save_checkpoint


ROOT = Path(__file__).resolve().parents[1]
HAS_TORCH = importlib.util.find_spec("torch") is not None
COUNTS = {"dense": {2: 16764, 4: 21984}, "no_dense": {2: 10492, 4: 15712}}
if HAS_TORCH:
    import torch
    from torch import nn

    from repixel.models.experimental.residual_dense import (
        ResidualDenseSR,
        build_model,
        default_config,
    )
    from repixel.models.spatial.upsampling import bilinear_baseline


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def _fixture(directory, scale):
    """Bind the actual original ramp used for updates to an A022 manifest."""
    hr, metadata = generate_spatial(
        {
            "family": "ramp",
            "height": 3 * scale,
            "width": 5 * scale,
            "seed": 41,
            "split": "train",
            "source_id": f"original-a041-ramp-{scale}",
        }
    )
    lr, hr, degradation = make_pair(hr, scale=scale, source_id=metadata["source_id"], seed=41)
    record = {
        key: copy.deepcopy(metadata[key])
        for key in (
            "schema_version",
            "source_id",
            "split",
            "seed",
            "protocol_id",
            "color_profile",
            "exposure",
            "generator",
            "provenance",
            "lineage",
        )
    }
    record.update(
        sample_id=f"a041-ramp-{scale}",
        scale=scale,
        degradation=degradation,
        metadata={"source_manifest": metadata["source_manifest"]},
    )
    for name, array in (("lr", lr), ("hr", hr)):
        raw = array.tobytes(order="C")
        filename = f"{name}.bin"
        (directory / filename).write_bytes(raw)
        record[name] = {
            "path": filename,
            "dtype": array.dtype.str,
            "shape": list(array.shape),
            "sha256": content_digest(raw, dtype=array.dtype.str, shape=array.shape),
        }
    manifest = {"schema_version": 1, "schema_id": "SampleRecord-v1", "records": [record]}
    validate_manifest(manifest)
    return (
        torch.from_numpy(lr.copy()).unsqueeze(0),
        torch.from_numpy(hr.copy()).unsqueeze(0),
        manifest,
    )


def _walk(value, path=()):
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from _walk(child, (*path, key))
    elif isinstance(value, list):
        for key, child in enumerate(value):
            yield from _walk(child, (*path, key))


def _parent(value, path):
    for key in path[:-1]:
        value = value[key]
    return value


def _convolution(features, layer):
    """Independent FP64 NumPy cross-correlation including replicate borders."""
    weights = layer.weight.detach().numpy().astype(np.float64)
    bias = layer.bias.detach().numpy().astype(np.float64)
    size = weights.shape[-1]
    pad = size // 2
    padded = np.pad(features, ((0, 0), (0, 0), (pad, pad), (pad, pad)), mode="edge")
    height, width = features.shape[-2:]
    result = np.broadcast_to(
        bias[None, :, None, None], (features.shape[0], len(bias), height, width)
    ).copy()
    for y in range(size):
        for x in range(size):
            result += np.einsum(
                "oc,nchw->nohw", weights[:, :, y, x], padded[:, :, y : y + height, x : x + width]
            )
    return result


def _reference(rgb, model):
    stem = _convolution(rgb, model.stem)
    features = stem
    outputs = []
    for block in model.blocks:
        history = [features]
        for layer in block.growth:
            inputs = np.concatenate(history, axis=1) if model.variant == "dense" else history[-1]
            history.append(np.maximum(_convolution(inputs, layer), 0))
        inputs = history if model.variant == "dense" else [features, history[-1]]
        features = features + 0.1 * _convolution(np.concatenate(inputs, axis=1), block.fusion)
        outputs.append(features)
    fused = _convolution(np.concatenate(outputs, axis=1), model.global_fusion)
    features = stem + 0.1 * _convolution(fused, model.refinement)
    phases = _convolution(features, model.head.conv)
    scale = model.scale
    batch, channels, height, width = rgb.shape
    result = np.empty((batch, channels, height * scale, width * scale), dtype=np.float64)
    for y in range(height * scale):
        sy = (y + 0.5) / scale - 0.5
        y0 = math.floor(sy)
        fy = sy - y0
        for x in range(width * scale):
            sx = (x + 0.5) / scale - 0.5
            x0 = math.floor(sx)
            fx = sx - x0
            value = np.zeros((batch, channels))
            for dy, wy in ((0, 1 - fy), (1, fy)):
                for dx, wx in ((0, 1 - fx), (1, fx)):
                    value += (
                        wy
                        * wx
                        * rgb[
                            :, :, min(max(y0 + dy, 0), height - 1), min(max(x0 + dx, 0), width - 1)
                        ]
                    )
            for channel in range(channels):
                phase = channel * scale**2 + (y % scale) * scale + x % scale
                result[:, channel, y, x] = (
                    value[:, channel] + phases[:, phase, y // scale, x // scale]
                )
    return result


class OptionalDependencyTests(unittest.TestCase):
    def test_missing_torch_has_actionable_error(self):
        original = builtins.__import__

        def missing(name, *args, **kwargs):
            if name == "torch":
                raise ModuleNotFoundError("No torch", name="torch")
            return original(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=missing):
            with self.assertRaisesRegex(ImportError, r"optional PyTorch.*repixel\[train\]"):
                runpy.run_path(str(ROOT / "src/repixel/models/experimental/residual_dense.py"))


@unittest.skipUnless(HAS_TORCH, "optional PyTorch absent; residual-dense CPU checks unavailable")
class ResidualDenseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(1)
        cls.updates = 0

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.old_threads)
        print(f"A041_ACTUAL_OPTIMIZER_UPDATES={cls.updates}; CPU plumbing only")

    def setUp(self):
        self.old_rng = torch.get_rng_state()
        torch.manual_seed(41)

    def tearDown(self):
        torch.set_rng_state(self.old_rng)

    def test_exact_counts_connectivity_and_independent_storage(self):
        for variant, counts in COUNTS.items():
            for scale, count in counts.items():
                with self.subTest(variant=variant, scale=scale):
                    model = ResidualDenseSR(scale, variant)
                    config = model.to_config()
                    self.assertEqual(sum(p.numel() for p in model.parameters()), count)
                    self.assertEqual(config["parameter_count"], count)
                    self.assertLessEqual(count, config["budgets"]["max_parameters"])
                    self.assertEqual(len(model.blocks), 2)
                    for block in model.blocks:
                        self.assertEqual(
                            [c.in_channels for c in block.growth],
                            [16, 24, 32] if variant == "dense" else [16, 8, 8],
                        )
                        self.assertEqual(block.fusion.in_channels, 40 if variant == "dense" else 24)
                    convolutions = [m for m in model.modules() if isinstance(m, nn.Conv2d)]
                    self.assertEqual(len(convolutions), 12)
                    for layer in convolutions:
                        self.assertEqual(layer.stride, (1, 1))
                        self.assertEqual(layer.dilation, (1, 1))
                        self.assertEqual(layer.groups, 1)
                        if layer.kernel_size == (3, 3):
                            self.assertEqual(layer.padding_mode, "replicate")
                            self.assertEqual(layer.padding, (1, 1))
                        else:
                            self.assertEqual(layer.kernel_size, (1, 1))
                            self.assertEqual(layer.padding, (0, 0))
                    params = list(model.parameters())
                    self.assertEqual(len({p.data_ptr() for p in params}), len(params))
                    other = ResidualDenseSR(scale, variant)
                    self.assertFalse(
                        {p.data_ptr() for p in params} & {p.data_ptr() for p in other.parameters()}
                    )

    def test_complete_json_roundtrip_fresh_defaults_and_predeclared_experiments(self):
        experiment = json.loads((ROOT / "configs/experiments/residual_dense.json").read_text())
        self.assertEqual(len(experiment["candidates"]), 4)
        self.assertEqual(experiment["comparison_status"], "not_run_no_promotion")
        for config in experiment["candidates"]:
            with self.subTest(scale=config["scale"], variant=config["variant"]):
                self.assertEqual(json.loads(json.dumps(config)), config)
                model = build_model(config)
                self.assertEqual(model.to_config(), config)
                config["settings"]["input"]["range"][0] = -1.0
                self.assertEqual(model.to_config()["settings"]["input"]["range"], [0.0, 1.0])

    def test_strict_scales_variants_and_complete_schema_reject_without_rng_use(self):
        class Scale(IntEnum):
            TWO = 2

        for scale in (True, False, 2.0, "2", None, np.int64(2), Scale.TWO, 0, 1, 3, -2):
            with self.subTest(scale=repr(scale)), self.assertRaises((TypeError, ValueError)):
                ResidualDenseSR(scale)
        for variant in (True, None, 1, [], "Dense", "", "unknown"):
            with self.subTest(variant=repr(variant)), self.assertRaises((TypeError, ValueError)):
                default_config(2, variant)
        original = default_config(2)
        for path, value in _walk(original):
            if not path:
                continue
            changed = copy.deepcopy(original)
            parent = _parent(changed, path)
            if isinstance(value, dict):
                parent[path[-1]]["unknown"] = 1
            elif isinstance(value, list):
                parent[path[-1]] = tuple(value)
            elif type(value) is bool:
                parent[path[-1]] = not value
            elif type(value) in (int, float):
                parent[path[-1]] = value + 1
            elif value is None:
                parent[path[-1]] = "none"
            else:
                parent[path[-1]] = value + "!"
            with self.subTest(path=path):
                before = torch.get_rng_state()
                with self.assertRaises((TypeError, ValueError)):
                    build_model(changed)
                self.assertTrue(torch.equal(before, torch.get_rng_state()))
        for key in original:
            changed = copy.deepcopy(original)
            del changed[key]
            with self.subTest(missing=key), self.assertRaises((TypeError, ValueError)):
                build_model(changed)
        for invalid in (None, [], "config", {**original, "extra": 1}):
            with self.subTest(invalid=type(invalid)), self.assertRaises((TypeError, ValueError)):
                build_model(invalid)
        for path in (
            ("schema_version",),
            ("parameter_count",),
            ("settings", "growth_layers"),
            ("budgets", "max_optimizer_updates"),
        ):
            for replacement in (True, 1.0):
                changed = copy.deepcopy(original)
                _parent(changed, path)[path[-1]] = replacement
                with self.subTest(path=path, replacement=replacement), self.assertRaises(TypeError):
                    build_model(changed)

    def test_cpu_fp32_initialization_ignores_global_defaults_and_head_is_zero(self):
        previous = torch.get_default_dtype()
        try:
            torch.set_default_dtype(torch.float64)
            with torch.device("meta"):
                model = ResidualDenseSR(4)
            for name, parameter in model.named_parameters():
                self.assertEqual(parameter.dtype, torch.float32)
                self.assertEqual(parameter.device.type, "cpu")
                if name.endswith("bias") or name.startswith("head."):
                    self.assertEqual(torch.count_nonzero(parameter).item(), 0)
                else:
                    self.assertGreater(torch.count_nonzero(parameter).item(), 0)
        finally:
            torch.set_default_dtype(previous)

    def test_initial_baseline_identity_odd_singleton_and_noncontiguous_inputs(self):
        for variant in COUNTS:
            for scale in (2, 4):
                model = ResidualDenseSR(scale, variant)
                for height, width in ((1, 1), (1, 5), (3, 1), (3, 5)):
                    with self.subTest(variant=variant, scale=scale, shape=(height, width)):
                        rgb = torch.rand(2, 3, width, height).transpose(-1, -2)
                        result = model(rgb)
                        self.assertEqual(result.shape, (2, 3, height * scale, width * scale))
                        self.assertTrue(torch.equal(result, bilinear_baseline(rgb, scale)))

    def test_nonzero_learned_path_matches_independent_numpy_reference(self):
        for variant in COUNTS:
            for scale in (2, 4):
                model = ResidualDenseSR(scale, variant)
                with torch.no_grad():
                    model.head.conv.weight.normal_(0, 0.02)
                    model.head.conv.bias.copy_(torch.linspace(-0.1, 0.1, 3 * scale**2))
                for shape in ((1, 3), (3, 5)):
                    with self.subTest(variant=variant, scale=scale, shape=shape):
                        rgb = torch.rand(1, 3, *shape)
                        expected = _reference(rgb.numpy().astype(np.float64), model)
                        np.testing.assert_allclose(
                            model(rgb).detach().numpy(), expected, rtol=3e-5, atol=2e-6
                        )

    def test_unclipped_output_and_signed_residuals(self):
        model = ResidualDenseSR(4)
        with torch.no_grad():
            model.head.conv.bias[:16].fill_(-0.5)
            model.head.conv.bias[16:].fill_(1.5)
        result = model(torch.zeros(1, 3, 1, 1))
        self.assertTrue(torch.equal(result[:, :1], torch.full_like(result[:, :1], -0.5)))
        self.assertTrue(torch.equal(result[:, 1:], torch.full_like(result[:, 1:], 1.5)))

    def test_input_gradients_with_nonzero_head_are_finite_and_nonzero(self):
        for variant in COUNTS:
            for scale in (2, 4):
                with self.subTest(variant=variant, scale=scale):
                    model = ResidualDenseSR(scale, variant)
                    with torch.no_grad():
                        model.head.conv.weight.fill_(0.001)
                    rgb = torch.full((1, 3, 3, 5), 0.4, requires_grad=True)
                    model(rgb).square().mean().backward()
                    self.assertTrue(torch.isfinite(rgb.grad).all())
                    self.assertGreater(torch.count_nonzero(rgb.grad).item(), 0)

    def test_malformed_and_oversized_inputs_reject_before_trunk(self):
        model = ResidualDenseSR(4)
        invalid = [
            None,
            [],
            torch.zeros(3, 3, 5),
            torch.zeros(0, 3, 3, 5),
            torch.zeros(1, 4, 3, 5),
            torch.zeros(1, 3, 0, 5),
            torch.zeros(1, 3, 3, 5, dtype=torch.float64),
            torch.zeros(1, 3, 3, 5, dtype=torch.int64),
            torch.zeros(1, 3, 3, 5, device="meta"),
            torch.zeros(1, 3, 3, 5).to_sparse(),
            torch.full((1, 3, 1, 1), float("nan")),
            torch.full((1, 3, 1, 1), float("inf")),
            torch.full((1, 3, 1, 1), -0.1),
            torch.full((1, 3, 1, 1), 1.1),
            torch.zeros(5, 3, 1, 1),
            torch.zeros(1, 3, 65, 1),
            torch.zeros(1, 3, 1, 65),
            torch.zeros(2, 3, 64, 64),
        ]
        with patch.object(model.stem, "forward", side_effect=AssertionError("trunk was called")):
            for index, rgb in enumerate(invalid):
                with self.subTest(case=index), self.assertRaises((TypeError, ValueError)):
                    model(rgb)
        with patch("torch.isfinite", side_effect=AssertionError("scanned an oversized input")):
            with self.assertRaisesRegex(ValueError, "budget"):
                model(torch.zeros(2, 3, 64, 64))
        with self.assertRaisesRegex(ValueError, "parameters.*FP32"):
            model.double()(torch.zeros(1, 3, 1, 1))
        with self.assertRaisesRegex(ValueError, "same device"):
            ResidualDenseSR(2).to("meta")(torch.zeros(1, 3, 1, 1))

    def test_exact_input_budget_boundary_runs(self):
        model = ResidualDenseSR(4)
        rgb = torch.zeros(4, 3, 32, 32)
        with torch.no_grad():
            result = model(rgb)
        self.assertEqual(result.shape, (4, 3, 128, 128))
        self.assertEqual(torch.count_nonzero(result).item(), 0)

    def test_actual_safe_checkpoint_roundtrip_nonzero_gradients_and_next_update(self):
        for variant in COUNTS:
            for scale in (2, 4):
                with self.subTest(variant=variant, scale=scale):
                    with tempfile.TemporaryDirectory(prefix="repixel-a041-") as temporary:
                        directory = Path(temporary)
                        rgb, target, manifest = _fixture(directory, scale)
                        model = ResidualDenseSR(scale, variant)
                        optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
                        before = {
                            name: value.detach().clone() for name, value in model.named_parameters()
                        }
                        for step in range(2):
                            optimizer.zero_grad(set_to_none=True)
                            loss = (model(rgb) - target).square().mean()
                            self.assertTrue(torch.isfinite(loss))
                            loss.backward()
                            for name, parameter in model.named_parameters():
                                self.assertIsNotNone(parameter.grad)
                                self.assertTrue(torch.isfinite(parameter.grad).all())
                                if step == 0 and not name.startswith("head."):
                                    self.assertEqual(torch.count_nonzero(parameter.grad).item(), 0)
                                else:
                                    self.assertGreater(
                                        torch.count_nonzero(parameter.grad).item(), 0, name
                                    )
                            optimizer.step()
                            type(self).updates += 1
                        for name, value in model.named_parameters():
                            self.assertFalse(torch.equal(value, before[name]), name)
                        self.assertFalse(torch.equal(model(rgb), bilinear_baseline(rgb, scale)))
                        optimizer.zero_grad(set_to_none=True)
                        config = model.to_config()
                        protocol_hash = _digest(
                            {"id": "A041-original-ramp-plumbing-v1", "updates": 3}
                        )
                        payload = {
                            "checkpoint_version": 1,
                            "model": model.state_dict(),
                            "optimizer": optimizer.state_dict(),
                            "scheduler": None,
                            "rng": {
                                "python": random.getstate(),
                                "numpy": np.random.get_state(),
                                "torch": torch.get_rng_state(),
                            },
                            "data_cursor": {"batch_index": 2, "sample_offset": 0},
                            "completed_steps": 2,
                            "config": config,
                            "config_hash": _digest(config),
                            "protocol_hash": protocol_hash,
                            "manifest": manifest,
                            "manifest_hash": _digest(manifest),
                            "source_hashes": {
                                r["source_id"]: r["provenance"]["source_manifest_sha256"]
                                for r in manifest["records"]
                            },
                            "lineage": {
                                "run_id": f"a041-{variant}-{scale}",
                                "parent_run_id": None,
                                "parent_checkpoint_hash": None,
                            },
                        }
                        path = directory / "model.ckpt"
                        digest = save_checkpoint(path, payload)
                        raw = path.read_bytes()
                        magic, stored_hash, body = raw.split(b"\n", 2)
                        self.assertEqual(magic, b"REPIXEL-CKPT-1")
                        self.assertEqual(stored_hash.decode(), digest)
                        self.assertEqual(hashlib.sha256(body).hexdigest(), digest)
                        loaded = load_checkpoint(
                            path,
                            expected_config_hash=_digest(config),
                            expected_manifest_hash=_digest(manifest),
                        )
                        self.assertEqual(loaded["completed_steps"], 2)
                        self.assertEqual(
                            loaded["data_cursor"], {"batch_index": 2, "sample_offset": 0}
                        )
                        self.assertEqual(loaded["protocol_hash"], protocol_hash)
                        restored = build_model(loaded["config"])
                        restored.load_state_dict(loaded["model"], strict=True)
                        resumed = torch.optim.Adam(restored.parameters(), lr=0.001)
                        resumed.load_state_dict(loaded["optimizer"])
                        self.assertTrue(torch.equal(restored(rgb), model(rgb)))
                        for candidate, opt in ((model, optimizer), (restored, resumed)):
                            opt.zero_grad(set_to_none=True)
                            (candidate(rgb) - target).square().mean().backward()
                            opt.step()
                            type(self).updates += 1
                        for name, value in model.state_dict().items():
                            self.assertTrue(torch.equal(value, restored.state_dict()[name]), name)
                        self.assertTrue(torch.equal(restored(rgb), model(rgb)))
                        other_config = default_config(
                            scale, "no_dense" if variant == "dense" else "dense"
                        )
                        with self.assertRaisesRegex(ValueError, "trusted expected"):
                            load_checkpoint(
                                path,
                                expected_config_hash=_digest(other_config),
                                expected_manifest_hash=_digest(manifest),
                            )
                        with self.assertRaisesRegex(ValueError, "trusted expected"):
                            load_checkpoint(
                                path,
                                expected_config_hash=_digest(config),
                                expected_manifest_hash="0" * 64,
                            )
                        with self.assertRaises(RuntimeError):
                            ResidualDenseSR(4 if scale == 2 else 2, variant).load_state_dict(
                                loaded["model"], strict=True
                            )
                        path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
                        with self.assertRaisesRegex(ValueError, "checksum"):
                            load_checkpoint(
                                path,
                                expected_config_hash=_digest(config),
                                expected_manifest_hash=_digest(manifest),
                            )


if __name__ == "__main__":
    unittest.main()
