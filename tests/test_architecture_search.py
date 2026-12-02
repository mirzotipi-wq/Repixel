"""Hard supervisor and evidence failures, plus two real reproduced CPU trials."""

from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import signal
import statistics
import sys
import tempfile
import time
import unittest
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODULE_SPEC = importlib.util.spec_from_file_location(
    "architecture_search", ROOT / "research/architecture_search.py"
)
search = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(search)
HAS_TORCH = importlib.util.find_spec("torch") is not None


def spec():
    return json.loads((ROOT / "configs/experiments/search_space.json").read_text())


def small_spec():
    value = spec()
    value["candidates"] = value["candidates"][:1]
    return value


class AdmissionTests(unittest.TestCase):
    def test_default_plan_is_predeclared_and_detached(self):
        original = spec()
        value = search.validate_search_spec(original)
        self.assertEqual(value, original)
        value["protocol"]["train_ids"][0] = 999
        self.assertNotEqual(value, original)
        self.assertEqual(original["protocol"]["updates"], 2)
        self.assertEqual(original["protocol"]["repetitions"], 2)
        self.assertEqual(original["purpose"], "cpu_plumbing_only")

    def test_distinct_experiment_containers_and_ablation_identity(self):
        entries = search.load_candidates(
            {family: ROOT / f"configs/experiments/{family}.json" for family in search.FAMILIES}
        )
        self.assertEqual(len(entries), 18)
        self.assertEqual(len({entry["config_sha256"] for entry in entries}), 18)
        dense = [
            v for v in entries if v["family"] == "residual_dense" and v["config"]["scale"] == 2
        ]
        self.assertEqual(dense[0]["config"]["architecture"], dense[1]["config"]["architecture"])
        self.assertNotEqual(dense[0]["config_sha256"], dense[1]["config_sha256"])
        with self.assertRaises(ValueError):
            search.load_candidates({"arbitrary.module": "unused"})

    def test_admission_limits_reject_before_process_creation(self):
        mutations = [
            ("limits", "max_candidates", 3),
            ("limits", "max_trials", 7),
            ("limits", "trial_cpu_seconds", True),
            ("limits", "trial_wall_seconds", float("nan")),
            ("limits", "max_total_wall_seconds", 181),
            ("limits", "max_parameters", 24001),
            ("protocol", "updates", 33),
            ("protocol", "batch", 5),
            ("protocol", "lr_height", 65),
            ("protocol", "latency_samples", 2),
            ("protocol", "lr_width", 1),
            ("protocol", "seeds", [1, 1]),
            ("protocol", "heldout_ids", [101]),
            ("protocol", "scale", True),
        ]
        with mock.patch.object(search.subprocess, "Popen", side_effect=AssertionError("started")):
            for section, key, value in mutations:
                with self.subTest(section=section, key=key, value=value):
                    bad = spec()
                    bad[section][key] = value
                    with self.assertRaises(ValueError):
                        search.run_search(bad, "unused")
            bad = spec()
            bad["protocol"].update(batch=4, lr_height=64, lr_width=64)
            with self.assertRaises(ValueError):
                search.validate_search_spec(bad)

    def test_full_hash_family_and_parameter_caps(self):
        for mutation in ("hash", "family", "parameters", "duplicate", "unknown_key"):
            with self.subTest(mutation=mutation):
                bad = spec()
                if mutation == "hash":
                    bad["candidates"][0]["config"]["variant"] = "no_dense"
                elif mutation == "family":
                    bad["candidates"][0]["family"] = "os"
                elif mutation == "parameters":
                    bad["candidates"][0]["config"]["parameter_count"] = 24001
                elif mutation == "duplicate":
                    bad["candidates"][1] = deepcopy(bad["candidates"][0])
                else:
                    bad["protocol"]["override_limits"] = True
                with self.assertRaises(ValueError):
                    search.validate_search_spec(bad)

    def test_update_and_cpu_reservations_prevent_start(self):
        for limit, value in (("max_total_updates", 1), ("max_total_cpu_seconds", 10)):
            with self.subTest(limit=limit), tempfile.TemporaryDirectory() as directory:
                plan = small_spec()
                plan["limits"][limit] = value
                with mock.patch.object(
                    search.subprocess, "Popen", side_effect=AssertionError("started")
                ):
                    report = search.run_search(plan, Path(directory) / "run")
                self.assertEqual(report["accounting"]["started_trials"], 0)
                self.assertTrue(all(t["status"] == "not_started_budget" for t in report["trials"]))
                self.assertEqual(report["accounting"]["reserved_updates"], 0)

    def test_existing_output_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileExistsError):
                search.run_search(spec(), directory)

    def test_source_disjoint_fixtures_and_fp64_degradation(self):
        p = spec()["protocol"]
        fixtures, manifest = search._fixtures(p)
        self.assertEqual(len({v["hr_sha256"] for v in manifest}), 4)
        narrowing_difference = False
        for pairs in fixtures.values():
            for lr, hr in pairs:
                expected = np.empty_like(lr)
                for y in range(p["lr_height"]):
                    for x in range(p["lr_width"]):
                        block = hr[:, :, 2 * y : 2 * y + 2, 2 * x : 2 * x + 2]
                        for channel in range(3):
                            expected[0, channel, y, x] = (
                                math.fsum(
                                    float(block[0, channel, dy, dx])
                                    for dy in range(2)
                                    for dx in range(2)
                                )
                                / 4
                            )
                np.testing.assert_array_equal(lr, expected)
                fp32 = hr.reshape(1, 3, 8, 2, 8, 2).mean(axis=(3, 5), dtype=np.float32)
                narrowing_difference |= bool(np.any(lr != fp32))
        self.assertTrue(
            narrowing_difference, "fixture must distinguish FP64 accumulation from FP32"
        )


