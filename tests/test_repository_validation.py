"""Evidence presence and literal Linux workflow regression checks."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location(
    "repository_validation", SCRIPTS / "validate_repository.py"
)
validation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validation)


class RepositoryGateTests(unittest.TestCase):
    def test_missing_evidence_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertTrue(validation.check_reports(root))
            self.assertEqual(len(validation.check_docs(root)), len(validation.REQUIRED_DOCS))
            self.assertTrue(validation.check_workflows(root))

    def test_unpinned_runner_and_recursive_trigger_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workflows = root / ".github/workflows"
            workflows.mkdir(parents=True)
            path = workflows / "ci.yml"
            common = "name: test\non: push\nconcurrency:\n  group: test\n  cancel-in-progress: true\njobs:\n  tests:\n    timeout-minutes: 10\n    runs-on: "
            path.write_text(common + "ubuntu-24.04\n")
            self.assertEqual(validation.check_workflows(root), [])
            path.write_text(common + "ubuntu-latest\n")
            self.assertTrue(validation.check_workflows(root))
            path.write_text((common + "ubuntu-24.04\n").replace("on: push", "on: workflow_run"))
            self.assertTrue(validation.check_workflows(root))


if __name__ == "__main__":
    unittest.main()
