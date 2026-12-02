"""Original, bounded CPU checkpoint inference; no acquired weights/quality claims."""

from copy import deepcopy
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

from repixel.data.degradation import make_pair
from repixel.data.manifests import content_digest, validate_manifest
from repixel.data.synthetic import generate_spatial
from repixel.inference import spatial as inference
from repixel.training.checkpoint import load_checkpoint, save_checkpoint


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_HASH = hashlib.sha256((ROOT / "research/implementation_spec.md").read_bytes()).hexdigest()
HAS_TORCH = importlib.util.find_spec("torch") is not None
ARCHITECTURES = ("Plain24-R", "Res16x3-R")


def configuration(architecture="Plain24-R", scale=2):
    if architecture == "Plain24-R":
        from repixel.models.spatial.cnn import default_config
    else:
        from repixel.models.spatial.residual import default_config
    return {
        "schema_version": 1,
        "recipe_id": "spatial-mse-plumbing-v1",
        "protocol": {
            "id": "ReplicateResidual-SDR-v1",
            "sha256": PROTOCOL_HASH,
            "color_profile": "linear_srgb_d65_sdr_v1",
            "exposure": 1.0,
        },
        "model": default_config(scale),
        "engine": {
            "device": "cpu",
            "precision": "fp32",
            "loss": "mse",
            "batch_size": 1,
            "accumulation_steps": 2,
            "max_steps": 4,
            "max_wall_seconds": 15.0,
        },
        "optimizer": {
            "name": "Adam",
            "lr": 0.001,
            "betas": [0.9, 0.999],
            "eps": 1e-8,
            "weight_decay": 0.0,
            "amsgrad": False,
        },
        "seed": 19,
        "reproducibility": {"threads": 1, "deterministic": True},
        "data": {
            "split": "train",
            "order": "sample_id_ascending",
            "epochs": 8,
            "input_batch_size": 3,
            "format": "raw-c-order-v1",
        },
    }


def original_input(root, *, scale=2, height=9, width=13, split="train", seed=701):
    """Generate and manifest a new original source; no runtime fallback exists."""
    sample_id = f"a038-{scale}-{height}-{width}-{split}-{seed}"
    hr, metadata = generate_spatial(
        {
            "family": "texture",
            "height": height * scale,
            "width": width * scale,
            "seed": seed,
            "split": split,
            "source_id": f"source-{sample_id}",
        }
    )
    lr, hr, degradation = make_pair(hr, scale=scale, source_id=metadata["source_id"], seed=seed)
    record = {
        key: deepcopy(metadata[key])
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
        sample_id=sample_id,
        scale=scale,
        degradation=degradation,
        metadata={"source_manifest": metadata["source_manifest"]},
    )
    for name, value in (("lr", lr), ("hr", hr)):
        raw = value.tobytes(order="C")
        filename = f"{sample_id}-{name}.f32"
        (root / filename).write_bytes(raw)
        record[name] = {
            "path": filename,
            "dtype": "<f4",
            "shape": list(value.shape),
            "sha256": content_digest(raw, dtype="<f4", shape=tuple(value.shape)),
        }
    manifest = {"schema_version": 1, "schema_id": "SampleRecord-v1", "records": [record]}
    validate_manifest(manifest)
    return lr, manifest


def original_checkpoint(root, *, architecture="Plain24-R", scale=2):
    """An actual A027 serialization with nonzero *untrained* original weights."""
    import torch

    config = configuration(architecture, scale)
    _, manifest = original_input(root, scale=scale)
    if architecture == "Plain24-R":
        from repixel.models.spatial.cnn import build_model
    else:
        from repixel.models.spatial.residual import build_model
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(401)
        model = build_model(config["model"])
        with torch.no_grad():
            head = model.head.conv
            head.weight.copy_(
                torch.linspace(
                    -0.025, 0.025, head.weight.numel(), dtype=torch.float32, device="cpu"
                ).reshape_as(head.weight)
            )
            head.bias.copy_(
                torch.linspace(-0.03, 0.03, head.bias.numel(), dtype=torch.float32, device="cpu")
            )
        rng = torch.get_rng_state()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001, betas=(0.9, 0.999), eps=1e-8)
    payload = {
        "checkpoint_version": 1,
        "model": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "scheduler": None,
        "rng": {
            "python": random.Random(19).getstate(),
            "numpy": np.random.RandomState(19).get_state(),
            "torch": rng,
        },
        "data_cursor": {"batch_index": 0, "sample_offset": 0},
        "completed_steps": 0,
        "config": config,
        "config_hash": inference.canonical_json_hash(config),
        "protocol_hash": PROTOCOL_HASH,
        "manifest": manifest,
        "manifest_hash": inference.canonical_json_hash(manifest),
        "source_hashes": {
            record["source_id"]: record["provenance"]["source_manifest_sha256"]
            for record in manifest["records"]
        },
        "lineage": {
            "run_id": "a038-original-untrained-checkpoint",
            "parent_run_id": None,
            "parent_checkpoint_hash": None,
        },
    }
    path = root / f"{architecture}-{scale}.rpx"
    digest = save_checkpoint(path, payload)
    return path, digest, payload, model.eval()


