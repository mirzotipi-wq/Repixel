"""Regression for a schema-invalid accepted projection without rewriting history."""

import copy
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import report_assignment  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "report_correction", ROOT / "scripts/correct_a029_report_format.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
import orchestrator  # noqa: E402


class ReportFormatCorrectionTests(unittest.TestCase):
    def setUp(self):
        self.state = json.loads(
            (ROOT / ".agents/reports/audits/a029-format-original-state.json").read_text()
        )
        self.report = copy.deepcopy(self.state["tasks"]["A029"]["report"])
        self.report["benchmark_results"] = [self.report["benchmark_results"]]
        self.review = {
            "status": "approved",
            "reviewer": "root-coordinator",
            "tests_passed": True,
            "report_sha256": MODULE.digest(self.report),
            "evidence": ["Exact format-only change"],
        }
        self.migration_review = {
            "status": "approved",
            "reviewer": "030",
            "tests_passed": True,
            "evidence": ["Independent migration review"],
            "implementation_sha256": "script",
            "validation_source_sha256": {"validator": "source"},
            "corrected_report_sha256": MODULE.digest(self.report),
            "original_state_sha256": MODULE.ORIGINAL_STATE_SHA256,
        }

    def apply(self):
        return MODULE.correct(
            self.state,
            self.report,
            self.review,
            self.migration_review,
            implementation_sha256="script",
            source_hashes={"validator": "source"},
        )

    def test_preserves_raw_history_attempts_policy_clock_and_other_tasks(self):
        before = copy.deepcopy(self.state)
        self.apply()
        old, new = before["tasks"]["A029"], self.state["tasks"]["A029"]
        self.assertEqual(old["reports"], new["reports"][:-1])
        self.assertEqual(old["attempts"][0]["reviews"], new["attempts"][0]["reviews"][:-1])
        self.assertEqual(old["attempts"][0]["reports"], new["attempts"][0]["reports"][:-1])
        for key in old["attempts"][0]:
            if key not in {"reports", "reviews"}:
                self.assertEqual(old["attempts"][0][key], new["attempts"][0][key])
        self.assertEqual(len(old["attempts"]), len(new["attempts"]))
        self.assertEqual(before["events"], self.state["events"][:-1])
        for key in before:
            if key not in {"tasks", "events", "updated_at"}:
                self.assertEqual(before[key], self.state[key])
        for task_id in before["tasks"]:
            if task_id != "A029":
                self.assertEqual(before["tasks"][task_id], self.state["tasks"][task_id])
        self.assertEqual(old["status"], new["status"])
        self.assertTrue(MODULE.audit(self.state)["ok"])

    def test_stale_lease_replay_and_any_evidence_change_are_rejected(self):
        self.state["revision"] += 1
        with self.assertRaises(MODULE.StateError):
            self.apply()
        self.state["revision"] -= 1
        self.report["benchmark_results"][0]["invented"] = 1
        with self.assertRaises(MODULE.StateError):
            self.apply()
        del self.report["benchmark_results"][0]["invented"]
        self.apply()
        with self.assertRaises(MODULE.StateError):
            self.apply()

    def test_missing_stale_failed_or_self_review_never_mutates_state(self):
        for key, value in (
            ("status", "rejected"),
            ("tests_passed", False),
            ("reviewer", "root-coordinator"),
            ("evidence", []),
            ("implementation_sha256", "different"),
            ("validation_source_sha256", {}),
            ("corrected_report_sha256", "different"),
        ):
            with self.subTest(key=key):
                before = copy.deepcopy(self.state)
                old = self.migration_review[key]
                self.migration_review[key] = value
                with self.assertRaises(MODULE.StateError):
                    self.apply()
                self.assertEqual(before, self.state)
                self.migration_review[key] = old

    def test_all_schema_array_fields_are_enforced_without_jsonschema(self):
        schema = json.loads((ROOT / ".agents/schemas/report.schema.json").read_text())
        required = {
            key for key, value in schema["properties"].items() if value.get("type") == "array"
        }
        self.assertEqual(required, orchestrator.REPORT_ARRAY_FIELDS)
        self.assertEqual(required, report_assignment.ARRAY_FIELDS)
        for key in sorted(required):
            with self.subTest(key=key):
                invalid = copy.deepcopy(self.report)
                invalid[key] = {"unexpected": "mapping"}
                with self.assertRaises(MODULE.StateError):
                    orchestrator.validate_report(invalid, self.state["tasks"]["A029"])
                with self.assertRaises(ValueError):
                    report_assignment.validate(invalid)

    def test_ordinary_accepted_task_mutation_still_rejected(self):
        with self.assertRaisesRegex(MODULE.StateError, "immutable"):
            orchestrator.record_report(
                self.state, SimpleNamespace(task_id="A029"), self.report, self.review
            )


if __name__ == "__main__":
    unittest.main()
