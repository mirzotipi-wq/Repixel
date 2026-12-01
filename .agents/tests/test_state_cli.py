"""Behavioral tests for transactional state and the manual campaign CLI."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import multiprocessing
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock


ORCHESTRATION = Path(__file__).resolve().parents[1] / "orchestration"
FIXTURES = Path(__file__).resolve().parents[1] / "runs/test-fixtures"
sys.path.insert(0, str(ORCHESTRATION))
import orchestrator  # noqa: E402
from state_store import StateError, StateStore, load_json  # noqa: E402


def fixture_registry():
    return {
        "agents": [{"id": f"{index:03d}"} for index in range(1, 5)],
        "tasks": [
            {
                "id": f"A{index:03d}",
                "agent_id": f"{index:03d}",
                "wave": 2 if index == 4 else 1,
                "title": f"Task {index}",
                "dependencies": ["A001"] if index == 4 else [],
                "scope": [f"component{index}/**"],
                "acceptance_criteria": ["Verify behavior"],
                "status": "pending",
                "attempts": 0,
            }
            for index in range(1, 5)
        ],
    }


def fixture_report(agent_id="001", status="completed"):
    report = {field: [] for field in orchestrator.REPORT_FIELDS}
    report.update(
        agent_id=agent_id,
        specialization="Test engineer",
        objective="Verify behavior",
        initial_repository_state="Fixture base commit",
        execution_kind="independent_agent",
        status=status,
        commands_executed=["python -m unittest"],
        tests_executed=["python -m unittest"],
        test_results=[{"command": "python -m unittest", "exit_code": 0}],
        completion_evidence=["Fixture test command passed"] if status == "completed" else [],
    )
    return report


def fixture_state():
    return {
        "schema_version": 1,
        "campaign_id": "test",
        "status": "initialized",
        "tasks": orchestrator.registry_tasks(fixture_registry()),
        "events": [],
        "counter": 0,
    }


def increment_state(directory, repetitions):
    store = StateStore(directory)
    for _ in range(repetitions):
        store.transaction(lambda state: state.update(counter=state["counter"] + 1))


def crash_during_transaction(directory):
    def mutate(state):
        state["counter"] = 999
        os._exit(77)

    StateStore(directory).transaction(mutate)


class StateStoreTests(unittest.TestCase):
    def setUp(self):
        FIXTURES.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix="state-", dir=FIXTURES)
        self.addCleanup(self.temporary.cleanup)
        self.store = StateStore(self.temporary.name)
        self.store.initialize(fixture_state())

    def test_callback_failure_preserves_original_bytes(self):
        original = self.store.path.read_bytes()

        def fail(state):
            state["counter"] = 9
            raise RuntimeError("aborted mutation")

        with self.assertRaises(RuntimeError):
            self.store.transaction(fail)
        self.assertEqual(original, self.store.path.read_bytes())

    def test_invalid_snapshot_preserves_original_bytes(self):
        original = self.store.path.read_bytes()
        with self.assertRaises(StateError):
            self.store.transaction(lambda state: state.update(schema_version=2))
        self.assertEqual(original, self.store.path.read_bytes())
        with self.assertRaises(StateError):
            self.store.transaction(lambda state: state.update(counter=float("inf")))
        self.assertEqual(original, self.store.path.read_bytes())

    def test_replace_failure_cleans_temporary_without_losing_state(self):
        original = self.store.path.read_bytes()
        with mock.patch("state_store.os.replace", side_effect=OSError("disk error")):
            with self.assertRaises(OSError):
                self.store.transaction(lambda state: state.update(counter=1))
        self.assertEqual(original, self.store.path.read_bytes())
        self.assertEqual(list(self.store.directory.glob("*.tmp")), [])

    def test_initialize_never_overwrites_and_campaign_identity_is_fixed(self):
        original = self.store.path.read_bytes()
        with self.assertRaises(StateError):
            self.store.initialize(fixture_state())
        with self.assertRaises(StateError):
            self.store.transaction(lambda state: state.update(campaign_id="different"))
        self.assertEqual(original, self.store.path.read_bytes())

    def test_read_is_detached_from_persisted_state(self):
        snapshot = self.store.read()
        snapshot["tasks"]["A001"]["scope"].append("elsewhere")
        self.assertEqual(self.store.read()["tasks"]["A001"]["scope"], ["component1/**"])

    def test_lock_timeout_is_bounded(self):
        with self.store._locked():
            with self.assertRaisesRegex(StateError, "Timed out"):
                StateStore(self.temporary.name, lock_timeout=0).read()

    def test_concurrent_writers_do_not_lose_updates(self):
        context = multiprocessing.get_context("fork")
        workers = [
            context.Process(target=increment_state, args=(self.temporary.name, 10))
            for _ in range(4)
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=10)
            if worker.is_alive():
                worker.kill()
                worker.join()
            self.assertEqual(worker.exitcode, 0)
        snapshot = self.store.read()
        self.assertEqual(snapshot["counter"], 40)
        self.assertEqual(snapshot["revision"], 40)

    def test_actual_process_crash_leaves_previous_snapshot_readable(self):
        original = self.store.path.read_bytes()
        worker = multiprocessing.get_context("fork").Process(
            target=crash_during_transaction, args=(self.temporary.name,)
        )
        worker.start()
        worker.join(timeout=5)
        if worker.is_alive():
            worker.kill()
            worker.join()
        self.assertEqual(worker.exitcode, 77)
        self.assertEqual(original, self.store.path.read_bytes())
        self.store.transaction(lambda state: state.update(counter=1))
        self.assertEqual(self.store.read()["counter"], 1)

    def test_strict_json_rejects_duplicate_keys_and_nonfinite_numbers(self):
        source = self.store.directory / "bad.json"
        for raw in ('{"a":1,"a":2}', '{"a":NaN}', '{"a":1e999}'):
            source.write_text(raw)
            with self.subTest(raw=raw), self.assertRaises(StateError):
                load_json(source)

    def test_oversized_json_and_symlink_state_are_rejected(self):
        source = self.store.directory / "large.json"
        source.write_text('{"a":"long"}')
        with self.assertRaises(StateError):
            load_json(source, max_bytes=3)
        original = self.store.path.read_bytes()
        target = self.store.directory / "target.json"
        target.write_bytes(original)
        self.store.path.unlink()
        self.store.path.symlink_to(target)
        with self.assertRaises(StateError):
            self.store.read()
        self.assertEqual(original, target.read_bytes())


class CampaignCliTests(unittest.TestCase):
    def setUp(self):
        FIXTURES.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix="cli-", dir=FIXTURES)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.directory = self.root / "state"
        self.registry = self.root / "registry.yaml"
        self.policy = self.root / "resource_limits.json"
        self.policy.write_text(json.dumps({"schema_version": 1, "max_attempts_per_task": 2}))
        self.registry.write_text(json.dumps(fixture_registry()))
        self.invoke("init", "--registry", str(self.registry), "--campaign-id", "test")

    @property
    def store(self):
        return StateStore(self.directory)

    def invoke(self, *arguments, code=0):
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            actual = orchestrator.main(
                [
                    "--state-dir",
                    str(self.directory),
                    "--resource-limits",
                    str(self.policy),
                    *arguments,
                ]
            )
        self.assertEqual(actual, code, errors.getvalue() or output.getvalue())
        return json.loads(output.getvalue() if actual in (0, 1) else errors.getvalue())

    def write_report(self, report=None):
        path = self.root / "report.json"
        path.write_text(json.dumps(report or fixture_report()))
        return str(path)

    def write_review(self, **changes):
        review = {
            "reviewer": "010",
            "status": "approved",
            "evidence": ["Independently inspected code and passed tests"],
        }
        review.update(changes)
        path = self.root / "review.json"
        path.write_text(json.dumps(review))
        return str(path)

    def import_report(self, report=None, **extra):
        value = report or fixture_report()
        return self.invoke(
            "record-report",
            "--task-id",
            "A" + value["agent_id"],
            "--report",
            self.write_report(value),
            "--import",
            **extra,
        )

    def test_initialization_is_registration_not_execution(self):
        result = self.invoke("status")
        self.assertEqual(result["registered_assignments"], 4)
        self.assertEqual(result["reported_executions"], 0)
        self.assertEqual(result["reported_independent_agent_executions"], 0)
        self.assertEqual(result["accepted_assignments"], 0)

    def test_global_options_before_and_after_subcommand(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = orchestrator.main(
                [
                    "--state-dir",
                    str(self.directory),
                    "--resource-limits",
                    str(self.policy),
                    "status",
                    "--campaign-id",
                    "test",
                ]
            )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["campaign_id"], "test")

    def test_lifecycle_persists_and_rejects_invalid_transitions(self):
        self.assertEqual(self.invoke("start")["status"], "running")
        self.assertEqual(self.invoke("pause")["status"], "paused")
        original = self.store.path.read_bytes()
        self.invoke("start", code=2)
        self.assertEqual(original, self.store.path.read_bytes())
        self.assertEqual(self.invoke("resume")["status"], "running")
        self.assertEqual(self.invoke("terminate")["status"], "terminated")
        self.invoke("resume", code=2)
        self.assertEqual(len(self.store.read()["events"]), 5)

    def test_campaign_mismatch_does_not_mutate(self):
        original = self.store.path.read_bytes()
        self.invoke("start", "--campaign-id", "wrong", code=2)
        self.assertEqual(original, self.store.path.read_bytes())

    def test_import_records_unknown_start_and_awaits_independent_review(self):
        result = self.import_report()
        self.assertEqual(result["status"], "awaiting_review")
        task = self.store.read()["tasks"]["A001"]
        self.assertIsNone(task["attempts"][0]["started_at"])
        self.assertIsNone(task["attempts"][0]["allocated_at"])
        self.assertIn("imported_at", task["attempts"][0])
        result = self.invoke("status")
        self.assertEqual(result["reported_independent_agent_executions"], 1)
        self.assertEqual(result["accepted_assignments"], 0)

    def test_completed_without_evidence_preserves_state(self):
        report = fixture_report()
        report["completion_evidence"] = []
        original = self.store.path.read_bytes()
        self.import_report(report, code=2)
        self.assertEqual(original, self.store.path.read_bytes())

    def test_report_requires_all_fields_matching_identity_and_explicit_import(self):
        path = self.write_report()
        original = self.store.path.read_bytes()
        self.invoke("record-report", "--task-id", "A001", "--report", path, code=2)
        self.invoke("record-report", "--task-id", "A002", "--report", path, "--import", code=2)
        report = fixture_report()
        del report["limitations"]
        self.import_report(report, code=2)
        self.assertEqual(original, self.store.path.read_bytes())

    def test_self_review_is_rejected_including_identity_aliases(self):
        self.import_report()
        original = self.store.path.read_bytes()
        for reviewer in ("001", "A001", "1", "a001", " a0001 "):
            self.invoke(
                "record-report",
                "--task-id",
                "A001",
                "--review-file",
                self.write_review(reviewer=reviewer),
                code=2,
            )
        self.assertEqual(original, self.store.path.read_bytes())

    def test_approval_requires_tests_or_explicit_alternative_verification(self):
        report = fixture_report()
        report.update(tests_executed=[], test_results=[])
        self.import_report(report)
        self.invoke(
            "record-report", "--task-id", "A001", "--review-file", self.write_review(), code=2
        )
        result = self.invoke(
            "record-report",
            "--task-id",
            "A001",
            "--review-file",
            self.write_review(
                tests_not_applicable="Research-only assignment",
                verification_evidence=["Checked citations and derivation"],
            ),
        )
        self.assertEqual(result["status"], "completed")
        self.assertTrue(self.invoke("audit")["ok"])

    def test_reported_failing_test_blocks_promotion(self):
        report = fixture_report()
        report["test_results"][0]["exit_code"] = 1
        self.import_report(report)
        self.invoke(
            "record-report", "--task-id", "A001", "--review-file", self.write_review(), code=2
        )
        self.assertEqual(self.store.read()["tasks"]["A001"]["status"], "awaiting_review")

    def test_independent_approval_is_immutable_and_report_bound(self):
        self.import_report()
        result = self.invoke(
            "record-report", "--task-id", "A001", "--review-file", self.write_review()
        )
        self.assertEqual(result["status"], "completed")
        task = self.store.read()["tasks"]["A001"]
        self.assertEqual(task["review"]["report_sha256"], orchestrator.digest(task["report"]))
        self.assertEqual(self.invoke("status")["accepted_assignments"], 1)
        original = self.store.path.read_bytes()
        self.import_report(code=2)
        self.assertEqual(original, self.store.path.read_bytes())

    def test_rejected_attempt_and_retry_keep_full_history(self):
        self.import_report()
        self.invoke(
            "record-report",
            "--task-id",
            "A001",
            "--review-file",
            self.write_review(status="rejected"),
        )
        previous_report = self.store.read()["tasks"]["A001"]["reports"][0]
        report = fixture_report()
        report["objective"] = "Fix observed defect"
        self.import_report(report)
        task = self.store.read()["tasks"]["A001"]
        self.assertEqual(len(task["attempts"]), 2)
        self.assertEqual(task["attempts"][0]["status"], "rejected")
        self.assertEqual(task["reports"][0], previous_report)
        self.assertEqual(len(task["attempts"][0]["reviews"]), 1)

    def test_later_wave_report_can_be_preserved_but_not_promoted(self):
        self.import_report(fixture_report("004"))
        original = self.store.path.read_bytes()
        self.invoke(
            "record-report", "--task-id", "A004", "--review-file", self.write_review(), code=2
        )
        self.assertEqual(original, self.store.path.read_bytes())

    def test_partial_report_never_promotes(self):
        self.import_report(fixture_report(status="partial"))
        self.invoke(
            "record-report", "--task-id", "A001", "--review-file", self.write_review(), code=2
        )
        self.assertEqual(self.store.read()["tasks"]["A001"]["status"], "partial")

    def test_bad_registry_graph_is_rejected_without_creation(self):
        registry = fixture_registry()
        registry["tasks"][0]["dependencies"] = ["A002"]
        registry["tasks"][1]["dependencies"] = ["A001"]
        with self.assertRaisesRegex(StateError, "cycle"):
            orchestrator.registry_tasks(registry)
        registry["tasks"][1]["dependencies"] = ["missing"]
        with self.assertRaisesRegex(StateError, "Unknown dependency"):
            orchestrator.registry_tasks(registry)

    def test_audit_detects_forged_completion(self):
        self.store.transaction(lambda state: state["tasks"]["A001"].update(status="completed"))
        result = self.invoke("audit", code=1)
        self.assertFalse(result["ok"])
        self.assertTrue(any("independently verified" in issue for issue in result["issues"]))

    def test_next_rejects_completed_prerequisite_with_invalid_core_evidence(self):
        self.import_report()
        self.invoke("record-report", "--task-id", "A001", "--review-file", self.write_review())
        self.invoke("start")
        self.store.transaction(
            lambda state: state["tasks"]["A001"]["report"].update(completion_evidence=[])
        )
        original = self.store.path.read_bytes()
        result = self.invoke("next", code=2)
        self.assertIn("accepted evidence", result["error"])
        self.assertEqual(original, self.store.path.read_bytes())

    def test_default_attempt_limit_is_pinned_policy_two_and_flags_cannot_enlarge_it(self):
        self.invoke("start")
        for _ in range(2):
            self.invoke("next", "--claim", "--task-id", "A001")
            self.invoke(
                "record-report",
                "--task-id",
                "A001",
                "--report",
                self.write_report(fixture_report(status="partial")),
            )
        original = self.store.path.read_bytes()
        self.invoke("next", "--claim", "--task-id", "A001", code=2)
        self.invoke("next", "--claim", "--task-id", "A001", "--max-attempts", "3", code=2)
        self.invoke("next", "--max-parallel", "4", code=2)
        self.assertEqual(original, self.store.path.read_bytes())
        self.assertEqual(self.invoke("status")["resource_policy"]["max_attempts_per_task"], 2)

    def test_legacy_state_adopts_policy_without_claiming_historical_usage(self):
        def legacy(state):
            for field in (
                "resource_policy",
                "resource_policy_sha256",
                "resource_accounting_coverage",
                "local_execution_budget",
            ):
                state.pop(field, None)

        self.store.transaction(legacy)
        self.invoke("start")
        state = self.store.read()
        self.assertEqual(state["resource_policy"]["max_attempts_per_task"], 2)
        self.assertIn("unmeasured", state["resource_accounting_coverage"])
        self.assertEqual(state["local_execution_budget"]["spent"]["compute_seconds"], 0)

    def test_audit_reports_corrupt_persistent_counters_without_hiding_issue_in_summary(self):
        self.store.transaction(
            lambda state: state["local_execution_budget"]["spent"].update(compute_seconds=100)
        )
        result = self.invoke("audit", code=1)
        self.assertTrue(any("settlement history" in item for item in result["issues"]))

    def test_audit_detects_modified_preserved_report(self):
        self.import_report()
        self.store.transaction(
            lambda state: state["tasks"]["A001"]["reports"][0]["report"].update(
                objective="Tampered old report"
            )
        )
        result = self.invoke("audit", code=1)
        self.assertTrue(any("checksum mismatch" in issue for issue in result["issues"]))

    @unittest.skipUnless(
        importlib.util.find_spec("scheduler"), "Scheduler integration not installed"
    )
    def test_retry_limit_and_conflicting_scope_block_new_allocations(self):
        self.store.transaction(lambda state: state["tasks"]["A002"].update(scope=["component1/**"]))
        self.invoke("start")
        self.invoke("next", "--claim", "--task-id", "A001", "--max-attempts", "1")
        self.invoke("start", "--task-id", "A002", "--execution-kind", "independent_agent", code=2)
        self.invoke(
            "record-report",
            "--task-id",
            "A001",
            "--report",
            self.write_report(fixture_report(status="partial")),
        )
        original = self.store.path.read_bytes()
        self.invoke("next", "--claim", "--task-id", "A001", "--max-attempts", "1", code=2)
        self.assertEqual(original, self.store.path.read_bytes())
        self.invoke("next", "--claim", "--task-id", "A001", "--max-attempts", "2")
        self.assertEqual(len(self.store.read()["tasks"]["A001"]["attempts"]), 2)

    @unittest.skipUnless(
        importlib.util.find_spec("scheduler"), "Scheduler integration not installed"
    )
    def test_claim_reserves_tasks_without_counting_executed_agents(self):
        self.invoke("start")
        original = self.store.path.read_bytes()
        self.assertEqual(len(self.invoke("next")["assignments"]), 3)
        self.assertEqual(original, self.store.path.read_bytes())
        result = self.invoke("next", "--claim", "--max-parallel", "2")
        self.assertEqual(len(result["assignments"]), 2)
        self.assertEqual(self.invoke("status")["task_counts"]["running"], 2)
        self.assertEqual(self.invoke("status")["reported_executions"], 0)
        self.assertEqual(self.invoke("next", "--max-parallel", "2")["assignments"], [])
        self.invoke("pause")
        self.invoke("next", "--claim", code=2)

    @unittest.skipUnless(
        importlib.util.find_spec("scheduler"), "Scheduler integration not installed"
    )
    def test_targeted_start_checks_wave_conflicts_and_attests_execution(self):
        self.invoke("start")
        self.invoke("start", "--task-id", "A004", "--execution-kind", "independent_agent", code=2)
        self.invoke(
            "start",
            "--task-id",
            "A003",
            "--execution-kind",
            "independent_agent",
            "--max-parallel",
            "1",
        )
        self.invoke(
            "start",
            "--task-id",
            "A002",
            "--execution-kind",
            "independent_agent",
            "--max-parallel",
            "1",
            code=2,
        )
        self.invoke("start", "--task-id", "A003", "--execution-kind", "independent_agent", code=2)
        task = self.store.read()["tasks"]["A003"]
        self.assertTrue(task["attempts"][0]["execution_started"])
        self.assertEqual(self.invoke("status")["reported_executions"], 0)
        self.invoke("terminate")
        task = self.store.read()["tasks"]["A003"]
        self.assertEqual(task["status"], "blocked")
        self.assertEqual(task["attempts"][0]["status"], "interrupted")


if __name__ == "__main__":
    unittest.main()