class SupervisorTests(unittest.TestCase):
    def test_native_stall_is_killed_without_cooperative_check(self):
        with tempfile.TemporaryDirectory() as directory:
            start = time.monotonic()
            report = search._supervise(
                [sys.executable, "-c", "import ctypes; ctypes.CDLL(None).sleep(30)"],
                Path(directory),
                0.15,
            )
            self.assertLess(time.monotonic() - start, 3)
            self.assertEqual(report["status"], "timeout")
            self.assertEqual(report["returncode"], -signal.SIGKILL)
            self.assertFalse(report["progress"]["accounting_complete"])
            self.assertGreater(report["cpu_seconds"], 0)

    def test_cpu_limit_kills_busy_trial(self):
        with tempfile.TemporaryDirectory() as directory:
            code = (
                "import resource; resource.setrlimit(resource.RLIMIT_CPU,(1,1))\nwhile True: pass"
            )
            report = search._supervise([sys.executable, "-c", code], Path(directory), 4)
            self.assertEqual(report["status"], "cpu_limit_or_signal")
            self.assertGreater(report["cpu_seconds"], 0.5)
            self.assertLess(report["cpu_seconds"], 2)

    def test_partial_work_receipt_survives_hard_termination(self):
        with tempfile.TemporaryDirectory() as directory:
            progress = {
                "completed_updates": 1,
                "attempted_updates": 2,
                "forward_calls": 2,
                "accounting_complete": False,
            }
            path = Path(directory) / "progress.json"
            code = (
                f"from pathlib import Path; Path({str(path)!r}).write_text({json.dumps(progress)!r}); "
                "import ctypes; ctypes.CDLL(None).sleep(30)"
            )
            report = search._supervise([sys.executable, "-c", code], Path(directory), 0.15)
            self.assertEqual(report["status"], "timeout")
            self.assertEqual(report["progress"]["completed_updates"], 1)
            self.assertEqual(report["progress"]["attempted_updates"], 2)
            self.assertFalse(report["progress"]["accounting_complete"])

    def test_exit_failure_and_malformed_receipts_are_recorded(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "result.json").write_text("[]")
            report = search._supervise(
                [sys.executable, "-c", "raise SystemExit(7)"], Path(directory), 2
            )
            self.assertEqual(report["status"], "failed")
            self.assertEqual(report["returncode"], 7)
            self.assertEqual(report["progress"]["completed_updates"], 0)

    def test_total_wall_deadline_stops_remaining_trials(self):
        with tempfile.TemporaryDirectory() as directory:
            plan = small_spec()
            plan["limits"].update(trial_wall_seconds=0.01, max_total_wall_seconds=0.01)
            report = search.run_search(plan, Path(directory) / "run")
            self.assertEqual(report["status"], "partial")
            self.assertLessEqual(report["accounting"]["started_trials"], 1)
            self.assertEqual(report["accounting"]["completed_updates_lower_bound"], 0)
            self.assertEqual(report["trials"][-1]["status"], "not_started_budget")

    def test_interrupt_kills_child_and_preserves_observed_cpu(self):
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(search.time, "sleep", side_effect=KeyboardInterrupt):
                report = search._supervise(
                    [sys.executable, "-c", "import time; time.sleep(30)"], Path(directory), 2
                )
            self.assertEqual(report["status"], "cancelled")
            self.assertEqual(report["returncode"], -signal.SIGKILL)
            self.assertGreaterEqual(report["cpu_seconds"], 0)


