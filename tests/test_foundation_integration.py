"""Public foundation flow: local execution, report/review, handoff and derived views."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".agents/orchestration"))

import orchestrator  # noqa: E402
from context_builder import build_context  # noqa: E402
from state_store import StateStore  # noqa: E402
from state_views import VIEW_SCHEMAS  # noqa: E402
from wave_manager import write_handoff  # noqa: E402


class FoundationIntegrationTests(unittest.TestCase):
    def setUp(self):
        fixtures = ROOT / ".agents/runs/test-fixtures"
        fixtures.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="foundation-", dir=fixtures)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.registry = {
            "agents": [{"id": "001"}, {"id": "002"}],
            "tasks": [
                {
                    "id": f"A{index:03d}",
                    "agent_id": f"{index:03d}",
                    "wave": index,
                    "title": f"Integration fixture {index}",
                    "objective": "Exercise actual foundation interfaces",
                    "scope": [f"component{index}.txt"],
                    "acceptance_criteria": ["Preserve real fixture evidence"],
                    "dependencies": [] if index == 1 else ["A001"],
                    "status": "pending",
                    "attempts": 0,
                }
                for index in (1, 2)
            ],
        }
        self.registry_path = self.write("registry.json", self.registry)
        self.policy = self.write(
            "policy.json",
            {
                "schema_version": 1,
                "max_concurrent_agents": 2,
                "max_attempts_per_task": 2,
                "agent_timeout_seconds": 2,
                "max_campaign_compute_seconds": 20,
                "max_campaign_wall_seconds": 60,
                "max_command_output_bytes": 1024,
            },
        )
        self.store = StateStore(self.root / "state")
        self.invoke(
            "init", "--registry", str(self.registry_path), "--campaign-id", "integration-test"
        )

    def write(self, name, value):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(value), encoding="utf-8")
        return target

    def invoke(self, *arguments, code=0):
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            result = orchestrator.main(
                [
                    "--state-dir",
                    str(self.store.directory),
                    "--resource-limits",
                    str(self.policy),
                    *arguments,
                ]
            )
        self.assertEqual(result, code, errors.getvalue() or output.getvalue())
        return json.loads(output.getvalue() or errors.getvalue())

    def test_real_local_result_requires_report_and_review_before_next_wave_context(self):
        (self.root / "component1.txt").write_text("Reproducible fixture source\n")
        context = build_context(self.root, self.registry["tasks"][0], files=["component1.txt"])
        self.assertIn("Reproducible fixture source", context["files"][0]["content"])
        self.invoke("start")
        result = self.invoke(
            "run-local",
            "--task-id",
            "A001",
            "--cwd",
            str(self.root),
            "--timeout-seconds",
            "1",
            "--",
            sys.executable,
            "-c",
            "print('foundation fixture executed')",
        )
        self.assertEqual(self.invoke("next")["assignments"], [])
        report = {field: [] for field in orchestrator.REPORT_FIELDS}
        report.update(
            agent_id="001",
            specialization="Integration test fixture",
            objective="Exercise foundation flow",
            initial_repository_state="Fresh isolated fixture campaign",
            execution_kind="sequential_assignment",
            status="completed",
            commands_executed=[{"argv": result["argv"]}],
            tests_executed=[{"argv": result["argv"]}],
            test_results=[{"exit_code": result["exit_code"], "output": result["output"]}],
            completion_evidence=[f"Observed local run {result['run_id']} exited with zero"],
        )
        path = self.write(".agents/reports/agents/001.json", report)
        self.invoke("record-report", "--task-id", "A001", "--report", str(path))
        self.assertEqual(self.invoke("status")["accepted_assignments"], 0)
        self.assertEqual(self.invoke("next")["assignments"], [])
        review = {
            "status": "approved",
            "reviewer": "integration-review-fixture",
            "evidence": ["Fixture inspected actual preserved command output"],
        }
        review_path = self.write("review.json", review)
        self.invoke("record-report", "--task-id", "A001", "--review-file", str(review_path))
        self.assertTrue(self.invoke("audit")["ok"])
        status = self.invoke("status")
        self.assertEqual(status["accepted_assignments"], 1)
        self.assertEqual(status["reported_independent_agent_executions"], 0)
        self.assertEqual(status["observed_local_commands"], 1)
        self.assertEqual(self.invoke("next")["assignments"][0]["id"], "A002")
        handoff = write_handoff(self.root, 1, state=self.store.read(), registry=self.registry)
        self.assertTrue(handoff["handoff"]["ready_for_completion"])
        next_context = build_context(self.root, self.registry["tasks"][1], files=[])
        self.assertEqual(next_context["prior_handoff"]["path"], handoff["json_path"])
        self.assertFalse(next_context["prior_handoff"]["truncated"])
        self.assertEqual(
            self.store.read()["tasks"]["A001"]["attempts"][0]["command_result"]["exit_code"], 0
        )

    def test_exports_are_reproducible_source_bound_and_do_not_mutate_or_invent_capabilities(self):
        original = self.store.path.read_bytes()
        expected_digest = orchestrator.digest(self.store.read())
        first = self.invoke("export-state", "--output-dir", str(self.root / "views"))
        original_views = {name: Path(path).read_bytes() for name, path in first["files"].items()}
        second = self.invoke("export-state", "--output-dir", str(self.root / "views"))
        self.assertEqual(first, second)
        self.assertEqual(self.store.path.read_bytes(), original)
        for name, path in first["files"].items():
            content = Path(path).read_bytes()
            self.assertEqual(content, original_views[name])
            view = json.loads(content)
            self.assertEqual(view["source_state_sha256"], expected_digest)
            self.assertEqual(view["source_state_revision"], self.store.read()["revision"])
            self.assertFalse(view["authoritative"])
            self.assertNotIn("capability_matrix", view)
            self.assertNotIn("maturity", view)
        self.assertFalse((self.root / "views/capability_matrix.json").exists())
        self.invoke("start")
        third = self.invoke("export-state", "--output-dir", str(self.root / "views"))
        self.assertNotEqual(third["source_state_sha256"], expected_digest)
        self.assertGreater(third["source_state_revision"], first["source_state_revision"])

    @unittest.skipUnless(
        importlib.util.find_spec("jsonschema"), "Optional JSON Schema validator unavailable"
    )
    def test_all_derived_exports_validate_against_versioned_json_schemas(self):
        import jsonschema

        result = self.invoke("export-state", "--output-dir", str(self.root / "views"))
        for path in result["files"].values():
            document = json.loads(Path(path).read_text())
            schema = VIEW_SCHEMAS[document["view_kind"]]
            jsonschema.Draft202012Validator.check_schema(schema)
            jsonschema.Draft202012Validator(schema).validate(document)

    def test_real_registry_initializes_hundred_plans_without_fabricated_execution(self):
        self.store = StateStore(self.root / "real-registry-state")
        result = self.invoke("init", "--registry", str(ROOT / ".agents/config/agent_registry.yaml"))
        self.assertEqual(result["registered_assignments"], 100)
        self.assertEqual(result["accepted_assignments"], 0)
        self.assertEqual(result["observed_local_commands"], 0)
        self.assertEqual(result["reported_executions"], 0)
        self.assertEqual(result["resource_policy"]["max_attempts_per_task"], 2)


if __name__ == "__main__":
    unittest.main()
