"""Bounded A039 composition plus independent artifact and mismatch checks.

One full child invocation per test suite: four training runs, eight actual
optimizer updates. No pretrained assets, GPU, timing threshold or quality gate.
"""

from copy import deepcopy
from datetime import datetime, timedelta
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import uuid

import numpy as np

from repixel.baselines import upscale
from repixel.data.degradation import make_pair
from repixel.data.manifests import content_digest, validate_manifest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spatial_benchmark", ROOT / "benchmarks/spatial.py")
benchmark = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(benchmark)
HAS_TORCH = importlib.util.find_spec("torch") is not None


class ProtocolTests(unittest.TestCase):
    def test_supervisor_unique_utc_identity_even_when_child_fails(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            mock.patch.object(
                benchmark.subprocess, "run", return_value=subprocess.CompletedProcess([], 2)
            ),
        ):
            reports = [
                benchmark.run_benchmark(
                    Path(directory) / str(i), expected_protocol_hash=benchmark.PROTOCOL_SHA256
                )
                for i in range(2)
            ]
            for i, result in enumerate(reports):
                self.assertEqual(uuid.UUID(result["experiment_id"]).version, 4)
                start = datetime.fromisoformat(result["started_at_utc"])
                end = datetime.fromisoformat(result["ended_at_utc"])
                self.assertEqual(start.utcoffset(), timedelta(0))
                self.assertEqual(end.utcoffset(), timedelta(0))
                self.assertGreaterEqual(end, start)
                invocation = json.loads((Path(directory) / str(i) / "invocation.json").read_text())
                self.assertEqual(invocation["experiment_id"], result["experiment_id"])
                self.assertEqual(result["status"], "incomplete")
            self.assertNotEqual(reports[0]["experiment_id"], reports[1]["experiment_id"])

    def test_bounded_cpu_model_observation_and_unavailable_reason(self):
        with mock.patch.object(
            Path,
            "open",
            mock.mock_open(read_data=b"model name : Example CPU\nvendor_id : ExampleVendor\n"),
        ) as opened:
            observed = benchmark.observed_cpu_identity()
        self.assertEqual(observed["status"], "observed")
        self.assertEqual(observed["model_names"], ["Example CPU"])
        opened().read.assert_called_once_with(131072)
        with mock.patch.object(Path, "open", side_effect=PermissionError):
            missing = benchmark.observed_cpu_identity()
        self.assertEqual(missing["status"], "unavailable")
        self.assertEqual(missing["model_names"], [])
        self.assertIn("PermissionError", missing["reason"])

    def test_unknown_hardware_refuses_cross_experiment_latency_only(self):
        left = {
            "method": "bilinear",
            "kind": "interpolation",
            "image": {"sample": "fixed"},
            "evaluation": {"crop": 0},
            "evaluation_protocol_sha256": benchmark.PROTOCOL_SHA256,
            "environment_sha256": "same",
            "experiment_id": "same_run",
            "cpu_identity_status": "unavailable",
            "latency": {"boundary": "A034", "warmup_calls": 1, "measured_calls": 5},
        }
        right = {**deepcopy(left), "method": "bicubic"}
        self.assertTrue(benchmark.comparison_status(left, right)["latency_comparable"])
        right["experiment_id"] = "different_run"
        result = benchmark.comparison_status(left, right)
        self.assertTrue(result["distortion_comparable"])
        self.assertFalse(result["latency_comparable"])
        self.assertIn(
            "cross_experiment_CPU_identity_unverified", result["latency_incomparability_reasons"]
        )

    def test_import_and_help_are_standard_library_only(self):
        code = """import importlib.util,sys
spec=importlib.util.spec_from_file_location('benchmark',sys.argv[1])
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
assert 'torch' not in sys.modules and 'numpy' not in sys.modules
module.main(['--help'])
"""
        completed = subprocess.run(
            [sys.executable, "-c", code, str(ROOT / "benchmarks/spatial.py")],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("--expected-protocol-hash", completed.stdout)

    def test_predeclared_protocol_identity_and_finite_bounds(self):
        protocol = benchmark.default_protocol()
        self.assertEqual(benchmark.canonical_hash(protocol), benchmark.PROTOCOL_SHA256)
        self.assertEqual(protocol["scales"], [2, 4])
        self.assertEqual(protocol["training"]["optimizer_updates_per_model_scale"], 2)
        self.assertEqual(protocol["runtime"]["subprocess_timeout_seconds"], 120)
        self.assertEqual(protocol["timing"]["warmup_calls"], 1)
        self.assertEqual(protocol["timing"]["measured_calls"], 5)
        self.assertFalse(any(protocol["claims"].values()))

    def test_protocol_changes_reject_before_artifacts_or_process(self):
        changes = [
            ("training", "seed", 40),
            ("training", "optimizer_updates_per_model_scale", 3),
            ("evaluation", "crop_border", 1),
            ("evaluation", "color_profile", "srgb"),
            ("fixture", "lr_height", 3),
            ("runtime", "subprocess_timeout_seconds", 999),
            ("timing", "measured_calls", 4),
        ]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "not-created"
            for section, key, value in changes:
                protocol = benchmark.default_protocol()
                protocol[section][key] = value
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "frozen"):
                    benchmark.run_benchmark(
                        output,
                        protocol=protocol,
                        expected_protocol_hash=benchmark.canonical_hash(protocol),
                    )
                self.assertFalse(output.exists())

    def test_wrong_expected_hash_and_existing_output_reject(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                benchmark.run_benchmark(Path(directory) / "new", expected_protocol_hash="0" * 64)
            with self.assertRaises(FileExistsError):
                benchmark.run_benchmark(directory, expected_protocol_hash=benchmark.PROTOCOL_SHA256)

    def test_raw_timing_median_and_nearest_rank_are_exact(self):
        record = benchmark.timing_summary([9, 1, 7, 3, 5], boundary="fixture_public_api")
        self.assertEqual(record["raw_samples_ns"], [9, 1, 7, 3, 5])
        self.assertEqual(record["median_ns"], 5)
        self.assertEqual(record["p95_nearest_rank_ns"], 9)
        self.assertIsNone(record["kernel_only_ns"])
        for samples in ([1], [-1, 2, 3, 4, 5], [True, 2, 3, 4, 5]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                benchmark.timing_summary(samples, boundary="fixture")

    def test_zero_short_failed_and_missing_checkpoint_are_not_completed(self):
        valid = {
            "result": {"status": "completed", "steps_this_run": 2, "completed_steps": 2},
            "checkpoint_hash": "a" * 64,
            "checkpoint_path": "fixture.rpx",
        }
        valid["engine_result"] = deepcopy(valid["result"])
        benchmark.require_complete_training(valid)
        for steps, status in ((0, "interrupted"), (1, "completed"), (2, "failed")):
            result = deepcopy(valid)
            result["result"].update(steps_this_run=steps, completed_steps=steps, status=status)
            before = deepcopy(result)
            with (
                self.subTest(steps=steps, status=status),
                self.assertRaisesRegex(ValueError, "incomplete"),
            ):
                benchmark.require_complete_training(result)
            self.assertEqual(result, before)  # Never overwrite actual returned evidence.
        result = deepcopy(valid)
        result["checkpoint_hash"] = None
        with self.assertRaisesRegex(ValueError, "incomplete"):
            benchmark.require_complete_training(result)

    def test_subprocess_timeout_preserves_partial_count_and_marks_unknown(self):
        def timeout(*args, **kwargs):
            output = Path(args[0][-1])
            benchmark._write_json(
                output / "result.json",
                {
                    "status": "incomplete",
                    "rows": [],
                    "training_runs": [],
                    "actual_returned_optimizer_updates": 2,
                    "optimizer_update_accounting_complete": True,
                },
            )
            raise subprocess.TimeoutExpired(args[0], 120)

        with (
            tempfile.TemporaryDirectory() as directory,
            mock.patch.object(benchmark.subprocess, "run", side_effect=timeout),
        ):
            result = benchmark.run_benchmark(
                Path(directory) / "run", expected_protocol_hash=benchmark.PROTOCOL_SHA256
            )
        self.assertEqual(result["actual_returned_optimizer_updates"], 2)
        self.assertFalse(result["optimizer_update_accounting_complete"])
        self.assertEqual(result["supervisor"]["failure"], "TimeoutExpired")
        self.assertEqual(result["status"], "incomplete")

    def test_normal_incomplete_child_keeps_known_returned_steps(self):
        def child(*args, **kwargs):
            output = Path(args[0][-1])
            benchmark._write_json(
                output / "result.json",
                {
                    "status": "incomplete",
                    "rows": [],
                    "training_runs": [],
                    "child_finished": True,
                    "actual_returned_optimizer_updates": 1,
                    "optimizer_update_accounting_complete": True,
                },
            )
            return subprocess.CompletedProcess(args[0], 2)

        with (
            tempfile.TemporaryDirectory() as directory,
            mock.patch.object(benchmark.subprocess, "run", side_effect=child),
        ):
            result = benchmark.run_benchmark(
                Path(directory) / "run", expected_protocol_hash=benchmark.PROTOCOL_SHA256
            )
        self.assertEqual(result["actual_returned_optimizer_updates"], 1)
        self.assertTrue(result["optimizer_update_accounting_complete"])
        self.assertEqual(result["status"], "incomplete")


class FixtureTests(unittest.TestCase):
    def test_original_split_sources_content_and_exact_pairs(self):
        with tempfile.TemporaryDirectory() as directory:
            for scale in (2, 4):
                root = Path(directory) / f"s{scale}"
                manifest = benchmark.make_fixture(
                    root, scale=scale, protocol=benchmark.default_protocol()
                )
                validate_manifest(manifest)
                self.assertEqual(
                    [r["split"] for r in manifest["records"]],
                    ["train", "train", "validation", "test", "test"],
                )
                for key in ("source_id", "lr", "hr"):
                    values = [
                        r[key] if key == "source_id" else r[key]["sha256"]
                        for r in manifest["records"]
                    ]
                    self.assertEqual(len(set(values)), 5)
                for record in manifest["records"]:
                    arrays = {}
                    for key in ("lr", "hr"):
                        ref = record[key]
                        raw = (root / ref["path"]).read_bytes()
                        self.assertEqual(
                            content_digest(raw, dtype=ref["dtype"], shape=tuple(ref["shape"])),
                            ref["sha256"],
                        )
                        arrays[key] = np.frombuffer(raw, dtype="<f4").reshape(ref["shape"])
                    self.assertEqual(arrays["lr"].shape, (3, 12, 16))
                    self.assertEqual(arrays["hr"].shape, (3, 12 * scale, 16 * scale))
                    lr, hr, degradation = make_pair(
                        arrays["hr"],
                        scale=scale,
                        seed=record["seed"],
                        source_id=record["source_id"],
                    )
                    np.testing.assert_array_equal(lr, arrays["lr"])
                    np.testing.assert_array_equal(hr, arrays["hr"])
                    self.assertEqual(degradation, record["degradation"])
                    self.assertTrue(record["provenance"]["no_external_assets"])


@unittest.skipUnless(HAS_TORCH, "optional PyTorch unavailable; complete CPU benchmark unavailable")
class CompleteBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch

        cls.temporary = tempfile.TemporaryDirectory(prefix="repixel-a039-tests-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.output = Path(cls.temporary.name) / "run"
        before = (
            random.getstate(),
            np.random.get_state(),
            torch.get_rng_state().clone(),
            torch.get_num_threads(),
            torch.get_num_interop_threads(),
            torch.are_deterministic_algorithms_enabled(),
            dict(os.environ),
        )
        cls.result = benchmark.run_benchmark(
            cls.output, expected_protocol_hash=benchmark.PROTOCOL_SHA256
        )
        after = (
            random.getstate(),
            np.random.get_state(),
            torch.get_rng_state().clone(),
            torch.get_num_threads(),
            torch.get_num_interop_threads(),
            torch.are_deterministic_algorithms_enabled(),
            dict(os.environ),
        )
        cls.parent_before, cls.parent_after = before, after
        if cls.result["status"] != "completed":
            raise AssertionError(json.dumps(cls.result, indent=2))

    def test_actual_training_counts_budgets_hashes_and_train_only(self):
        result = self.result
        self.assertEqual(result["actual_returned_optimizer_updates"], 8)
        self.assertTrue(result["optimizer_update_accounting_complete"])
        self.assertEqual(len(result["training_runs"]), 4)
        for run in result["training_runs"]:
            self.assertEqual(run["summary"]["result"]["steps_this_run"], 2)
            self.assertEqual(run["summary"]["result"]["completed_steps"], 2)
            self.assertEqual(run["config"]["data"]["split"], "train")
            self.assertEqual(len(run["training_sample_ids"]), 2)
            self.assertTrue(set(run["training_sample_ids"]).isdisjoint(run["test_sample_ids"]))
            self.assertTrue(
                set(run["training_sample_ids"]).isdisjoint(run["validation_sample_ids"])
            )
            self.assertEqual(benchmark.canonical_hash(run["config"]), run["summary"]["config_hash"])
            self.assertNotEqual(run["checkpoint_file_sha256"], run["summary"]["checkpoint_hash"])
            raw = Path(run["summary"]["checkpoint_path"]).read_bytes()
            self.assertEqual(
                hashlib.sha256(raw.split(b"\n", 2)[2]).hexdigest(),
                run["summary"]["checkpoint_hash"],
            )
            self.assertEqual(
                run["tracked_provenance"]["source_commit"], result["source"]["source_commit"]
            )

    def test_parent_rng_threads_environment_are_unchanged(self):
        import torch

        before, after = self.parent_before, self.parent_after
        self.assertEqual(before[0], after[0])
        self.assertEqual(before[1][0], after[1][0])
        np.testing.assert_array_equal(before[1][1], after[1][1])
        self.assertEqual(before[1][2:], after[1][2:])
        self.assertTrue(torch.equal(before[2], after[2]))
        self.assertEqual(before[3:], after[3:])

    def test_twenty_rows_have_real_ssim_counts_and_finite_raw_timing(self):
        self.assertEqual(len(self.result["rows"]), 20)
        expected = {
            ("Plain24-R", 2): 13692,
            ("Plain24-R", 4): 21504,
            ("Res16x3-R", 2): 16108,
            ("Res16x3-R", 4): 21328,
        }
        for row in self.result["rows"]:
            with self.subTest(method=row["method"], image=row["image"]["sample_id"]):
                self.assertEqual(row["image"]["split"], "test")
                self.assertEqual(row["metrics"]["metrics"]["ssim"]["status"], "ok")
                self.assertEqual(row["metrics"]["preprocessing"]["crop_border"], 0)
                self.assertEqual(row["metrics"]["preprocessing"]["clipping"], "none")
                self.assertEqual(
                    row["parameter_count"], expected.get((row["method"], row["image"]["scale"]), 0)
                )
                samples = row["latency"]["raw_samples_ns"]
                self.assertEqual(len(samples), 5)
                self.assertTrue(all(type(v) is int and v >= 0 for v in samples))
                self.assertEqual(row["latency"]["median_ns"], sorted(samples)[2])
                self.assertEqual(row["latency"]["p95_nearest_rank_ns"], max(samples))

    def test_retained_outputs_and_independent_psnr_recalculation(self):
        for row in self.result["rows"]:
            raw = (self.output / row["output"]["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row["output"]["raw_sha256"])
            prediction = np.frombuffer(raw, dtype="<f4").reshape(row["output"]["shape"])
            self.assertEqual(
                content_digest(raw, dtype="<f4", shape=prediction.shape),
                row["output"]["content_sha256"],
            )
            data = self.output / f"data-s{row['image']['scale']}"
            manifest = json.loads((data / "manifest.json").read_text())
            record = next(
                r for r in manifest["records"] if r["sample_id"] == row["image"]["sample_id"]
            )
            reference = np.frombuffer(
                (data / record["hr"]["path"]).read_bytes(), dtype="<f4"
            ).reshape(record["hr"]["shape"])
            mse = float(
                np.mean((reference.astype(np.float64) - prediction.astype(np.float64)) ** 2)
            )
            metric = row["metrics"]["metrics"]["psnr"]
            self.assertEqual(metric["mse"], mse)
            self.assertEqual(metric["value"], -10 * math.log10(mse) if mse else "infinity")
            if row["kind"] == "interpolation":
                lr = np.frombuffer((data / record["lr"]["path"]).read_bytes(), dtype="<f4").reshape(
                    record["lr"]["shape"]
                )
                np.testing.assert_array_equal(
                    prediction, upscale(lr, scale=record["scale"], mode=row["method"])
                )

    def test_source_plan_identities_missing_capabilities_and_no_claims(self):
        result = self.result
        self.assertEqual(uuid.UUID(result["experiment_id"]).version, 4)
        self.assertLessEqual(
            datetime.fromisoformat(result["started_at_utc"]),
            datetime.fromisoformat(result["ended_at_utc"]),
        )
        self.assertEqual(
            benchmark.canonical_hash(result["environment"]), result["environment_sha256"]
        )
        self.assertIn(result["environment"]["cpu_identity"]["status"], {"observed", "unavailable"})
        for row in result["rows"]:
            self.assertEqual(row["experiment_id"], result["experiment_id"])
            self.assertEqual(
                row["cpu_identity_status"], result["environment"]["cpu_identity"]["status"]
            )
        plan = json.loads((self.output / "plan.json").read_text())
        self.assertEqual(benchmark.canonical_hash(plan), result["predeclared_plan_sha256"])
        for path, digest in result["source"]["code_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest)
        self.assertFalse(result["capabilities"]["lpips"]["available"])
        self.assertIsNone(result["capabilities"]["lpips"]["value"])
        self.assertFalse(any(result["claims"].values()))
        self.assertEqual(result["environment"]["actual"]["intra_op_threads"], 1)
        self.assertEqual(result["environment"]["actual"]["inter_op_threads"], 1)
        self.assertEqual(result["supervisor"]["returncode"], 0)

    def test_cross_family_latency_explicitly_incomparable(self):
        comparisons = self.result["comparisons"]
        self.assertEqual(len(comparisons), 40)
        self.assertTrue(all(c["distortion_comparable"] for c in comparisons))
        self.assertEqual(sum(c["latency_comparable"] for c in comparisons), 16)
        self.assertFalse(any(c["superiority_claim_allowed"] for c in comparisons))

    def test_mismatched_sample_crop_domain_scale_and_budget_cannot_compare(self):
        left, original = self.result["rows"][0], self.result["rows"][2]
        self.assertTrue(benchmark.comparison_status(left, original)["distortion_comparable"])
        changes = [
            ("image", "input_content_sha256", "0" * 64),
            ("image", "reference_content_sha256", "0" * 64),
            ("image", "scale", 4),
            ("image", "split", "train"),
            ("image", "source_id", "different"),
            ("evaluation", "crop_border", 1),
            ("evaluation", "color_profile", "encoded_srgb"),
            (None, "actual_optimizer_updates", 1),
            (None, "checkpoint_completed_steps", 1),
            (None, "training_budget_sha256", "0" * 64),
            (None, "checkpoint_body_sha256", None),
        ]
        for section, key, value in changes:
            row = deepcopy(original)
            (row[section] if section else row)[key] = value
            with self.subTest(key=key):
                status = benchmark.comparison_status(left, row)
                self.assertFalse(status["distortion_comparable"])
                self.assertFalse(status["latency_comparable"])
                self.assertTrue(status["distortion_incomparability_reasons"])


if __name__ == "__main__":
    unittest.main()