@unittest.skipUnless(HAS_TORCH, "optional CPU PyTorch unavailable")
class RealTrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix="repixel-a048-test-")
        cls.report = search.run_search(small_spec(), Path(cls.directory.name) / "run")

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_real_updates_reproduce_and_preserve_selection(self):
        report = self.report
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["accounting"]["completed_updates_lower_bound"], 4)
        self.assertEqual(report["accounting"]["reserved_updates"], 4)
        self.assertTrue(report["selected_configs_unchanged"])
        self.assertTrue(report["source_unchanged"])
        self.assertFalse(report["activation_performed"])
        first, repeat = report["trials"]
        for field in (
            "state_sha256",
            "prediction_sha256",
            "quality",
            "dataset_sha256",
            "environment",
        ):
            self.assertEqual(first[field], repeat[field])
        for trial in report["trials"]:
            self.assertEqual(trial["progress"]["completed_updates"], 2)
            self.assertEqual(trial["progress"]["attempted_updates"], 2)
            self.assertTrue(trial["progress"]["accounting_complete"])
            self.assertEqual(trial["environment"]["device"], "cpu")
            self.assertEqual(trial["environment"]["threads"], 1)
            self.assertGreater(trial["cpu_seconds"], 0)
            self.assertEqual(len(trial["latency"]["samples_seconds"]), 5)
            search._verify_measurements(trial, trial["protocol"])
        saved = json.loads((Path(self.directory.name) / "run/report.json").read_text())
        self.assertEqual(saved, report)
        declared = json.loads((Path(self.directory.name) / "run/preregistered.json").read_text())
        self.assertEqual(declared["trials"], [])
        self.assertEqual(declared["spec"], small_spec())

    def test_strict_builder_failure_keeps_budget_reserved(self):
        plan = small_spec()
        candidate = plan["candidates"][0]
        candidate["config"]["unapproved_option"] = True
        candidate["config_sha256"] = search.canonical_hash(candidate["config"])
        plan["limits"]["max_total_updates"] = 2
        with tempfile.TemporaryDirectory() as directory:
            report = search.run_search(plan, Path(directory) / "run")
        self.assertEqual(report["trials"][0]["status"], "failed")
        self.assertIn("ValueError", report["trials"][0]["error"])
        self.assertEqual(report["trials"][1]["status"], "not_started_budget")
        self.assertEqual(report["accounting"]["reserved_updates"], 2)
        self.assertEqual(report["accounting"]["completed_updates_lower_bound"], 0)
        self.assertGreater(report["accounting"]["observed_child_cpu_seconds"], 0)

    def _structural_gate_fixture(self):
        # Metadata-only unit fixture to exercise the gate's branches. This does
        # not convert the measured plumbing run into representative evidence.
        trials = deepcopy(self.report["trials"])
        for trial in trials:
            trial["purpose"] = "representative_quality_latency"
            trial["protocol"]["fixture_generator"] = "unit-test-only-gate-schema"
            trial["protocol_sha256"] = search.canonical_hash(trial["protocol"])
        return trials

    def test_plumbing_missing_and_relabelled_evidence_refuse_promotion(self):
        threshold = {"min_psnr_gain_db": 0, "max_latency_ratio": 1}
        trials = deepcopy(self.report["trials"])
        for candidate, baseline in (([], trials), (trials, []), (trials, trials)):
            self.assertFalse(
                search.gate_promotion(candidate, baseline, threshold)["eligible_for_review"]
            )
        for trial in trials:
            trial["purpose"] = "representative_quality_latency"
        result = search.gate_promotion(trials, trials, threshold)
        self.assertFalse(result["eligible_for_review"])
        self.assertIn("plumbing", result["reasons"][0])

    def test_structurally_complete_evidence_only_proposes_review(self):
        trials = self._structural_gate_fixture()
        result = search.gate_promotion(
            trials, trials, {"min_psnr_gain_db": 0, "max_latency_ratio": 1}
        )
        self.assertEqual(
            result, {"eligible_for_review": True, "reasons": [], "activation_performed": False}
        )

    def test_failures_mismatches_and_missing_measurements_refuse(self):
        baseline = self._structural_gate_fixture()
        for defect in (
            "failure",
            "updates",
            "seed",
            "config",
            "data",
            "runtime",
            "budget",
            "state",
            "prediction",
            "quality",
            "raw_quality",
            "latency",
            "raw_latency",
            "parameters",
            "attempted_updates",
            "image_contract",
            "latency_warmups",
            "latency_batch",
            "latency_scope",
            "source",
        ):
            with self.subTest(defect=defect):
                candidate = deepcopy(baseline)
                t = candidate[0]
                if defect == "failure":
                    t["status"] = "timeout"
                elif defect == "updates":
                    t["progress"]["completed_updates"] = 1
                elif defect == "seed":
                    candidate.pop()
                elif defect == "config":
                    t["config"]["variant"] = "changed"
                elif defect == "data":
                    t["fixture_manifest"][0]["source_id"] += 1
                elif defect == "runtime":
                    t["environment"]["threads"] = 2
                elif defect == "budget":
                    t["trial_limits"]["trial_cpu_seconds"] += 1
                elif defect == "state":
                    t["state_sha256"] = "0" * 64
                elif defect == "prediction":
                    t["prediction_sha256"] = "1" * 64
                elif defect == "quality":
                    t["quality"]["pooled_psnr_db"] += 1
                elif defect == "raw_quality":
                    t["quality"]["per_image"].pop()
                elif defect == "latency":
                    t["latency"]["median_seconds"] *= 2
                elif defect == "raw_latency":
                    t["latency"]["samples_seconds"] = []
                elif defect == "parameters":
                    t["actual_parameters"] += 1
                elif defect == "attempted_updates":
                    t["progress"]["attempted_updates"] += 1
                elif defect == "image_contract":
                    t["quality"]["per_image"][0]["record"].pop("contracts")
                elif defect == "latency_warmups":
                    t["latency"]["warmups"] += 1
                elif defect == "latency_batch":
                    t["latency"]["batch"] += 1
                elif defect == "latency_scope":
                    t["latency"]["scope"] = "different_workload"
                else:
                    t["source_sha256"] = "f" * 64
                result = search.gate_promotion(
                    candidate, baseline, {"min_psnr_gain_db": 0, "max_latency_ratio": 1}
                )
                self.assertFalse(result["eligible_for_review"])
                self.assertFalse(result["activation_performed"])

    def test_measured_quality_and_latency_thresholds_both_apply(self):
        baseline = self._structural_gate_fixture()
        candidate = deepcopy(baseline)
        for t in candidate:
            t["latency"]["samples_seconds"] = [v * 3 for v in t["latency"]["samples_seconds"]]
            t["latency"]["median_seconds"] = statistics.median(t["latency"]["samples_seconds"])
        result = search.gate_promotion(
            candidate, baseline, {"min_psnr_gain_db": 0.1, "max_latency_ratio": 1}
        )
        self.assertEqual(len(result["reasons"]), 2)
        for invalid in (True, math.nan, -1):
            result = search.gate_promotion(
                baseline, baseline, {"min_psnr_gain_db": invalid, "max_latency_ratio": 1}
            )
            self.assertFalse(result["eligible_for_review"])


if __name__ == "__main__":
    unittest.main()
