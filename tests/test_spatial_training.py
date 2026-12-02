"""Real tiny original-data CPU updates; no useful-quality or S1 claim."""

from copy import deepcopy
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


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "spatial_training", ROOT / "training/train_spatial.py"
)
training = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(training)
HAS_TORCH = importlib.util.find_spec("torch") is not None


def original_fixture(root, scale=2):
    """Persist original nonconstant A024 formulas + exact A023 raw pairs explicitly."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    records = []
    for index, (split, family) in enumerate(
        [
            ("train", "texture"),
            ("train", "ramp"),
            ("train", "edge"),
            ("validation", "sinusoid"),
            ("test", "checkerboard"),
        ]
    ):
        hr, metadata = generate_spatial(
            {
                "family": family,
                "height": 3 * scale,
                "width": 4 * scale,
                "seed": 110 + index,
                "split": split,
                "source_id": f"original-a037-{scale}-{index}",
            }
        )
        assert np.ptp(hr) > 0
        lr, hr, degradation = make_pair(
            hr, scale=scale, source_id=metadata["source_id"], seed=metadata["seed"]
        )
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
            sample_id=f"sample-{index}",
            scale=scale,
            degradation=degradation,
            metadata={"source_manifest": metadata["source_manifest"]},
        )
        for name, array in (("lr", lr), ("hr", hr)):
            filename = f"sample-{index}-{name}.bin"
            raw = array.tobytes(order="C")
            (root / filename).write_bytes(raw)
            record[name] = {
                "path": filename,
                "dtype": array.dtype.str,
                "shape": list(array.shape),
                "sha256": content_digest(raw, dtype=array.dtype.str, shape=array.shape),
            }
        records.append(record)
    manifest = {
        "schema_version": 1,
        "schema_id": "SampleRecord-v1",
        "records": list(reversed(records)),
    }
    validate_manifest(manifest)
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


class StandardLibraryTests(unittest.TestCase):
    def test_help_without_importing_optional_torch(self):
        code = """import importlib.util,sys
