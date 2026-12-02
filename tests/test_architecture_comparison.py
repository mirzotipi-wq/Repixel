"""Real matched comparison plus provenance, accounting and interruption failures."""

from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "architecture_comparison", ROOT / "benchmarks/architecture_comparison.py"
)
comparison = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comparison)
HAS_TORCH = importlib.util.find_spec("torch") is not None


class PlanTests(unittest.TestCase):
    def test_protocol_admission_is_frozen_and_detached(self):
        plan = comparison.default_plan()
        admitted = comparison.validate_plan(plan, expected_plan_hash=comparison.PLAN_SHA256)
        admitted["seeds"].append(123)
        self.assertEqual(plan["seeds"], [49, 97])
        for key, value in (("scales", [2]), ("seeds", [49]), ("families", ["cnn"])):
            with self.subTest(key=key):
                bad = deepcopy(plan)
                bad[key] = value
                with self.assertRaises(ValueError):
                    comparison.validate_plan(bad, expected_plan_hash=comparison.canonical_hash(bad))
        for key in plan["limits"]:
            with self.subTest(limit=key):
                bad = deepcopy(plan)
                bad["limits"][key] += 1
                with self.assertRaises(ValueError):
                    comparison.validate_plan(bad, expected_plan_hash=comparison.PLAN_SHA256)

    def test_invalid_resource_or_protocol_never_launches(self):
        with mock.patch.object(
            comparison.subprocess, "Popen", side_effect=AssertionError("launched")
        ):
            for value in (True, 0, -1, 61, math.inf, math.nan, "5"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    comparison.run_comparison("unused", wall_seconds=value)
            with self.assertRaises(ValueError):
                comparison.run_comparison("unused", expected_plan_hash="0" * 64)

    def test_plan_cli_needs_no_site_packages(self):
        result = subprocess.run(
            [sys.executable, "-S", str(ROOT / "benchmarks/architecture_comparison.py"), "--plan"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        self.assertEqual(json.loads(result.stdout)["sha256"], comparison.PLAN_SHA256)

    def test_timeout_preserves_failed_reservation_without_inventing_updates(self):
        with tempfile.TemporaryDirectory(prefix="a049-timeout-", dir=ROOT) as temp:
            directory = Path(temp) / "run"
            summary = comparison.run_comparison(directory, wall_seconds=0.000001)
            self.assertEqual(summary["status"], "timed_out")
            self.assertFalse(summary["accounting_complete"])
            self.assertEqual(summary["reserved_update_budget_retained"], 48)
            self.assertEqual(summary["completed_updates_lower_bound"], 0)
            self.assertNotIn("promotion", summary)
            self.assertTrue((directory / "request.json").is_file())
            self.assertTrue((directory / "summary.json").is_file())
            with self.assertRaises(FileExistsError):
                comparison.run_comparison(directory)


@unittest.skipUnless(HAS_TORCH, "CPU PyTorch is unavailable")
class ActualComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="a049-actual-", dir=ROOT)
        cls.directory = Path(cls.temporary.name)
        cls.before = {path: comparison._file_hash(ROOT / path) for path in comparison.SELECTED}
        cls.runs = []
        for name in ("first", "repeat"):
            path = cls.directory / name
            summary = comparison.run_comparison(path)
            if summary["status"] != "completed":
                failure = path / "failure.json"
                raise AssertionError(
                    f"comparison failed: {summary}; {failure.read_text() if failure.exists() else ''}"
                )
            receipt = json.loads((path / "result.json").read_text())
            cls.runs.append((path, summary, receipt))
        cls.receipt = cls.runs[0][2]

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def verify(self, receipt):
        return comparison.validate_receipt(
            receipt,
            expected_receipt_hash=comparison.canonical_hash(receipt),
            expected_source_bindings=self.receipt["sources"],
        )

    def test_all_families_scales_seeds_real_updates_and_preserved_selection(self):
        self.assertTrue(self.verify(self.receipt))
        self.assertEqual(len(self.receipt["rows"]), 28)
        self.assertEqual(sum(row["completed_updates"] for row in self.receipt["rows"]), 48)
        self.assertEqual(self.receipt["completed_updates"], 48)
        self.assertEqual(
            self.before, {path: comparison._file_hash(ROOT / path) for path in comparison.SELECTED}
        )
        self.assertEqual(self.receipt["environment"]["device"], "cpu")
        for row in self.receipt["rows"]:
            with self.subTest(family=row["family"], scale=row["scale"], seed=row["seed"]):
                self.assertEqual(len(row["quality"]["per_image"]), 2)
                self.assertEqual(len(row["latency"]["samples_seconds"]), 5)
                self.assertEqual(row["completed_updates"], 0 if row["family"] == "bilinear" else 2)

    def test_repeat_preserves_every_numerical_state_output_and_quality(self):
        first, second = self.runs[0][2], self.runs[1][2]
        self.assertEqual(first["datasets"], second["datasets"])
        for left, right in zip(first["rows"], second["rows"], strict=True):
            for key in (
                "config",
                "final_state",
                "initial_state_sha256",
                "losses",
                "predictions",
                "quality",
            ):
                with self.subTest(
                    family=left["family"], scale=left["scale"], seed=left["seed"], key=key
                ):
                    self.assertEqual(left[key], right[key])

    def test_actual_artifacts_and_metrics_recompute(self):
        for path, summary, receipt in self.runs:
            checked = comparison.verify_artifacts(
                path,
                expected_receipt_hash=summary["result_sha256"],
                expected_source_bindings=receipt["sources"],
            )
            self.assertEqual(
                checked,
                {
                    "verified_inputs": 20,
                    "verified_outputs": 56,
                    "verified_model_states": 24,
                    "optimizer_updates_performed": 0,
                },
            )

    def test_comparison_refuses_data_budget_seed_hardware_and_incomplete_results(self):
        left = next(row for row in self.receipt["rows"] if row["family"] == "cnn")
        right = next(row for row in self.receipt["rows"] if row["family"] == "residual")
        self.assertFalse(comparison.compare_rows(left, right)["equal_compute_or_parameter_budget"])
        for key in (
            "plan_sha256",
            "source_sha256",
            "dataset_sha256",
            "scale",
            "seed",
            "environment_sha256",
            "training_contract_sha256",
            "evaluation_contract_sha256",
            "timing_contract_sha256",
            "heldout_ids",
        ):
            with self.subTest(key=key):
                changed = deepcopy(right)
                changed[key] = "changed"
                with self.assertRaises(ValueError):
                    comparison.compare_rows(left, changed)
        for key, value in (("status", "failed"), ("completed_updates", 1)):
            changed = deepcopy(right)
            changed[key] = value
            with self.assertRaises(ValueError):
                comparison.compare_rows(left, changed)

    def test_consistently_rehashed_invalid_receipts_fail(self):
        mutations = [
            lambda r: r.update(completed_updates=47),
            lambda r: r.update(rows=r["rows"][:-1]),
            lambda r: r["rows"].append(deepcopy(r["rows"][0])),
            lambda r: r["rows"][1].update(completed_updates=1),
            lambda r: r["rows"][1].update(dataset_sha256="0" * 64),
            lambda r: r["rows"][1].update(heldout_ids=["wrong", "other"]),
            lambda r: r["rows"][1]["latency"].update(median_seconds=999),
            lambda r: r["rows"][1]["quality"].update(pooled_psnr_db=999),
            lambda r: r["rows"][1]["quality"].update(mean_ssim=999),
            lambda r: r["rows"][1].update(losses=[]),
            lambda r: r["rows"][1].update(final_state_sha256="0" * 64),
            lambda r: r["selected_after"].update(changed="yes"),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(mutation=index):
                changed = deepcopy(self.receipt)
                mutate(changed)
                with self.assertRaises(ValueError):
                    self.verify(changed)

    def test_same_shape_input_and_output_corruption_fail(self):
        path, summary, receipt = self.runs[0]
        manifest = receipt["datasets"]["2"]["manifest"]
        input_path = path / "data-2" / manifest["records"][0]["lr"]["path"]
        output_path = path / receipt["rows"][0]["predictions"][0]["path"]
        for changed_path in (input_path, output_path):
            original = changed_path.read_bytes()
            try:
                values = np.frombuffer(original, dtype="<f4").copy()
                values[0] += 0.0001
                changed_path.write_bytes(values.tobytes())
                with self.assertRaises(ValueError):
                    comparison.verify_artifacts(
                        path,
                        expected_receipt_hash=summary["result_sha256"],
                        expected_source_bindings=receipt["sources"],
                    )
            finally:
                changed_path.write_bytes(original)

    def test_independent_review_rehashed_metadata_regressions(self):
        for mutation in (
            "selected",
            "device",
            "dtype",
            "threads",
            "deterministic",
            "scale",
            "family",
            "settings",
            "zero_timing",
            "negative_training",
            "nonfinite_training",
        ):
            with self.subTest(mutation=mutation):
                changed = deepcopy(self.receipt)
                if mutation == "selected":
                    changed.update(selected_before={}, selected_after={})
                elif mutation in ("device", "dtype", "threads", "deterministic"):
                    key, value = {
                        "device": ("device", "cuda"),
                        "dtype": ("dtype", "float16"),
                        "threads": ("threads", 2),
                        "deterministic": ("deterministic_algorithms", False),
                    }[mutation]
                    changed["environment"][key] = value
                    for row in changed["rows"]:
                        row["environment_sha256"] = comparison.canonical_hash(
                            changed["environment"]
                        )
                elif mutation in ("scale", "family", "settings"):
                    config = changed["rows"][1]["config"]
                    if mutation == "scale":
                        config["scale"] = 4
                    elif mutation == "family":
                        config["architecture"] = "Res16x3-R"
                    else:
                        config["settings"]["feature_channels"] = 25
                    changed["rows"][1]["config_sha256"] = comparison.canonical_hash(config)
                elif mutation == "zero_timing":
                    changed["rows"][1]["latency"] = {
                        "samples_seconds": [0.0] * 5,
                        "median_seconds": 0.0,
                        "p95_seconds": 0.0,
                    }
                elif mutation == "negative_training":
                    changed["rows"][1]["training_seconds"] = -1.0
                else:
                    changed["rows"][1]["training_seconds"] = "unavailable"
                with self.assertRaises(ValueError):
                    self.verify(changed)

    def test_saved_state_and_escaped_prediction_path_fail(self):
        path, summary, receipt = self.runs[0]
        state_path = path / receipt["rows"][1]["state_file"]
        original = state_path.read_bytes()
        try:
            with np.load(state_path, allow_pickle=False) as archive:
                tensors = {name: archive[name].copy() for name in archive.files}
            first = next(iter(tensors))
            tensors[first].flat[0] += 0.01
            np.savez(state_path, **tensors)
            with self.assertRaises(ValueError):
                comparison.verify_artifacts(
                    path,
                    expected_receipt_hash=summary["result_sha256"],
                    expected_source_bindings=receipt["sources"],
                )
        finally:
            state_path.write_bytes(original)
        result_path = path / "result.json"
        original_result = result_path.read_bytes()
        try:
            changed = deepcopy(receipt)
            changed["rows"][0]["predictions"][0]["path"] = "../../outside.f32"
            result_path.write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                comparison.verify_artifacts(
                    path,
                    expected_receipt_hash=comparison.canonical_hash(changed),
                    expected_source_bindings=receipt["sources"],
                )
        finally:
            result_path.write_bytes(original_result)

    def test_promotion_is_read_only_blocked_and_trusted_hash_required(self):
        receipt = self.receipt
        decision = comparison.promotion_decision(
            receipt,
            expected_receipt_hash=comparison.canonical_hash(receipt),
            expected_source_bindings=receipt["sources"],
        )
        self.assertEqual(decision["status"], "blocked")
        self.assertFalse(decision["activated"])
        self.assertEqual(decision["preserved_selected_configs"], self.before)
        with self.assertRaises(ValueError):
            comparison.promotion_decision(
                receipt, expected_receipt_hash="0" * 64, expected_source_bindings=receipt["sources"]
            )


if __name__ == "__main__":
    unittest.main()
