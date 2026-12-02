"""Original analytic alignment and bounded CPU plumbing; no quality ranking."""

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
import time
import unittest
from unittest.mock import patch

import numpy as np

from repixel.data.degradation import make_pair
from repixel.data.manifests import content_digest, validate_manifest
from repixel.data.synthetic import generate_spatial
from repixel.training.checkpoint import load_checkpoint, save_checkpoint


ROOT = Path(__file__).resolve().parents[1]
HAS_TORCH = importlib.util.find_spec("torch") is not None
VARIANTS = ("full", "no_fine", "no_half", "no_quarter")
FACTORS = {"fine": 1, "half": 2, "quarter": 4}
if HAS_TORCH:
    import torch
    from torch import nn

    from repixel.models.experimental.multiscale import MultiscaleSR, build_model, default_config
    from repixel.models.spatial.upsampling import bilinear_baseline


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def _fixture(directory, scale):
    hr, metadata = generate_spatial(
        {
            "family": "ramp",
            "height": 3 * scale,
            "width": 5 * scale,
            "seed": 44,
            "split": "train",
            "source_id": f"original-a044-ramp-{scale}",
        }
    )
    lr, hr, degradation = make_pair(hr, scale=scale, source_id=metadata["source_id"], seed=44)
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
        sample_id=f"a044-ramp-{scale}",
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
    return torch.from_numpy(lr.copy())[None], torch.from_numpy(hr.copy())[None], manifest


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


def _box_reference(features, factor):
    """Independent FP64 sum of each anchored, edge-replicated integer box."""
    batch, channels, height, width = features.shape
    result = np.zeros((batch, channels, math.ceil(height / factor), math.ceil(width / factor)))
    for y in range(result.shape[-2]):
        for x in range(result.shape[-1]):
            for dy in range(factor):
                for dx in range(factor):
                    result[:, :, y, x] += (
                        features[
                            :, :, min(y * factor + dy, height - 1), min(x * factor + dx, width - 1)
                        ]
                        / factor**2
                    )
    return result


def _bilinear_reference(features, factor, height, width):
    """Independent half-pixel equation, with factor fixed before cropping."""
    result = np.empty((*features.shape[:2], height, width), dtype=np.float64)
    for y in range(height):
        sy = (y + 0.5) / factor - 0.5
        y0, fy = math.floor(sy), sy - math.floor(sy)
        for x in range(width):
            sx = (x + 0.5) / factor - 0.5
            x0, fx = math.floor(sx), sx - math.floor(sx)
            value = np.zeros(features.shape[:2])
            for dy, wy in ((0, 1 - fy), (1, fy)):
                for dx, wx in ((0, 1 - fx), (1, fx)):
                    value += (
                        wy
                        * wx
                        * features[
                            :,
                            :,
                            min(max(y0 + dy, 0), features.shape[-2] - 1),
                            min(max(x0 + dx, 0), features.shape[-1] - 1),
                        ]
                    )
            result[:, :, y, x] = value
    return result