spec=importlib.util.spec_from_file_location('spatial_training',sys.argv[1])
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
assert 'torch' not in sys.modules
module.main(['--help'])
"""
        completed = subprocess.run(
            [sys.executable, "-c", code, str(ROOT / "training/train_spatial.py")],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("--expected-checkpoint-hash", completed.stdout)
        self.assertIn("--allow-long-run", completed.stdout)

    def test_bounded_json_rejects_duplicates_nonfinite_and_oversize(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            for text in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}'):
                path.write_text(text)
                with self.subTest(text=text), self.assertRaises(ValueError):
                    training.read_json(path)
            path.write_text('{"x":1}')
            with self.assertRaises(ValueError):
                training.read_json(path, limit=4)
            expected = hashlib.sha256('{"é":1}'.encode()).hexdigest()
            self.assertEqual(training.canonical_hash({"é": 1}), expected)


@unittest.skipUnless(
    HAS_TORCH, "optional PyTorch unavailable; actual CPU training checks unavailable"
)
class SpatialTrainingTests(unittest.TestCase):
    counts = []

    @classmethod
    def setUpClass(cls):
        import torch
        from repixel.training.reproducibility import configure_cpu

        cls.torch = torch
        configure_cpu(19)

    @classmethod
    def tearDownClass(cls):
        print(
            "A037_UPDATE_RECEIPT="
            + json.dumps(
                {
                    "actual_returned_optimizer_updates": sum(cls.counts),
                    "invocation_committed_counts": cls.counts,
                    "quality_claim": "tiny_CPU_plumbing_only_not_S1",
                },
                sort_keys=True,
            )
        )

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="repixel-a037-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.data = self.root / "data"
        self.manifest = original_fixture(self.data)
        self.config = training.default_config()
        self.config["engine"]["max_steps"] = 3

    def run_recipe(self, *, config=None, manifest=None, **kwargs):
        config = deepcopy(self.config if config is None else config)
        manifest = deepcopy(self.manifest if manifest is None else manifest)
        result = training.run_training(
            config,
            manifest,
            data_root=self.data,
            tracking_dir=self.root / "runs",
            expected_config_hash=training.canonical_hash(config),
            expected_manifest_hash=training.canonical_hash(manifest),
            expected_protocol_hash=training.protocol_hash(),
            **kwargs,
        )
        self.counts.append(result["engine_result"]["steps_this_run"])
        return result

    def load(self, result):
        from repixel.training.checkpoint import load_checkpoint

        return load_checkpoint(
            result["checkpoint_path"],
            expected_config_hash=result["config_hash"],
            expected_manifest_hash=result["manifest_hash"],
        )

    def assert_tree_equal(self, left, right):
        if isinstance(left, self.torch.Tensor):
            self.assertEqual(left.dtype, right.dtype)
            self.assertTrue(self.torch.equal(left, right))
        elif isinstance(left, np.ndarray):
            np.testing.assert_array_equal(left, right)
        elif isinstance(left, dict):
            self.assertEqual(set(left), set(right))
            for key in left:
                self.assert_tree_equal(left[key], right[key])
        elif isinstance(left, (tuple, list)):
            self.assertEqual(type(left), type(right))
            self.assertEqual(len(left), len(right))
            for a, b in zip(left, right, strict=True):
                self.assert_tree_equal(a, b)
        else:
            self.assertEqual(left, right)

    def test_default_file_and_strict_recipe_limits(self):
        self.assertEqual(
            training.read_json(ROOT / "configs/training/spatial.json"), training.default_config()
        )
        for mutate in (
            lambda c: c.update(schema_version=True),
            lambda c: c.update(recipe_id="S1"),
            lambda c: c.update(extra=1),
            lambda c: c["model"].update(architecture="unknown"),
            lambda c: c["model"].update(scale=3),
            lambda c: c["model"].update(parameter_count=0),
            lambda c: c["engine"].update(loss="l1"),
            lambda c: c["engine"].update(device="cuda"),
            lambda c: c["engine"].update(max_steps=True),
            lambda c: c["engine"].update(batch_size=0),
            lambda c: c["engine"].update(max_wall_seconds=float("nan")),
            lambda c: c["optimizer"].update(name="SGD"),
            lambda c: c["optimizer"].update(lr=float("inf")),
            lambda c: c["optimizer"].update(weight_decay=1.0),
            lambda c: c["optimizer"].update(amsgrad=True),
            lambda c: c["optimizer"].update(betas=[True, 0.999]),
            lambda c: c["optimizer"].update(betas=[0.8, 0.999]),
            lambda c: c["protocol"].update(color_profile="srgb"),
            lambda c: c["protocol"].update(exposure=1),
            lambda c: c["reproducibility"].update(threads=2),
            lambda c: c["data"].update(split="test"),
            lambda c: c["data"].update(order="random"),
        ):
            candidate = deepcopy(self.config)
            mutate(candidate)
            with self.subTest(candidate=candidate), self.assertRaises((ValueError, TypeError)):
                training.validate_config(candidate, expected_protocol_hash=training.protocol_hash())
        for key, value in (("max_steps", 33), ("max_wall_seconds", 61)):
            candidate = deepcopy(self.config)
            candidate["engine"][key] = value
            with self.assertRaisesRegex(ValueError, "allow_long_run"):
                training.validate_config(candidate, expected_protocol_hash=training.protocol_hash())
            training.validate_config(
                candidate, expected_protocol_hash=training.protocol_hash(), allow_long_run=True
            )

    def test_four_model_scale_exact_resume_with_real_adam_and_rng(self):
        from repixel.training.reproducibility import configure_cpu
        from repixel.training.tracking import read_run

        def consume_rng(event):
            random.random()
            np.random.random()
            self.torch.rand(1)

        for architecture in training.MODEL_MODULES:
            for scale in (2, 4):
                with self.subTest(architecture=architecture, scale=scale):
                    self.manifest = original_fixture(self.data, scale)
                    self.config = training.default_config(scale, architecture)
                    self.config["engine"]["max_steps"] = 3
                    module = __import__(
                        training.MODEL_MODULES[architecture], fromlist=["build_model"]
                    )
                    configure_cpu(self.config["seed"])
                    initial = module.build_model(self.config["model"])
                    original_weights = deepcopy(initial.state_dict())
                    samples = training._load_data(self.manifest, self.data, self.config)
                    input_tensor = samples[0]["lr"].unsqueeze(0)
                    with self.torch.no_grad():
                        baseline = initial(input_tensor)
                    uninterrupted = self.run_recipe(on_step=consume_rng)
                    stopped = False

                    def interrupt(event):
                        nonlocal stopped
                        consume_rng(event)
                        stopped = True

                    parent = self.run_recipe(on_step=interrupt, stop_requested=lambda: stopped)
                    self.assertEqual(parent["result"]["status"], "interrupted")
                    self.assertEqual(parent["result"]["completed_steps"], 1)
                    self.assertEqual(parent["data_cursor"], {"batch_index": 0, "sample_offset": 2})
                    before = {
                        p.name: p.read_bytes()
                        for p in Path(parent["run_id"]).iterdir()
                        if p.is_file()
                    }
                    parent_checkpoint_bytes = Path(parent["checkpoint_path"]).read_bytes()
                    resumed = self.run_recipe(
                        resume_checkpoint=parent["checkpoint_path"],
                        expected_checkpoint_hash=parent["checkpoint_hash"],
                        on_step=consume_rng,
                    )
                    self.assertEqual(resumed["result"]["steps_this_run"], 2)
                    self.assertEqual(resumed["result"]["status"], "completed")
                    self.assertEqual(
                        parent_checkpoint_bytes, Path(parent["checkpoint_path"]).read_bytes()
                    )
                    self.assertEqual(
                        before,
                        {
                            p.name: p.read_bytes()
                            for p in Path(parent["run_id"]).iterdir()
                            if p.is_file()
                        },
                    )
                    control, actual = self.load(uninterrupted), self.load(resumed)
                    for key in (
                        "model",
                        "optimizer",
                        "rng",
                        "data_cursor",
                        "completed_steps",
                        "config",
                        "source_hashes",
                        "manifest",
                    ):
                        self.assert_tree_equal(control[key], actual[key])
                    self.assertEqual(actual["data_cursor"], {"batch_index": 2, "sample_offset": 0})
                    self.assertTrue(
                        any(
                            not self.torch.equal(original_weights[k], v)
                            for k, v in actual["model"].items()
                            if "head" not in k
                        )
                    )
                    self.assertTrue(
                        any(
                            self.torch.count_nonzero(v).item() > 0
                            for k, v in actual["model"].items()
                            if "head" in k
                        )
                    )
                    self.assertTrue(
                        any(
                            self.torch.count_nonzero(v["exp_avg"]).item() > 0
                            for v in actual["optimizer"]["state"].values()
                        )
                    )
                    initial.load_state_dict(actual["model"])
                    with self.torch.no_grad():
                        learned = initial(input_tensor)
                    self.assertFalse(self.torch.equal(learned, baseline))
                    initial.load_state_dict(control["model"])
                    with self.torch.no_grad():
                        self.assertTrue(self.torch.equal(learned, initial(input_tensor)))
                    history = read_run(resumed["run_id"])
                    self.assertIsInstance(
                        history["metadata"]["provenance"]["environment"]["source_worktree_dirty"],
                        bool,
                    )
                    self.assertEqual(
                        history["metadata"]["provenance"]["source_hashes"]["run_config"],
                        resumed["config_hash"],
                    )
                    self.assertNotEqual(
                        history["metadata"]["config_sha256"], resumed["config_hash"]
                    )
                    self.assertEqual(
                        history["metadata"]["lineage"]["parent_run_id"], parent["run_id"]
                    )
                    self.assertEqual(
                        training.checkpoint_body_hash(resumed["checkpoint_path"]),
                        resumed["checkpoint_hash"],
                    )
                    self.assertNotEqual(
                        hashlib.sha256(Path(resumed["checkpoint_path"]).read_bytes()).hexdigest(),
                        resumed["checkpoint_hash"],
                    )

    def test_train_only_and_final_incomplete_accumulation(self):
        self.config["data"]["epochs"] = 1
        for record in self.manifest["records"]:
            if record["split"] != "train":
                for name in ("lr", "hr"):
                    (self.data / record[name]["path"]).unlink()
        result = self.run_recipe()
        self.assertEqual(result["result"]["status"], "interrupted")
        self.assertEqual(result["result"]["stop_reason"], "data_exhausted")
        self.assertEqual(result["result"]["completed_steps"], 2)
        self.assertEqual([e["samples"] for e in result["observed_step_callbacks"]], [2, 1])
        self.assertEqual(result["data_cursor"], {"batch_index": 1, "sample_offset": 0})

    def test_stop_drops_pending_gradients_and_resume_replays_uncommitted_samples(self):
        from repixel.data.dataset import collate_samples

        yielded = 0

        def count(samples):
            nonlocal yielded
            yielded += 1
            return collate_samples(samples)

        with mock.patch("repixel.data.dataset.collate_samples", side_effect=count):
            parent = self.run_recipe(stop_requested=lambda: yielded == 2)
        self.assertEqual(parent["result"]["completed_steps"], 0)
        self.assertEqual(parent["data_cursor"], {"batch_index": 0, "sample_offset": 0})
        self.assertEqual(self.load(parent)["optimizer"]["state"], {})
        resumed = self.run_recipe(
            resume_checkpoint=parent["checkpoint_path"],
            expected_checkpoint_hash=parent["checkpoint_hash"],
        )
        control = self.run_recipe()
        for key in ("model", "optimizer", "rng", "data_cursor"):
            self.assert_tree_equal(self.load(control)[key], self.load(resumed)[key])

    def test_post_update_stop_preserves_commit_without_inventing_callback(self):
        from repixel.training.tracking import read_run

        make_optimizer = training._make_optimizer
        stopped = False

        def stop_after_update(optimizer, args, kwargs):
            nonlocal stopped
            stopped = True

        def construct(model, config):
            optimizer = make_optimizer(model, config)
            optimizer.register_step_post_hook(stop_after_update)
            return optimizer

        with mock.patch.object(training, "_make_optimizer", side_effect=construct):
            parent = self.run_recipe(stop_requested=lambda: stopped)
        self.assertEqual(parent["result"]["steps_this_run"], 1)
        self.assertEqual(parent["observed_step_callbacks"], [])
        self.assertEqual(parent["data_cursor"], {"batch_index": 0, "sample_offset": 2})
        self.assertIsNotNone(parent["checkpoint_hash"])
        self.assertIsNone(parent["checkpoint_error"])
        history = read_run(parent["run_id"])
        self.assertEqual(len(history["events"]), 3)  # planned, running, actual terminal
        self.assertEqual(history["events"][-1]["actual_steps"], 1)
        resumed = self.run_recipe(
            resume_checkpoint=parent["checkpoint_path"],
            expected_checkpoint_hash=parent["checkpoint_hash"],
        )
        self.assertEqual(resumed["result"]["steps_this_run"], 2)
        control = self.run_recipe()
        for key in ("model", "optimizer", "rng", "data_cursor"):
            self.assert_tree_equal(self.load(control)[key], self.load(resumed)[key])

    def test_callback_failure_is_terminal_and_safe_state_can_resume(self):
        def fail(event):
            raise RuntimeError("test callback fault")

        parent = self.run_recipe(on_step=fail)
        self.assertEqual(parent["result"]["status"], "failed")
        self.assertEqual(parent["result"]["stop_reason"], "on_step_error")
        self.assertEqual(parent["result"]["completed_steps"], 1)
        self.assertEqual(len(parent["observed_step_callbacks"]), 1)
        self.assertIsNotNone(parent["checkpoint_hash"])
        resumed = self.run_recipe(
            resume_checkpoint=parent["checkpoint_path"],
            expected_checkpoint_hash=parent["checkpoint_hash"],
        )
        self.assertEqual(resumed["result"]["steps_this_run"], 2)

    def test_optimizer_exception_has_no_resumable_state(self):
        from repixel.training.tracking import read_run

        def fail(optimizer, *args, **kwargs):
            raise RuntimeError("test pre-update Adam fault")

        with mock.patch.object(self.torch.optim.Adam, "step", fail):
            result = self.run_recipe()
        self.assertTrue(result["result"]["optimizer_state_uncertain"])
        self.assertEqual(result["result"]["steps_this_run"], 0)
        self.assertEqual(result["result"]["stop_reason"], "optimizer_error")
        self.assertIsNone(result["checkpoint_hash"])
        self.assertIsNone(read_run(result["run_id"])["events"][-1]["checkpoint_sha256"])

    def test_nonfinite_post_update_is_counted_but_never_checkpointed(self):
        original_step = self.torch.optim.Adam.step

        def corrupt(optimizer, *args, **kwargs):
            result = original_step(optimizer, *args, **kwargs)
            with self.torch.no_grad():
                optimizer.param_groups[0]["params"][0].fill_(float("nan"))
            return result

        with mock.patch.object(self.torch.optim.Adam, "step", corrupt):
            result = self.run_recipe()
        self.assertEqual(result["result"]["steps_this_run"], 1)
        self.assertEqual(result["result"]["stop_reason"], "nonfinite_model")
        self.assertEqual(result["observed_step_callbacks"], [])
        self.assertIsNone(result["checkpoint_path"])

    def test_checkpoint_write_failure_does_not_claim_completion(self):
        self.config["engine"]["max_steps"] = 1
        with mock.patch(
            "repixel.training.checkpoint.save_checkpoint", side_effect=OSError("disk fault")
        ):
            result = self.run_recipe()
        self.assertEqual(result["engine_result"]["status"], "completed")
        self.assertEqual(result["result"]["status"], "failed")
        self.assertEqual(result["result"]["completed_steps"], 1)
        self.assertIsNone(result["checkpoint_hash"])

    def test_zero_wall_budget_and_zero_target_are_truthful(self):
        for key in ("max_wall_seconds", "max_steps"):
            candidate = deepcopy(self.config)
            candidate["engine"][key] = 0
            result = self.run_recipe(config=candidate)
            self.assertEqual(result["result"]["steps_this_run"], 0)
            self.assertEqual(result["observed_step_callbacks"], [])
            self.assertIsNotNone(result["checkpoint_hash"])
            self.assertEqual(
                result["result"]["status"], "completed" if key == "max_steps" else "interrupted"
            )

    def test_strict_model_and_adam_checkpoint_restore_validation(self):
        from repixel.models.spatial.cnn import build_model

        self.config["engine"]["max_steps"] = 1
        result = self.run_recipe()
        state = self.load(result)
        model = build_model(self.config["model"])
        optimizer = training._make_optimizer(model, self.config)
        key = next(iter(state["model"]))
        first = next(iter(state["optimizer"]["state"]))
        mutations = [
            lambda s: s["model"].update({key: s["model"][key].double()}),
            lambda s: s["model"].update({key: s["model"][key].flatten()}),
            lambda s: s["model"].pop(key),
            lambda s: s["model"][key].fill_(float("nan")),
            lambda s: s.update(scheduler={}),
            lambda s: s["optimizer"]["param_groups"][0].update(lr=0.09),
            lambda s: s["optimizer"]["param_groups"][0]["params"].reverse(),
            lambda s: s["optimizer"]["state"][first].update(
                exp_avg=s["optimizer"]["state"][first]["exp_avg"].double()
            ),
            lambda s: s["optimizer"]["state"][first]["exp_avg_sq"].fill_(-1),
            lambda s: s["optimizer"]["state"][first]["step"].fill_(7),
            lambda s: s["optimizer"]["state"].clear(),
        ]
        for index, mutate in enumerate(mutations):
            changed = deepcopy(state)
            mutate(changed)
            with self.subTest(index=index), self.assertRaises(ValueError):
                training._validate_state(model, optimizer, changed, 1)
        training._validate_state(model, optimizer, state, 1)

    def test_identity_data_and_lineage_rejections_precede_tracking(self):
        from repixel.training.checkpoint import save_checkpoint

        parent = self.run_recipe(stop_requested=lambda: True)
        for mutate in (
            lambda m: m["records"][0]["provenance"].update(license="unknown"),
            lambda m: m["records"][0].update(color_profile="srgb"),
            lambda m: m["records"][0].update(scale=4),
            lambda m: m["records"][0]["metadata"]["source_manifest"].update(seed=900),
            lambda m: m["records"][0]["lineage"].update(parent_ids=[m["records"][-1]["source_id"]]),
        ):
            changed = deepcopy(self.manifest)
            mutate(changed)
            with self.assertRaises(ValueError):
                self.run_recipe(manifest=changed)
        before = list((self.root / "runs").iterdir())
        for kwargs in (
            {"expected_checkpoint_hash": "0" * 64},
            {
                "expected_checkpoint_hash": parent["checkpoint_hash"],
                "config": {**self.config, "seed": 23},
            },
        ):
            with self.assertRaises(ValueError):
                self.run_recipe(resume_checkpoint=parent["checkpoint_path"], **kwargs)
        changed = self.load(parent)
        changed["lineage"]["parent_run_id"] = str(self.root / "unrelated")
        changed["lineage"]["parent_checkpoint_hash"] = "0" * 64
        path = self.root / "changed.rpx"
        digest = save_checkpoint(path, changed)
        with self.assertRaisesRegex(ValueError, "lineage"):
            self.run_recipe(resume_checkpoint=path, expected_checkpoint_hash=digest)
        self.assertEqual(before, list((self.root / "runs").iterdir()))
        with self.assertRaisesRegex(ValueError, "cursor"):
            training._Batches(
                training._load_data(self.manifest, self.data, self.config),
                self.config,
                1,
                {"batch_index": 1, "sample_offset": 0},
            )

    def test_raw_loader_confines_paths_and_checks_actual_bytes(self):
        loader = training.RawArrayLoader(self.data)
        ref = deepcopy(self.manifest["records"][-1]["lr"])
        outside = self.root / "outside.bin"
        outside.write_bytes((self.data / ref["path"]).read_bytes())
        (self.data / "link.bin").symlink_to(outside)
        (self.data / "directory").symlink_to(self.root, target_is_directory=True)
        os.mkfifo(self.data / "fifo")
        for path in ("../outside.bin", str(outside), "link.bin", "directory/outside.bin", "fifo"):
            with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                loader({**ref, "path": path})
        with self.assertRaises(ValueError):
            loader({**ref, "shape": [3, 4096, 4096]})
        path = self.data / ref["path"]
        path.write_bytes(path.read_bytes() + b"extra")
        with self.assertRaises(ValueError):
            self.run_recipe()
        path.write_bytes(outside.read_bytes())
        raw = bytearray(path.read_bytes())
        raw[0] ^= 1
        path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "content hash"):
            self.run_recipe()
        self.assertFalse((self.root / "runs").exists())

    def test_manifest_pair_formula_and_storage_budgets_reject(self):
        record = self.manifest["records"][-1]
        raw = np.zeros(record["lr"]["shape"], dtype="<f4").tobytes()
        (self.data / record["lr"]["path"]).write_bytes(raw)
        record["lr"]["sha256"] = content_digest(
            raw, dtype="<f4", shape=tuple(record["lr"]["shape"])
        )
        with self.assertRaisesRegex(ValueError, "degradation"):
            self.run_recipe()
        with mock.patch.object(training, "MAX_MANIFEST_BYTES", 1), self.assertRaises(ValueError):
            self.run_recipe()
        self.assertFalse((self.root / "runs").exists())

    def test_cli_performs_one_real_bounded_update(self):
        self.config["engine"]["max_steps"] = 1
        config_path = self.root / "config.json"
        config_path.write_text(json.dumps(self.config))
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "training/train_spatial.py"),
                "--config",
                str(config_path),
                "--manifest",
                str(self.data / "manifest.json"),
                "--data-root",
                str(self.data),
                "--tracking-dir",
                str(self.root / "runs"),
                "--expected-config-hash",
                training.canonical_hash(self.config),
                "--expected-manifest-hash",
                training.canonical_hash(self.manifest),
                "--expected-protocol-hash",
                training.protocol_hash(),
            ],
            cwd=ROOT,
            env={
                **os.environ,
                "PYTHONPATH": str(ROOT / "src"),
                "OMP_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1",
                "OPENBLAS_NUM_THREADS": "1",
            },
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.counts.append(result["engine_result"]["steps_this_run"])
        self.assertEqual(result["result"]["completed_steps"], 1)
        self.assertEqual(result["quality_claim"], "plumbing_only_not_S1")
        self.assertIsNotNone(result["checkpoint_hash"])


if __name__ == "__main__":
    unittest.main()
