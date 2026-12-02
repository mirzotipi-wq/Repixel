"""Evidence presence and literal Linux workflow regression checks."""

import importlib.util
import copy
import json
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
            self.assertTrue(validation.check_progress(root))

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


class ProgressGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repository = SCRIPTS.parent
        cls.registry = json.loads(
            (cls.repository / ".agents/config/agent_registry.yaml").read_text()
        )
        cls.recorded_state = json.loads(
            (cls.repository / ".agents/state/project_state.json").read_text()
        )

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="repixel-progress-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.registry_path = self.root / ".agents/config/agent_registry.yaml"
        self.registry_path.parent.mkdir(parents=True)
        self.registry_path.write_text(json.dumps(self.registry))
        self.state_path = self.root / ".agents/state/project_state.json"
        self.state_path.parent.mkdir(parents=True)
        self.state = copy.deepcopy(self.recorded_state)
        self.count = sum(t["status"] == "completed" for t in self.state["tasks"].values())
        self.write_state()
        self.write_headlines(self.count)

    def write_state(self):
        self.state_path.write_text(json.dumps(self.state))

    def write_headlines(self, count):
        for name in validation.PROGRESS_DOCS:
            (self.root / name).write_text(
                f"# Current project\n\n**{count}/100 assignments accepted.** "
                "Independent evidence is retained.\n\n"
                "Earlier checkpoints had fewer assignments accepted.\n"
            )

    def test_current_counts_pass_without_mutating_canonical_evidence(self):
        before = self.state_path.read_bytes()
        self.assertEqual(validation.check_progress(self.root), [])
        self.assertEqual(self.state_path.read_bytes(), before)
        self.assertFalse((self.state_path.parent / ".project_state.lock").exists())

    def test_zero_accepted_campaign_is_supported(self):
        for task in self.state["tasks"].values():
            task.update(status="pending", attempts=[], reports=[], report=None, review=None)
        self.state["current_wave"] = 1
        self.write_state()
        self.write_headlines(0)
        self.assertEqual(validation.check_progress(self.root), [])

    def test_stale_count_in_each_public_document_is_rejected(self):
        for name in validation.PROGRESS_DOCS:
            with self.subTest(document=name):
                self.write_headlines(self.count)
                (self.root / name).write_text(f"**{self.count - 1}/100 assignments accepted.**\n")
                errors = validation.check_progress(self.root)
                self.assertTrue(any(error.startswith(name + ":") for error in errors))

    def test_missing_malformed_duplicate_and_wrong_total_are_rejected(self):
        path = self.root / "README.md"
        for content in (
            "# No current summary\n",
            f"{self.count}/100 assignments accepted.\n",
            f"**{self.count}/100 assignments accepted**\n",
            f"**{self.count}/100 assignments accepted.**\n" * 2,
            f"**{self.count}/99 assignments accepted.**\n",
        ):
            with self.subTest(content=content):
                path.write_text(content)
                self.assertTrue(validation.check_progress(self.root))
        path.unlink()
        self.assertTrue(validation.check_progress(self.root))

    def test_approved_label_cannot_replace_report_bound_review(self):
        task_id = next(k for k, t in self.state["tasks"].items() if t["status"] == "completed")
        for field, value in (
            ("reviewer", task_id),
            ("report_sha256", "0" * 64),
            ("status", "rejected"),
        ):
            with self.subTest(field=field):
                self.state = copy.deepcopy(self.recorded_state)
                self.state["tasks"][task_id]["review"][field] = value
                self.write_state()
                self.assertTrue(validation.check_progress(self.root))

    def test_forged_report_or_missing_snapshot_fails_even_with_matching_count(self):
        task_id = next(k for k, t in self.state["tasks"].items() if t["status"] == "completed")
        for mode in ("report", "snapshot"):
            with self.subTest(mode=mode):
                self.state = copy.deepcopy(self.recorded_state)
                task = self.state["tasks"][task_id]
                if mode == "report":
                    task["report"]["completion_evidence"] = []
                else:
                    task["reports"] = []
                self.write_state()
                self.assertTrue(validation.check_progress(self.root))

    def test_registry_state_identity_and_count_must_agree(self):
        self.state["tasks"].pop(next(iter(self.state["tasks"])))
        self.write_state()
        self.assertTrue(validation.check_progress(self.root))
        self.state = copy.deepcopy(self.recorded_state)
        self.write_state()
        registry = copy.deepcopy(self.registry)
        registry["tasks"].pop()
        self.registry_path.write_text(json.dumps(registry))
        self.assertTrue(validation.check_progress(self.root))

    def test_missing_malformed_and_duplicate_key_state_fail_closed(self):
        for content in ("[]", "{}", "{", '{"schema_version":1,"schema_version":1}'):
            with self.subTest(content=content):
                self.state_path.write_text(content)
                self.assertTrue(validation.check_progress(self.root))
        self.state_path.unlink()
        self.assertTrue(validation.check_progress(self.root))


if __name__ == "__main__":
    unittest.main()
