"""Audit coverage must fail when exact nested requirement pins lack real results."""

import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_dependency_audit.py"
SPEC = importlib.util.spec_from_file_location("dependency_audit", SCRIPT)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class DependencyAuditTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="repixel-audit-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "base.txt").write_text("NumPy==2.3.5\nPillow==13.0.0\n")
        (self.root / "build.txt").write_text("pyproject_hooks==1.3.3\nwheel==0.48.0\n")
        (self.root / "dev.txt").write_text("-r base.txt\n-r build.txt\npytest==9.2.0\n")
        (self.root / "cpu.txt").write_text(audit.CPU_INDEX + "\ntorch==2.15.0+cpu\n")
        self.inputs = [self.root / "dev.txt", self.root / "cpu.txt"]
        self.expected = {
            "numpy": "2.3.5",
            "pillow": "13.0.0",
            "pyproject-hooks": "1.3.3",
            "wheel": "0.48.0",
            "pytest": "9.2.0",
            "torch": "2.15.0",
        }
        self.complete = {
            "dependencies": [
                {"name": "NUMPY", "version": "2.3.5", "vulns": []},
                {"name": "Pillow", "version": "13.0.0", "vulns": []},
                {"name": "PyProject.Hooks", "version": "1.3.3", "vulns": []},
                {"name": "wheel", "version": "0.48.0", "vulns": []},
                {"name": "pytest", "version": "9.2.0", "vulns": []},
                {"name": "torch", "version": "2.15.0", "vulns": []},
            ],
            "fixes": [],
        }

    def test_nested_pins_and_complete_normalized_results(self):
        self.assertEqual(audit.read_pins(self.inputs), self.expected)
        result = audit.check_result(self.complete, self.expected)
        self.assertTrue(result["passed"], result)
        self.assertEqual(result["matched_count"], 6)

    def test_missing_nested_base_and_build_rows_fail(self):
        incomplete = {"dependencies": self.complete["dependencies"][-2:]}
        result = audit.check_result(incomplete, audit.read_pins(self.inputs))
        self.assertFalse(result["passed"])
        self.assertEqual(
            result["missing"],
            ["numpy==2.3.5", "pillow==13.0.0", "pyproject-hooks==1.3.3", "wheel==0.48.0"],
        )

    def test_skipped_and_error_rows_never_count_as_audited(self):
        for field, value in (
            ("skip_reason", "Unavailable version"),
            ("skipped", True),
            ("error", "service unavailable"),
            ("errors", ["request failed"]),
        ):
            with self.subTest(field=field):
                report = copy.deepcopy(self.complete)
                report["dependencies"][0][field] = value
                result = audit.check_result(report, self.expected)
                self.assertFalse(result["passed"])
                self.assertIn("numpy==2.3.5", result["missing"])
                self.assertIn("Skipped or errored dependency: numpy", result["errors"])

    def test_versions_duplicates_and_unexpected_rows_fail(self):
        for mutation in ("wrong version", "duplicate", "unexpected"):
            with self.subTest(mutation=mutation):
                report = copy.deepcopy(self.complete)
                if mutation == "wrong version":
                    report["dependencies"][0]["version"] = "0.0.0"
                elif mutation == "duplicate":
                    report["dependencies"].append(
                        {"name": "numpy", "version": "2.3.5", "vulns": []}
                    )
                else:
                    report["dependencies"].append({"name": "unknown", "version": "1", "vulns": []})
                self.assertFalse(audit.check_result(report, self.expected)["passed"])

    def test_vulnerabilities_and_missing_vulnerability_evidence_fail(self):
        for vulns in ([{"id": "SYNTHETIC-TEST-ONLY"}], None, "not a list"):
            with self.subTest(vulns=vulns):
                report = copy.deepcopy(self.complete)
                report["dependencies"][0]["vulns"] = vulns
                self.assertFalse(audit.check_result(report, self.expected)["passed"])
        del report["dependencies"][0]["vulns"]
        self.assertFalse(audit.check_result(report, self.expected)["passed"])

    def test_malformed_and_top_level_error_results_fail(self):
        for report in ([], {}, {"dependencies": {}}, {"dependencies": None}):
            with self.subTest(report=report), self.assertRaises(ValueError):
                audit.check_result(report, self.expected)
        report = copy.deepcopy(self.complete)
        report["error"] = "timeout"
        self.assertFalse(audit.check_result(report, self.expected)["passed"])
        for row in (None, {"name": None}, {"name": "invalid name"}):
            with self.subTest(row=row):
                self.assertFalse(
                    audit.check_result({"dependencies": [row]}, self.expected)["passed"]
                )

    def test_cycles_conflicting_and_unpinned_requirements_fail(self):
        for content in ("-r dev.txt\n", "NumPy==2.3.5\nnumpy==1.0\n", "numpy>=2\n", ""):
            with self.subTest(content=content):
                (self.root / "dev.txt").write_text(content)
                with self.assertRaises(ValueError):
                    audit.read_pins([self.root / "dev.txt"])

    def test_only_cpu_torch_version_is_mapped(self):
        (self.root / "other.txt").write_text("custom==1.0+cpu\ntorch==2.15.0+cuda\n")
        self.assertEqual(
            audit.read_pins([self.root / "other.txt"]),
            {"custom": "1.0+cpu", "torch": "2.15.0+cuda"},
        )

    def test_cli_reports_failure_and_success_with_standard_library(self):
        path = self.root / "audit.json"
        command = [sys.executable, "-S", str(SCRIPT), str(path)]
        for profile in self.inputs:
            command.extend(["-r", str(profile)])
        for report, expected_status in (
            ({"dependencies": self.complete["dependencies"][-2:]}, 1),
            (self.complete, 0),
        ):
            with self.subTest(expected_status=expected_status):
                path.write_text(json.dumps(report))
                result = subprocess.run(command, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, expected_status, result.stderr)
                self.assertEqual(json.loads(result.stdout)["passed"], expected_status == 0)
        for text in (
            '{"dependencies": [], "dependencies": []}',
            '{"dependencies": NaN}',
            "not JSON",
        ):
            with self.subTest(text=text):
                path.write_text(text)
                result = subprocess.run(command, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertFalse(json.loads(result.stdout)["passed"])


if __name__ == "__main__":
    unittest.main()