def load(path, digest, payload, **kwargs):
    options = {
        "expected_config": payload["config"],
        "expected_manifest": payload["manifest"],
        "expected_protocol_hash": PROTOCOL_HASH,
        "expected_checkpoint_hash": digest,
    }
    options.update(kwargs)
    return inference.load_spatial_checkpoint(path, **options)


def predict(predictor, value, manifest, *, layout="CHW", tile_size=None, **kwargs):
    options = {
        "layout": layout,
        "scale": predictor.model_config["scale"],
        "color_profile": "linear_srgb_d65_sdr_v1",
        "exposure": 1.0,
        "input_manifest": manifest,
        "expected_input_manifest_hash": inference.canonical_json_hash(manifest),
        "sample_ids": [record["sample_id"] for record in manifest["records"]],
        "tile_size": tile_size,
    }
    options.update(kwargs)
    return predictor.predict(value, **options)


def training_composition(root, architecture, scale):
    """Run an accepted A037 recipe in a fresh process and infer unseen originals."""
    import torch

    spec = importlib.util.spec_from_file_location(
        "a038_accepted_training", ROOT / "training/train_spatial.py"
    )
    training = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(training)
    root = Path(root)
    config = training.default_config(scale, architecture)
    assert config == configuration(architecture, scale)
    config["engine"]["max_steps"] = 2
    records = []
    for seed in (801, 802, 803):
        _, document = original_input(root, scale=scale, height=3, width=4, seed=seed)
        records.extend(document["records"])
    lr, inputs = original_input(
        root, scale=scale, height=17, width=19, split="validation", seed=804
    )
    manifest = {
        "schema_version": 1,
        "schema_id": "SampleRecord-v1",
        "records": records + inputs["records"],
    }
    validate_manifest(manifest)
    result = training.run_training(
        config,
        manifest,
        data_root=root,
        tracking_dir=root / "tracking",
        expected_config_hash=training.canonical_hash(config),
        expected_manifest_hash=training.canonical_hash(manifest),
        expected_protocol_hash=PROTOCOL_HASH,
    )
    assert result["result"]["status"] == "completed", result
    assert result["result"]["steps_this_run"] == 2, result
    predictor = inference.load_spatial_checkpoint(
        result["checkpoint_path"],
        expected_config=config,
        expected_manifest=manifest,
        expected_protocol_hash=PROTOCOL_HASH,
        expected_checkpoint_hash=result["checkpoint_hash"],
    )
    assert torch.count_nonzero(predictor._model.head.conv.weight).item() > 0
    full, full_record = predict(predictor, torch.from_numpy(lr), inputs)
    tiled, record = predict(predictor, torch.from_numpy(lr), inputs, tile_size=(5, 7))
    torch.testing.assert_close(tiled, full, atol=2e-6, rtol=2e-6)
    assert record["checkpoint"]["completed_steps"] == 2
    assert record["checkpoint"]["body_sha256"] == result["checkpoint_hash"]
    assert record["input"]["samples"][0]["split"] == "validation"
    assert (
        full_record["input"]["manifest_sha256"]
        != record["checkpoint"]["checkpoint_manifest_sha256"]
    )
    return {
        "architecture": architecture,
        "scale": scale,
        "actual_returned_optimizer_updates": result["result"]["steps_this_run"],
        "checkpoint_body_sha256": result["checkpoint_hash"],
        "output_shape": list(full.shape),
        "maximum_absolute_fp32_tile_difference": float((tiled - full).abs().max()),
        "quality_claim": None,
    }