def _conv_reference(features, weights):
    """Bias-free FP64 cross-correlation used to isolate branch contribution."""
    height, width = features.shape[-2:]
    size = weights.shape[-1]
    padded = np.pad(
        features, ((0, 0), (0, 0), (size // 2, size // 2), (size // 2, size // 2)), mode="edge"
    )
    result = np.zeros((features.shape[0], weights.shape[0], height, width))
    for y in range(size):
        for x in range(size):
            result += np.einsum(
                "oc,nchw->nohw", weights[:, :, y, x], padded[:, :, y : y + height, x : x + width]
            )
    return result


def _shuffle_reference(phases, scale):
    batch, _, height, width = phases.shape
    result = np.empty((batch, 3, height * scale, width * scale))
    for c in range(3):
        for a in range(scale):
            for b in range(scale):
                result[:, c, a::scale, b::scale] = phases[:, c * scale**2 + a * scale + b]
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
                runpy.run_path(str(ROOT / "src/repixel/models/experimental/multiscale.py"))


@unittest.skipUnless(HAS_TORCH, "optional PyTorch absent; multiscale CPU checks unavailable")
class MultiscaleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(1)
        cls.updates = 0

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.old_threads)
        print(f"A044_ACTUAL_OPTIMIZER_UPDATES={cls.updates}; CPU plumbing only")

    def setUp(self):
        self.old_rng = torch.get_rng_state()
        torch.manual_seed(44)

    def tearDown(self):
        torch.set_rng_state(self.old_rng)

    def test_config_roundtrip_predeclared_counts_and_independent_storage(self):
        experiment = json.loads((ROOT / "configs/experiments/multiscale.json").read_text())
        self.assertEqual(experiment["comparison_status"], "not_run_no_promotion")
        self.assertEqual(len(experiment["candidates"]), 8)
        self.assertEqual(
            {(c["scale"], c["variant"]) for c in experiment["candidates"]},
            {(s, v) for s in (2, 4) for v in VARIANTS},
        )
        for config in experiment["candidates"]:
            with self.subTest(scale=config["scale"], variant=config["variant"]):
                model = build_model(json.loads(json.dumps(config)))
                self.assertEqual(config, model.to_config())
                count = sum(p.numel() for p in model.parameters())
                self.assertEqual(count, {2: 16892, 4: 22112}[model.scale])
                self.assertEqual(count, config["parameter_count"])
                self.assertLessEqual(count, config["budgets"]["max_parameters"])
                params = list(model.parameters())
                self.assertEqual(len({p.data_ptr() for p in params}), len(params))
                other = MultiscaleSR(model.scale, model.variant)
                self.assertFalse(
                    {p.data_ptr() for p in params} & {p.data_ptr() for p in other.parameters()}
                )
                self.assertEqual(list(model.branches), [f"{name}_branch" for name in FACTORS])
                self.assertEqual([b.factor for b in model.branches.values()], [1, 2, 4])
                for layer in (m for m in model.modules() if isinstance(m, nn.Conv2d)):
                    self.assertEqual(
                        (layer.stride, layer.dilation, layer.groups), ((1, 1), (1, 1), 1)
                    )
                    if layer.kernel_size == (3, 3):
                        self.assertEqual((layer.padding_mode, layer.padding), ("replicate", (1, 1)))
                config["settings"]["enabled_branches"].clear()
                self.assertTrue(model.to_config()["settings"]["enabled_branches"])

    def test_strict_complete_configs_reject_changes_without_consuming_rng(self):
        class Scale(IntEnum):
            TWO = 2

        for value in (True, False, 2.0, "2", None, np.int64(2), Scale.TWO, 0, 1, 3, -2):
            with self.subTest(scale=repr(value)), self.assertRaises((TypeError, ValueError)):
                MultiscaleSR(value)
        for value in (True, None, 1, [], "FULL", "", "unknown"):
            with self.subTest(variant=repr(value)), self.assertRaises((TypeError, ValueError)):
                default_config(2, value)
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
        for path, value in _walk(original):
            if type(value) in (int, float):
                changed = copy.deepcopy(original)
                _parent(changed, path)[path[-1]] = True
                with self.subTest(boolean=path), self.assertRaises(TypeError):
                    build_model(changed)
        for key in original:
            changed = copy.deepcopy(original)
            del changed[key]
            with self.subTest(missing=key), self.assertRaises((TypeError, ValueError)):
                build_model(changed)
        for invalid in (None, [], "config", {**original, "extra": 1}):
            with self.assertRaises((TypeError, ValueError)):
                build_model(invalid)

    def test_cpu_fp32_zero_head_and_matched_variant_initialization(self):
        previous = torch.get_default_dtype()
        try:
            torch.set_default_dtype(torch.float64)
            with torch.device("meta"):
                model = MultiscaleSR(4)
            for name, parameter in model.named_parameters():
                self.assertEqual((parameter.dtype, parameter.device.type), (torch.float32, "cpu"))
                if name.endswith("bias") or name.startswith("head."):
                    self.assertEqual(torch.count_nonzero(parameter).item(), 0)
                else:
                    self.assertGreater(torch.count_nonzero(parameter).item(), 0)
        finally:
            torch.set_default_dtype(previous)
        for scale in (2, 4):
            reference = None
            for variant in VARIANTS:
                torch.manual_seed(44)
                state = MultiscaleSR(scale, variant).state_dict()
                if reference is None:
                    reference = state
                for name in state:
                    self.assertTrue(torch.equal(reference[name], state[name]), (variant, name))

    def test_initial_baseline_identity_tiny_odd_and_noncontiguous(self):
        for variant in VARIANTS:
            for scale in (2, 4):
                model = MultiscaleSR(scale, variant)
                for height, width in ((1, 1), (1, 5), (3, 1), (3, 5), (7, 9)):
                    with self.subTest(variant=variant, scale=scale, shape=(height, width)):
                        rgb = torch.rand(2, 3, width, height).transpose(-1, -2)
                        result = model(rgb)
                        self.assertEqual(result.shape, (2, 3, height * scale, width * scale))
                        self.assertTrue(torch.equal(result, bilinear_baseline(rgb, scale)))

    def test_analytic_ramp_and_impulse_alignment_at_actual_branch_merges_and_head(self):
        for scale in (2, 4):
            model = MultiscaleSR(scale)
            with torch.no_grad():
                for parameter in model.parameters():
                    parameter.zero_()
                for channel in range(16):
                    model.stem.weight[channel, channel % 3, 1, 1] = 1
                for index in range(3):
                    model.fusion.weight[0, 16 * index, 0, 0] = index + 1
                model.head.conv.weight[:, 0, 1, 1] = 0.25
                model.head.conv.bias.copy_(torch.linspace(-0.1, 0.1, 3 * scale**2))
            coarse_inputs, fusion_inputs = {}, []
            handles = []
            for name in FACTORS:
                branch = model.branches[f"{name}_branch"]

                def capture(_module, args, name=name):
                    coarse_inputs[name] = args[0].detach().numpy().astype(np.float64)

                handles.append(branch.conv1.register_forward_pre_hook(capture))
            handles.append(
                model.fusion.register_forward_pre_hook(
                    lambda _module, args: fusion_inputs.append(
                        args[0].detach().numpy().astype(np.float64)
                    )
                )
            )
            try:
                for height, width in ((1, 1), (1, 3), (3, 1), (2, 3), (3, 5), (5, 7), (7, 9)):
                    y, x = np.mgrid[:height, :width]
                    ramp = np.stack(((y + x) / 32, y / 16, x / 16)).astype(np.float32)[None]
                    fixtures = [("ramp", ramp)]
                    for row, column in sorted(
                        {(0, 0), (height // 2, width // 2), (height - 1, width - 1)}
                    ):
                        impulse = np.zeros((1, 3, height, width), dtype=np.float32)
                        impulse[0, :, row, column] = (1, 0.5, 0.25)
                        fixtures.append((f"impulse-{row}-{column}", impulse))
                    for label, rgb in fixtures:
                        with self.subTest(scale=scale, shape=(height, width), fixture=label):
                            actual = model(torch.from_numpy(rgb)).detach().numpy()
                            stem = rgb[:, [c % 3 for c in range(16)]].astype(np.float64)
                            branches = []
                            for index, (name, factor) in enumerate(FACTORS.items()):
                                coarse = _box_reference(stem, factor)
                                restored = _bilinear_reference(coarse, factor, height, width)
                                np.testing.assert_allclose(
                                    coarse_inputs[name], coarse, rtol=0, atol=1e-7
                                )
                                np.testing.assert_allclose(
                                    fusion_inputs[-1][:, index * 16 : (index + 1) * 16],
                                    restored,
                                    rtol=0,
                                    atol=1e-7,
                                )
                                branches.append(restored[:, :1])
                            merged = stem[:, :1] + 0.1 * sum(
                                (i + 1) * v for i, v in enumerate(branches)
                            )
                            phases = np.broadcast_to(
                                0.25 * merged, (1, 3 * scale**2, height, width)
                            ).copy()
                            phases += model.head.conv.bias.detach().numpy()[None, :, None, None]
                            expected = _bilinear_reference(
                                rgb.astype(np.float64), scale, height * scale, width * scale
                            ) + _shuffle_reference(phases, scale)
                            np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-7)
            finally:
                for handle in handles:
                    handle.remove()

    def test_odd_grid_reference_distinguishes_stretched_resize(self):
        # An explicit anti-regression witness: 5-pixel ramp, factor-2 box means
        # [0.5,2.5,4]. Integer expansion gives [0.5,1,2,2.875,3.625], while
        # interpolation straight to length 5 puts coarse centers elsewhere.
        rgb = torch.arange(5, dtype=torch.float32).view(1, 1, 1, 5).expand(1, 16, 1, 5)
        branch = MultiscaleSR(2).branches["half_branch"]
        with torch.no_grad():
            branch.conv2.weight.zero_()
            branch.conv2.bias.zero_()
        expected = torch.tensor([0.5, 1.0, 2.0, 2.875, 3.625])
        self.assertTrue(torch.equal(branch(rgb)[0, 0, 0], expected))
        stretched = torch.nn.functional.interpolate(
            torch.tensor([0.5, 2.5, 4.0]).view(1, 1, 1, 3),
            size=(1, 5),
            mode="bilinear",
            align_corners=False,
        )[0, 0, 0]
        self.assertGreater(torch.max(torch.abs(expected - stretched)).item(), 0.3)

    def test_each_ablation_isolates_nonzero_branch_contribution(self):
        for scale in (2, 4):
            full = MultiscaleSR(scale)
            with torch.no_grad():
                full.head.conv.weight.normal_(0, 0.02)
                full.head.conv.bias.fill_(0.03)
                full.fusion.bias.fill_(0.04)
            rgb = torch.rand(1, 3, 5, 7)
            slots = []
            hook = full.fusion.register_forward_pre_hook(
                lambda _m, args: slots.append(args[0].detach().numpy().astype(np.float64))
            )
            full_result = full(rgb).detach().numpy()
            hook.remove()
            for index, name in enumerate(FACTORS):
                with self.subTest(scale=scale, removed=name):
                    ablated = MultiscaleSR(scale, f"no_{name}")
                    ablated.load_state_dict(full.state_dict(), strict=True)
                    ablated_slots = []
                    hook = ablated.fusion.register_forward_pre_hook(
                        lambda _m, args: ablated_slots.append(
                            args[0].detach().numpy().astype(np.float64)
                        )
                    )
                    with patch.object(
                        ablated.branches[f"{name}_branch"],
                        "forward",
                        side_effect=AssertionError("disabled branch executed"),
                    ):
                        result = ablated(rgb).detach().numpy()
                    hook.remove()
                    for slot in range(3):
                        value = ablated_slots[0][:, 16 * slot : 16 * (slot + 1)]
                        expected = (
                            np.zeros_like(value)
                            if slot == index
                            else slots[0][:, 16 * slot : 16 * (slot + 1)]
                        )
                        np.testing.assert_array_equal(value, expected)
                    feature = slots[0][:, 16 * index : 16 * (index + 1)]
                    fusion_weights = (
                        full.fusion.weight.detach()
                        .numpy()
                        .astype(np.float64)[:, 16 * index : 16 * (index + 1)]
                    )
                    delta = 0.1 * _conv_reference(feature, fusion_weights)
                    phases = _conv_reference(
                        delta, full.head.conv.weight.detach().numpy().astype(np.float64)
                    )
                    contribution = _shuffle_reference(phases, scale)
                    self.assertGreater(np.max(np.abs(contribution)), 1e-6)
                    np.testing.assert_allclose(
                        full_result - result, contribution, rtol=1e-4, atol=2e-6
                    )

    def test_input_contract_budget_before_scan_and_unclipped_output(self):
        model = MultiscaleSR(4)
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
        with patch.object(model.stem, "forward", side_effect=AssertionError("trunk called")):
            for index, rgb in enumerate(invalid):
                with self.subTest(case=index), self.assertRaises((TypeError, ValueError)):
                    model(rgb)
        with patch("torch.isfinite", side_effect=AssertionError("oversized input scanned")):
            with self.assertRaisesRegex(ValueError, "budget"):
                model(torch.zeros(2, 3, 64, 64))
        with self.assertRaisesRegex(ValueError, "parameters.*FP32"):
            model.double()(torch.zeros(1, 3, 1, 1))
        with self.assertRaisesRegex(ValueError, "same device"):
            MultiscaleSR(2).to("meta")(torch.zeros(1, 3, 1, 1))
        model = MultiscaleSR(4)
        with torch.no_grad():
            boundary = model(torch.zeros(4, 3, 32, 32))
            self.assertEqual(boundary.shape, (4, 3, 128, 128))
            model.head.conv.bias[:16].fill_(-0.5)
            model.head.conv.bias[16:].fill_(1.5)
            result = model(torch.zeros(1, 3, 1, 1))
        self.assertTrue(torch.equal(result[:, :1], torch.full_like(result[:, :1], -0.5)))
        self.assertTrue(torch.equal(result[:, 1:], torch.full_like(result[:, 1:], 1.5)))

    def test_real_updates_branch_gradients_safe_checkpoint_and_exact_next_update(self):
        for scale in (2, 4):
            for variant in VARIANTS:
                with (
                    self.subTest(scale=scale, variant=variant),
                    tempfile.TemporaryDirectory(prefix="repixel-a044-") as temporary,
                ):
                    started = time.monotonic()
                    directory = Path(temporary)
                    rgb, target, manifest = _fixture(directory, scale)
                    model = MultiscaleSR(scale, variant)
                    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
                    initial = {name: p.detach().clone() for name, p in model.named_parameters()}
                    for step in range(2):
                        self.assertLess(time.monotonic() - started, 60)
                        optimizer.zero_grad(set_to_none=True)
                        loss = (model(rgb) - target).square().mean()
                        self.assertTrue(torch.isfinite(loss))
                        loss.backward()
                        for name, parameter in model.named_parameters():
                            inactive = (
                                name.startswith("branches.")
                                and name.split(".")[1].removesuffix("_branch")
                                not in model.enabled_branches
                            )
                            if inactive:
                                self.assertIsNone(parameter.grad)
                                continue
                            self.assertIsNotNone(parameter.grad)
                            self.assertTrue(torch.isfinite(parameter.grad).all())
                            if step == 0 and not name.startswith("head."):
                                self.assertEqual(torch.count_nonzero(parameter.grad).item(), 0)
                            else:
                                self.assertGreater(
                                    torch.count_nonzero(parameter.grad).item(), 0, name
                                )
                        if variant != "full":
                            index = list(FACTORS).index(variant.removeprefix("no_"))
                            self.assertEqual(
                                torch.count_nonzero(
                                    model.fusion.weight.grad[:, 16 * index : 16 * (index + 1)]
                                ).item(),
                                0,
                            )
                        optimizer.step()
                        type(self).updates += 1
                    for name, parameter in model.named_parameters():
                        inactive = (
                            name.startswith("branches.")
                            and name.split(".")[1].removesuffix("_branch")
                            not in model.enabled_branches
                        )
                        self.assertEqual(torch.equal(initial[name], parameter), inactive, name)
                    self.assertFalse(torch.equal(model(rgb), bilinear_baseline(rgb, scale)))
                    rgb_grad = rgb.clone().requires_grad_(True)
                    model(rgb_grad).square().mean().backward()
                    self.assertTrue(torch.isfinite(rgb_grad.grad).all())
                    self.assertGreater(torch.count_nonzero(rgb_grad.grad).item(), 0)
                    optimizer.zero_grad(set_to_none=True)
                    config = model.to_config()
                    protocol_hash = _digest({"id": "A044-original-ramp-plumbing-v1", "updates": 3})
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
                            "run_id": f"a044-{variant}-{scale}",
                            "parent_run_id": None,
                            "parent_checkpoint_hash": None,
                        },
                    }
                    path = directory / "model.ckpt"
                    digest = save_checkpoint(path, payload)
                    raw = path.read_bytes()
                    magic, stored, body = raw.split(b"\n", 2)
                    self.assertEqual(magic, b"REPIXEL-CKPT-1")
                    self.assertEqual(stored.decode(), digest)
                    self.assertEqual(hashlib.sha256(body).hexdigest(), digest)
                    loaded = load_checkpoint(
                        path,
                        expected_config_hash=_digest(config),
                        expected_manifest_hash=_digest(manifest),
                    )
                    self.assertEqual(loaded["completed_steps"], 2)
                    self.assertEqual(loaded["protocol_hash"], protocol_hash)
                    restored = build_model(loaded["config"])
                    restored.load_state_dict(loaded["model"], strict=True)
                    resumed = torch.optim.Adam(restored.parameters(), lr=0.001)
                    resumed.load_state_dict(loaded["optimizer"])
                    self.assertTrue(torch.equal(restored(rgb), model(rgb)))
                    for candidate, opt in ((model, optimizer), (restored, resumed)):
                        self.assertLess(time.monotonic() - started, 60)
                        opt.zero_grad(set_to_none=True)
                        (candidate(rgb) - target).square().mean().backward()
                        opt.step()
                        type(self).updates += 1
                    for name, value in model.state_dict().items():
                        self.assertTrue(torch.equal(value, restored.state_dict()[name]), name)
                    self.assertTrue(torch.equal(restored(rgb), model(rgb)))
                    other_variant = "no_half" if variant == "full" else "full"
                    with self.assertRaisesRegex(ValueError, "trusted expected"):
                        load_checkpoint(
                            path,
                            expected_config_hash=_digest(default_config(scale, other_variant)),
                            expected_manifest_hash=_digest(manifest),
                        )
                    with self.assertRaisesRegex(ValueError, "trusted expected"):
                        load_checkpoint(
                            path,
                            expected_config_hash=_digest(config),
                            expected_manifest_hash="0" * 64,
                        )
                    with self.assertRaises(RuntimeError):
                        MultiscaleSR(4 if scale == 2 else 2, variant).load_state_dict(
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