class LocalIOTests(unittest.TestCase):
    def test_help_does_not_import_optional_torch_or_training_script(self):
        code = """import importlib.util,sys
spec=importlib.util.spec_from_file_location('inference_cli',sys.argv[1])
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
assert 'torch' not in sys.modules
assert 'training.train_spatial' not in sys.modules
module.main(['--help'])
"""
        result = subprocess.run(
            [sys.executable, "-c", code, str(ROOT / "inference/spatial.py")],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--checkpoint-hash", result.stdout)
        self.assertIn("--input-manifest-hash", result.stdout)

    def test_json_bounds_duplicates_nonfinite_and_links(self):
        with tempfile.TemporaryDirectory(prefix="repixel-a038-json-") as directory:
            path = Path(directory) / "record.json"
            for raw in (
                b'{"x":1,"x":2}',
                b'{"x":NaN}',
                b'{"x":Infinity}',
                b'{"x":' + b"[" * 40 + b"0" + b"]" * 40 + b"}",
                b"[]",
                b'{"x":',
            ):
                with self.subTest(raw=raw[:32]):
                    path.write_bytes(raw)
                    with self.assertRaises(ValueError):
                        inference.load_json_document(path)
            path.write_bytes(b"{}")
            alias = path.with_name("link.json")
            alias.symlink_to(path)
            with self.assertRaises(OSError):
                inference.load_json_document(alias)
            with path.open("wb") as stream:
                stream.truncate(inference.MAX_JSON_BYTES + 1)
            with self.assertRaises(ValueError):
                inference.load_json_document(path)


@unittest.skipUnless(HAS_TORCH, "optional CPU PyTorch unavailable")
class SpatialInferenceTests(unittest.TestCase):
    tile_errors = []
    training_receipts = []

    @classmethod
    def setUpClass(cls):
        import torch

        cls.torch = torch
        cls.saved_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        cls.torch.set_num_threads(cls.saved_threads)
        print(
            "A038_TILE_RECEIPT="
            + json.dumps(
                {
                    "comparisons": len(cls.tile_errors),
                    "maximum_absolute_fp32_difference": max(cls.tile_errors, default=0.0),
                    "allowed_atol": 2e-6,
                    "allowed_rtol": 2e-6,
                    "heads": "nonzero original untrained fixtures; no quality/training claim",
                    "actual_training_updates_in_these_fixtures": 0,
                },
                sort_keys=True,
            )
        )
        if cls.training_receipts:
            print("A038_TRAINING_RECEIPT=" + json.dumps(cls.training_receipts, sort_keys=True))

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="repixel-a038-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_real_checkpoint_inference_both_architectures_and_native_scales(self):
        for architecture in ARCHITECTURES:
            for scale in (2, 4):
                with self.subTest(architecture=architecture, scale=scale):
                    path, digest, payload, model = original_checkpoint(
                        self.root, architecture=architecture, scale=scale
                    )
                    lr, manifest = original_input(
                        self.root, scale=scale, split="validation", seed=702
                    )
                    value = self.torch.from_numpy(lr)
                    predictor = load(path, digest, payload)
                    actual, record = predict(predictor, value, manifest)
                    with self.torch.inference_mode():
                        expected = model(value.unsqueeze(0))[0]
                    self.assertTrue(self.torch.equal(actual, expected))
                    self.assertEqual(list(actual.shape), [3, 9 * scale, 13 * scale])
                    self.assertFalse(actual.requires_grad)
                    self.assertEqual(record["execution"]["actual_device"], "cpu")
                    self.assertIsNone(record["execution"]["fallback"])
                    self.assertEqual(record["checkpoint"]["body_sha256"], digest)
                    self.assertNotEqual(digest, hashlib.sha256(path.read_bytes()).hexdigest())
                    self.assertEqual(
                        record["checkpoint"]["checkpoint_manifest_sha256"], payload["manifest_hash"]
                    )
                    self.assertNotEqual(
                        record["input"]["manifest_sha256"], payload["manifest_hash"]
                    )
                    self.assertEqual(record["input"]["samples"][0]["split"], "validation")
                    self.assertEqual(record["model"]["architecture"], architecture)
                    self.assertEqual(
                        record["model"]["parameter_count"],
                        sum(p.numel() for p in model.parameters()),
                    )
                    self.assertEqual(
                        record["output"]["raw_sha256"],
                        hashlib.sha256(actual.numpy().tobytes()).hexdigest(),
                    )

    def test_nonzero_head_tile_full_agreement_global_borders_phase_and_odd_sizes(self):
        for architecture in ARCHITECTURES:
            for scale in (2, 4):
                path, digest, payload, model = original_checkpoint(
                    self.root, architecture=architecture, scale=scale
                )
                self.assertGreater(int(self.torch.count_nonzero(model.head.conv.weight)), 0)
                predictor = load(path, digest, payload)
                for height, width, tiles in (
                    (17, 19, ((5, 7), (3, 5))),
                    (1, 1, ((1, 1),)),
                    (1, 7, ((1, 2),)),
                    (7, 1, ((2, 1),)),
                    (2, 3, ((1, 1),)),
                ):
                    lr, manifest = original_input(
                        self.root, scale=scale, height=height, width=width, split="test", seed=703
                    )
                    value = self.torch.from_numpy(lr)
                    full, _ = predict(predictor, value, manifest)
                    for tile in tiles:
                        with self.subTest(
                            architecture=architecture, scale=scale, shape=(height, width), tile=tile
                        ):
                            tiled, record = predict(predictor, value, manifest, tile_size=tile)
                            error = float((full - tiled).abs().max())
                            self.tile_errors.append(error)
                            self.torch.testing.assert_close(tiled, full, atol=2e-6, rtol=2e-6)
                            halo = 4 if architecture == "Plain24-R" else 8
                            self.assertEqual(record["tiling"]["required_halo_lr"], halo)
                            coverage = np.zeros((height * scale, width * scale), dtype=np.uint8)
                            for geometry in record["tiling"]["tiles"]:
                                y0, x0, y1, x1 = geometry["core_lr_yxyx"]
                                self.assertEqual(
                                    geometry["read_lr_yxyx"],
                                    [
                                        max(0, y0 - halo),
                                        max(0, x0 - halo),
                                        min(height, y1 + halo),
                                        min(width, x1 + halo),
                                    ],
                                )
                                wy0, wx0, wy1, wx1 = geometry["write_hr_yxyx"]
                                coverage[wy0:wy1, wx0:wx1] += 1
                            self.assertTrue(np.all(coverage == 1))

    def test_nonzero_head_really_requires_learned_halo(self):
        for architecture in ARCHITECTURES:
            with self.subTest(architecture=architecture):
                path, digest, payload, model = original_checkpoint(
                    self.root, architecture=architecture
                )
                lr, manifest = original_input(self.root, height=21, width=23, split="test")
                predictor = load(path, digest, payload)
                full, _ = predict(predictor, self.torch.from_numpy(lr), manifest)
                with self.torch.inference_mode():
                    incorrect = model(self.torch.from_numpy(lr[:, 6:11, 7:13]).unsqueeze(0))[0]
                correct = full[:, 12:22, 14:26]
                self.assertGreater(float((incorrect - correct).abs().max()), 1e-4)

    def test_nchw_batch_order_and_noncontiguous_chw_are_explicit(self):
        path, digest, payload, _ = original_checkpoint(self.root)
        first, manifest = original_input(self.root, split="test", seed=704)
        second, second_manifest = original_input(self.root, split="test", seed=705)
        manifest["records"].extend(second_manifest["records"])
        predictor = load(path, digest, payload)
        batch = self.torch.from_numpy(np.stack((first, second)))
        full, _ = predict(predictor, batch, manifest, layout="NCHW")
        tiled, record = predict(predictor, batch, manifest, layout="NCHW", tile_size=(3, 5))
        self.torch.testing.assert_close(full, tiled, atol=2e-6, rtol=2e-6)
        self.assertEqual(record["output"]["layout"], "NCHW")
        with self.assertRaisesRegex(ValueError, "content hash"):
            predict(predictor, batch.flip(0), manifest, layout="NCHW")
        manifest["records"] = manifest["records"][:1]
        noncontiguous = batch[0].transpose(1, 2).contiguous().transpose(1, 2)
        self.assertFalse(noncontiguous.is_contiguous())
        result, _ = predict(predictor, noncontiguous, manifest, tile_size=(3, 5))
        self.torch.testing.assert_close(result, full[0], atol=2e-6, rtol=2e-6)

    def test_unclipped_predictions_and_raw_output_identity(self):
        path, _, payload, _ = original_checkpoint(self.root)
        payload["model"]["head.conv.bias"].fill_(2.0)
        digest = save_checkpoint(path, payload)
        lr, manifest = original_input(self.root, split="test")
        predictor = load(path, digest, payload)
        output, record = predict(predictor, self.torch.from_numpy(lr), manifest)
        self.assertGreater(float(output.max()), 1.0)
        self.assertEqual(record["output"]["range_policy"], "unclipped")
        paths = inference.write_prediction(self.root / "output", output, record)
        raw = Path(paths["prediction"]).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), record["output"]["raw_sha256"])
        restored = np.frombuffer(raw, dtype="<f4").reshape(record["output"]["shape"])
        np.testing.assert_array_equal(restored, output.numpy())
        self.assertEqual(json.loads(Path(paths["record"]).read_text()), record)
        with self.assertRaises(FileExistsError):
            inference.write_prediction(self.root / "output", output, record)
        changed = output.clone()
        changed[0, 0, 0] += 1
        with self.assertRaisesRegex(ValueError, "content"):
            inference.write_prediction(self.root / "other-output", changed, record)
        self.assertFalse((self.root / "other-output").exists())

    def test_checkpoint_and_inference_preserve_rng_and_runtime_globals(self):
        path, digest, payload, _ = original_checkpoint(self.root)
        lr, manifest = original_input(self.root, split="test")
        python_state = random.getstate()
        numpy_state = np.random.get_state()
        torch_state = self.torch.get_rng_state().clone()
        globals_before = (
            self.torch.get_num_threads(),
            self.torch.get_default_dtype(),
            self.torch.get_default_device(),
            self.torch.are_deterministic_algorithms_enabled(),
        )
        predictor = load(path, digest, payload)
        predict(predictor, self.torch.from_numpy(lr), manifest, tile_size=4)
        self.assertEqual(random.getstate(), python_state)
        numpy_after = np.random.get_state()
        self.assertEqual(numpy_after[0], numpy_state[0])
        np.testing.assert_array_equal(numpy_after[1], numpy_state[1])
        self.assertEqual(numpy_after[2:], numpy_state[2:])
        self.assertTrue(self.torch.equal(self.torch.get_rng_state(), torch_state))
        self.assertEqual(
            globals_before,
            (
                self.torch.get_num_threads(),
                self.torch.get_default_dtype(),
                self.torch.get_default_device(),
                self.torch.are_deterministic_algorithms_enabled(),
            ),
        )
        with (
            self.torch.autocast("cpu", dtype=self.torch.bfloat16),
            self.assertRaisesRegex(ValueError, "autocast"),
        ):
            predict(predictor, self.torch.from_numpy(lr), manifest)

    def test_checkpoint_body_snapshot_resists_source_path_replacement(self):
        path, digest, payload, reference = original_checkpoint(self.root)
        replacement = deepcopy(payload)
        replacement["model"]["head.conv.bias"].add_(3)
        seen = []

        def replace_source(snapshot, **kwargs):
            self.assertNotEqual(Path(snapshot), path)
            seen.append(Path(snapshot))
            save_checkpoint(path, replacement)
            return load_checkpoint(snapshot, **kwargs)

        with mock.patch.object(inference, "load_checkpoint", side_effect=replace_source):
            predictor = load(path, digest, payload)
        self.assertFalse(seen[0].exists())
        lr, manifest = original_input(self.root, split="test")
        actual, record = predict(predictor, self.torch.from_numpy(lr), manifest)
        with self.torch.inference_mode():
            expected = reference(self.torch.from_numpy(lr).unsqueeze(0))[0]
        self.assertTrue(self.torch.equal(actual, expected))
        self.assertEqual(record["checkpoint"]["body_sha256"], digest)
        with self.assertRaisesRegex(ValueError, "expected_checkpoint_hash"):
            load(path, digest, payload)

    def test_corrupt_checkpoint_body_header_format_and_trusted_hash(self):
        path, digest, payload, _ = original_checkpoint(self.root)
        original = path.read_bytes()
        for kind in ("body", "header", "format", "truncated", "trusted_whole_file_hash"):
            with self.subTest(kind=kind):
                raw = bytearray(original)
                expected = digest
                if kind == "body":
                    raw[-1] ^= 1
                elif kind == "header":
                    raw[len(b"REPIXEL-CKPT-1\n")] = ord("x")
                elif kind == "format":
                    raw[0] = ord("!")
                elif kind == "truncated":
                    raw = raw[:10]
                else:
                    expected = hashlib.sha256(original).hexdigest()
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    load(path, expected, payload)
        path.write_bytes(original)
        alias = self.root / "alias.rpx"
        alias.symlink_to(path)
        with self.assertRaises(OSError):
            load(alias, digest, payload)

    def test_strict_checkpoint_weight_keys_shapes_dtypes_and_finiteness(self):
        path, _, payload, _ = original_checkpoint(self.root)
        key = "head.conv.weight"
        for kind in ("missing", "extra", "shape", "double", "half", "numpy"):
            altered = deepcopy(payload)
            state = altered["model"]
            if kind == "missing":
                del state[key]
            elif kind == "extra":
                state["unexpected"] = self.torch.ones(1)
            elif kind == "shape":
                state[key] = state[key][:1].clone()
            elif kind in ("double", "half"):
                state[key] = getattr(state[key], kind)()
            else:
                state[key] = state[key].numpy()
            with self.subTest(kind=kind):
                digest = save_checkpoint(path, altered)
                with (
                    mock.patch.object(
                        self.torch.nn.Module,
                        "load_state_dict",
                        side_effect=AssertionError("state applied before validation"),
                    ),
                    self.assertRaisesRegex(ValueError, "model state"),
                ):
                    load(path, digest, altered)

    def test_rechecksummed_nonfinite_serialized_weights_reject_before_state_application(self):
        path, _, payload, _ = original_checkpoint(self.root)
        body = path.read_bytes().split(b"\n", 2)[2]
        original_tree = json.loads(body)
        for value in (float("nan"), float("inf")):
            tree = deepcopy(original_tree)
            model_node = dict(tree["v"])["model"]
            weight = dict(model_node["v"])["head.conv.weight"]
            raw = bytearray(base64.b64decode(weight["data"]))
            raw[:4] = np.array([value], dtype="<f4").tobytes()
            weight["data"] = base64.b64encode(raw).decode("ascii")
            changed_body = json.dumps(tree, sort_keys=True, separators=(",", ":")).encode()
            digest = hashlib.sha256(changed_body).hexdigest()
            path.write_bytes(b"REPIXEL-CKPT-1\n" + digest.encode() + b"\n" + changed_body)
            with (
                self.subTest(value=str(value)),
                mock.patch.object(
                    self.torch.nn.Module,
                    "load_state_dict",
                    side_effect=AssertionError("nonfinite state applied"),
                ),
                self.assertRaisesRegex(ValueError, "nonfinite"),
            ):
                load(path, digest, payload)

    def test_mismatched_full_config_manifest_protocol_and_declared_step_count(self):
        path, digest, payload, _ = original_checkpoint(self.root)
        config = deepcopy(payload["config"])
        config["optimizer"]["lr"] = 0.002
        with self.assertRaisesRegex(ValueError, "config hash"):
            load(path, digest, payload, expected_config=config)
        _, other_manifest = original_input(self.root, seed=799)
        with self.assertRaisesRegex(ValueError, "manifest hash"):
            load(path, digest, payload, expected_manifest=other_manifest)
        altered = deepcopy(payload)
        altered["protocol_hash"] = "a" * 64
        changed_hash = save_checkpoint(path, altered)
        with self.assertRaisesRegex(ValueError, "protocol hash"):
            load(path, changed_hash, altered)
        altered["protocol_hash"] = PROTOCOL_HASH
        altered["completed_steps"] = 5
        changed_hash = save_checkpoint(path, altered)
        with self.assertRaisesRegex(ValueError, "completed_steps"):
            load(path, changed_hash, altered)

    def test_complete_run_model_config_rejects_substitutions_before_allocation(self):
        config = configuration()
        changes = (
            ("schema_version", True),
            ("recipe_id", "S1"),
            ("model.architecture", "unknown"),
            ("model.scale", 3),
            ("model.parameter_count", 1),
            ("model.settings.output_clamp", True),
            ("model.settings.convolution.padding_mode", "zeros"),
            ("engine.precision", "fp16"),
            ("engine.device", "cuda"),
            ("engine.loss", "l1"),
            ("engine.batch_size", True),
            ("engine.max_steps", 513),
            ("optimizer.betas", [0.8, 0.999]),
            ("optimizer.lr", 1),
            ("optimizer.eps", float("nan")),
            ("seed", 2**32),
            ("data.epochs", 1025),
            ("reproducibility.threads", 2),
            ("protocol.exposure", 1),
        )
        from repixel.models.spatial import cnn

        for path, value in changes:
            altered = deepcopy(config)
            target = altered
            parts = path.split(".")
            for part in parts[:-1]:
                target = target[part]
            target[parts[-1]] = value
            with (
                self.subTest(path=path),
                mock.patch.object(
                    cnn, "build_model", side_effect=AssertionError("allocated invalid model")
                ),
                self.assertRaises(ValueError),
            ):
                inference.validate_config(altered, expected_protocol_hash=PROTOCOL_HASH)
        for kind in ("extra", "missing"):
            altered = deepcopy(config)
            if kind == "extra":
                altered["model"]["hidden_width"] = 12
            else:
                del altered["model"]["settings"]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                inference.validate_config(altered, expected_protocol_hash=PROTOCOL_HASH)

    def test_unsupported_devices_never_probe_or_fall_back(self):
        path, digest, payload, _ = original_checkpoint(self.root)
        for device in ("cuda", "cuda:0", "vulkan", "auto", "cpu:0", None):
            with (
                self.subTest(device=device),
                mock.patch.object(
                    self.torch.cuda, "is_available", side_effect=AssertionError("GPU probe")
                ),
                mock.patch.object(
                    inference, "_read_regular", side_effect=AssertionError("checkpoint read")
                ),
                self.assertRaisesRegex(ValueError, "unsupported device"),
            ):
                load(path, digest, payload, device=device)

    def test_input_contract_corruption_identity_and_unsupported_scale(self):
        path, digest, payload, _ = original_checkpoint(self.root)
        lr, manifest = original_input(self.root, split="test")
        value = self.torch.from_numpy(lr)
        predictor = load(path, digest, payload)
        cases = (
            {"layout": "HWC"},
            {"layout": "NCHW"},
            {"scale": 3},
            {"scale": 4},
            {"scale": True},
            {"color_profile": "srgb_encoded"},
            {"exposure": 2.0},
            {"exposure": True},
            {"sample_ids": ["unknown"]},
            {"expected_input_manifest_hash": "f" * 64},
            {"tile_size": 0},
            {"tile_size": True},
            {"tile_size": (1, -1)},
        )
        for options in cases:
            with self.subTest(options=options), self.assertRaises(ValueError):
                predict(predictor, value, manifest, **options)
        for kind in (
            "double",
            "half",
            "nan",
            "negative",
            "over_one",
            "changed_bytes",
            "wrong_shape",
        ):
            bad = value.clone()
            if kind in ("double", "half"):
                bad = getattr(bad, kind)()
            elif kind == "wrong_shape":
                bad = bad[:, :-1]
            else:
                bad[0, 0, 0] = {
                    "nan": float("nan"),
                    "negative": -0.1,
                    "over_one": 1.1,
                    "changed_bytes": 0.25,
                }[kind]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                predict(predictor, bad, manifest)
        with self.torch.no_grad():
            predictor._model.head.conv.weight[0, 0, 0, 0] += 0.1
        with self.assertRaisesRegex(ValueError, "changed after"):
            predict(predictor, value, manifest)

    def test_source_descriptor_and_combined_manifest_identity(self):
        path, _, payload, _ = original_checkpoint(self.root)
        _, validation = original_input(self.root, split="validation", seed=708)
        payload["manifest"]["records"].extend(validation["records"])
        payload["manifest_hash"] = inference.canonical_json_hash(payload["manifest"])
        payload["source_hashes"] = {
            r["source_id"]: r["provenance"]["source_manifest_sha256"]
            for r in payload["manifest"]["records"]
        }
        digest = save_checkpoint(path, payload)
        self.assertEqual(load(path, digest, payload).checkpoint_identity["training_split"], "train")
        bad_manifest = deepcopy(payload["manifest"])
        source = bad_manifest["records"][0]["metadata"]["source_manifest"]
        source["source_id"] = "a-different-source"
        bad_manifest["records"][0]["provenance"]["source_manifest_sha256"] = (
            inference.canonical_json_hash(source)
        )
        with self.assertRaisesRegex(ValueError, "source_manifest.source_id"):
            load(path, digest, payload, expected_manifest=bad_manifest)
        missing_source = deepcopy(payload["manifest"])
        del missing_source["records"][0]["metadata"]
        with self.assertRaisesRegex(ValueError, "source_manifest"):
            load(path, digest, payload, expected_manifest=missing_source)

    def test_bounds_reject_before_tensor_copy_model_call_and_output_allocation(self):
        path, digest, payload, _ = original_checkpoint(self.root, scale=4)
        predictor = load(path, digest, payload)
        scalar = self.torch.empty((1, 1, 1), dtype=self.torch.float32)
        for shape, tile_size in (
            ((3, 2000, 2000), None),
            ((3, 600, 600), None),
            ((3, 257, 257), None),
            ((3, 33, 33), 1),
        ):
            value = scalar.expand(shape)
            with (
                self.subTest(shape=shape, tile=tile_size),
                mock.patch.object(
                    self.torch.Tensor,
                    "clone",
                    side_effect=AssertionError("input copied before bounds"),
                ),
                mock.patch.object(
                    predictor._model,
                    "forward",
                    side_effect=AssertionError("model called before bounds"),
                ),
                self.assertRaisesRegex(ValueError, "budget"),
            ):
                predict(predictor, value, payload["manifest"], tile_size=tile_size)

    def test_safe_raw_loader_exact_bytes_no_headers_traversal_or_symlinks(self):
        lr, manifest = original_input(self.root, split="test")
        record = manifest["records"][0]
        args = {
            "expected_manifest_hash": inference.canonical_json_hash(manifest),
            "sample_id": record["sample_id"],
            "scale": 2,
        }
        restored = inference.load_raw_input(self.root, manifest, **args)
        np.testing.assert_array_equal(restored.numpy(), lr)
        path = self.root / record["lr"]["path"]
        original = path.read_bytes()
        for raw in (original[:-1], original + b"x", bytes(len(original))):
            path.write_bytes(raw)
            with self.subTest(length=len(raw)), self.assertRaises(ValueError):
                inference.load_raw_input(self.root, manifest, **args)
        with path.open("wb") as stream:
            np.save(stream, lr, allow_pickle=False)
        with self.assertRaisesRegex(ValueError, "size"):
            inference.load_raw_input(self.root, manifest, **args)
        path.write_bytes(original)
        for filename in ("../escape.f32", "/absolute.f32", "bad\\name.f32"):
            invalid = deepcopy(manifest)
            invalid["records"][0]["lr"]["path"] = filename
            with self.subTest(filename=filename), self.assertRaises(ValueError):
                inference.load_raw_input(
                    self.root,
                    invalid,
                    **(args | {"expected_manifest_hash": inference.canonical_json_hash(invalid)}),
                )
        alias = self.root / "link.f32"
        alias.symlink_to(path)
        invalid = deepcopy(manifest)
        invalid["records"][0]["lr"]["path"] = alias.name
        with self.assertRaises(OSError):
            inference.load_raw_input(
                self.root,
                invalid,
                **(args | {"expected_manifest_hash": inference.canonical_json_hash(invalid)}),
            )
        linked_directory = self.root / "linked"
        linked_directory.symlink_to(self.root, target_is_directory=True)
        invalid["records"][0]["lr"]["path"] = f"linked/{path.name}"
        with self.assertRaises(OSError):
            inference.load_raw_input(
                self.root,
                invalid,
                **(args | {"expected_manifest_hash": inference.canonical_json_hash(invalid)}),
            )

    def test_cli_actual_checkpoint_to_raw_result_and_explicit_failure(self):
        path, digest, payload, _ = original_checkpoint(self.root, architecture="Res16x3-R", scale=4)
        _, manifest = original_input(self.root, scale=4, split="test")
        for name, document in (
            ("config", payload["config"]),
            ("train", payload["manifest"]),
            ("input", manifest),
        ):
            (self.root / f"{name}.json").write_text(json.dumps(document))
        command = [
            sys.executable,
            str(ROOT / "inference/spatial.py"),
            "--checkpoint",
            str(path),
            "--checkpoint-hash",
            digest,
            "--config",
            str(self.root / "config.json"),
            "--config-hash",
            payload["config_hash"],
            "--training-manifest",
            str(self.root / "train.json"),
            "--training-manifest-hash",
            payload["manifest_hash"],
            "--protocol-hash",
            PROTOCOL_HASH,
            "--input-manifest",
            str(self.root / "input.json"),
            "--input-manifest-hash",
            inference.canonical_json_hash(manifest),
            "--input-root",
            str(self.root),
            "--sample-id",
            manifest["records"][0]["sample_id"],
            "--scale",
            "4",
            "--layout",
            "CHW",
            "--color-profile",
            inference.COLOR_PROFILE,
            "--exposure",
            "1",
            "--tile-size",
            "3",
            "5",
            "--output-dir",
            str(self.root / "cli-output"),
        ]
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=20,
            env=os.environ
            | {"OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["status"], "completed")
        output_record = json.loads(Path(receipt["record"]).read_text())
        self.assertEqual(output_record["output"]["shape"], [3, 36, 52])
        self.assertEqual(
            hashlib.sha256(Path(receipt["prediction"]).read_bytes()).hexdigest(),
            receipt["output_raw_sha256"],
        )
        self.assertIsNone(receipt["fallback"])
        result = subprocess.run(
            command + ["--device", "cuda"], capture_output=True, text=True, timeout=20
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("unsupported device", json.loads(result.stderr)["error"])

    @unittest.skipUnless(
        (ROOT / "training/train_spatial.py").is_file(),
        "accepted A037 training recipe is not present in this checkout",
    )
    def test_accepted_training_checkpoints_compose_with_unseen_input_inference(self):
        code = """import importlib.util,json,sys
spec=importlib.util.spec_from_file_location('a038_composition_tests',sys.argv[1])
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
receipt=module.training_composition(sys.argv[2],sys.argv[3],int(sys.argv[4]))
print('A038_COMPOSITION='+json.dumps(receipt,sort_keys=True))
"""
        for architecture, scale in (("Plain24-R", 2), ("Res16x3-R", 4)):
            with self.subTest(architecture=architecture, scale=scale):
                root = self.root / f"composition-{architecture}-{scale}"
                root.mkdir()
                result = subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        code,
                        str(Path(__file__).resolve()),
                        str(root),
                        architecture,
                        str(scale),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=25,
                    env=os.environ
                    | {"OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"},
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                receipts = [
                    line.removeprefix("A038_COMPOSITION=")
                    for line in result.stdout.splitlines()
                    if line.startswith("A038_COMPOSITION=")
                ]
                self.assertEqual(len(receipts), 1, result.stdout)
                receipt = json.loads(receipts[0])
                self.assertEqual(receipt["actual_returned_optimizer_updates"], 2)
                self.assertIsNone(receipt["quality_claim"])
                self.training_receipts.append(receipt)


if __name__ == "__main__":
    unittest.main()
