"""Adversarial context boundaries and evidence-based wave transition prerequisites."""

import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents/orchestration"))
from context_builder import ContextError, build_context  # noqa: E402
from wave_manager import (  # noqa: E402
    REPORT_FIELDS,
    WaveBlocked,
    build_handoff,
    require_wave_complete,
    write_handoff,
)  # noqa: E402


def task(number=1, wave=1):
    aid = f"{number:03d}"
    return {
        "id": f"A{aid}",
        "agent_id": aid,
        "wave": wave,
        "title": "Fixture assignment",
        "objective": "Exercise evidence boundaries.",
        "scope": ["sample.txt"],
        "acceptance_criteria": ["Fixture result is recorded."],
        "dependencies": [],
        "status": "pending",
        "attempts": 0,
    }


def completed_state():
    entry = task()
    entry.update(
        status="completed",
        attempts=[],
        report={
            "agent_id": "001",
            "status": "completed",
            "execution_kind": "independent_agent",
            "completion_evidence": ["test fixture result"],
            "tests_executed": ["fixture command"],
            "test_results": ["fixture passed"],
        },
        review={"status": "approved", "reviewer": "002", "evidence": ["review fixture"]},
    )
    full_report = {field: [] for field in REPORT_FIELDS}
    full_report.update(
        specialization="Fixture engineer",
        objective="Fixture objective",
        initial_repository_state="Temporary test repository",
    )
    full_report.update(entry["report"])
    entry["report"] = full_report
    return {"campaign_id": "test-only-fixture", "revision": 4, "tasks": {"A001": entry}}


class TemporaryRepository(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        self.registry = {"tasks": [task(), task(11, 2)]}

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path


class ContextTests(TemporaryRepository):
    def test_whole_package_obeys_byte_and_estimated_token_limits(self):
        self.write("sample.txt", "🧪é" * 5000)
        context = build_context(
            self.root, task(), files=["sample.txt"], max_bytes=1600, max_tokens=250
        )
        actual = len(
            json.dumps(context, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode(
                "utf-8"
            )
        )
        self.assertLessEqual(actual, 1000)
        self.assertEqual(context["budget"]["serialized_bytes"], actual)
        self.assertLessEqual(context["budget"]["estimated_tokens"], 250)
        self.assertTrue(context["files"][0]["truncated"])
        snippet = context["files"][0]
        self.assertEqual(snippet["sha256"], hashlib.sha256(snippet["content"].encode()).hexdigest())

    def test_utf8_boundary_and_per_file_limit(self):
        self.write("sample.txt", "🧪" * 100)
        context = build_context(self.root, task(), max_file_bytes=17)
        self.assertEqual(context["files"][0]["content"], "🧪" * 4)
        self.assertIsNone(context["files"][0]["source_sha256"])
        self.assertTrue(context["files"][0]["truncated"])

    def test_absolute_traversal_and_ambiguous_paths_are_rejected(self):
        for name in [
            "/etc/passwd",
            "../secret.txt",
            "x/../../secret.txt",
            "x\\..\\secret",
            ".",
            "",
        ]:
            with self.subTest(name=name), self.assertRaises(ContextError):
                build_context(self.root, task(), files=[name])

    def test_escaping_file_and_directory_symlinks_are_rejected(self):
        outside = Path(self.tmp.name) / "secret.txt"
        outside.write_text("outside")
        (self.root / "escape").symlink_to(outside)
        (self.root / "escape_dir").symlink_to(outside.parent, target_is_directory=True)
        for name in ["escape", "escape_dir/secret.txt"]:
            with self.subTest(name=name), self.assertRaises(ContextError):
                build_context(self.root, task(), files=[name])

    def test_internal_symlink_remains_confined(self):
        self.write("sample.txt", "safe")
        (self.root / "alias").symlink_to(self.root / "sample.txt")
        context = build_context(self.root, task(), files=["alias"])
        self.assertEqual(context["files"][0]["content"], "safe")

    def test_fifo_and_binary_are_rejected_without_blocking(self):
        os.mkfifo(self.root / "fifo")
        (self.root / "binary").write_bytes(b"abc\x00xyz")
        (self.root / "invalid").write_bytes(b"abc\xffxyz")
        for name in ["fifo", "binary", "invalid"]:
            with self.subTest(name=name), self.assertRaises(ContextError):
                build_context(self.root, task(), files=[name])

    def test_unsafe_sources_still_fail_after_budget_is_used(self):
        self.write("sample.txt", "x" * 10000)
        outside = Path(self.tmp.name) / "secret"
        outside.write_text("not allowed")
        (self.root / "escape").symlink_to(outside)
        with self.assertRaises(ContextError):
            build_context(self.root, task(), files=["sample.txt", "escape"], max_bytes=1100)

    def test_default_scope_is_focused_and_duplicate_files_are_not_repeated(self):
        self.write("sample.txt", "scope only")
        self.write("folder/other.txt", "not automatically read")
        definition = task()
        definition["scope"] += ["sample.txt", "folder", "folder/*.txt"]
        context = build_context(self.root, definition)
        self.assertEqual([entry["path"] for entry in context["files"]], ["sample.txt"])

    def test_missing_invalid_and_metadata_only_budgets_fail(self):
        for value in [0, -1, True, 1.5]:
            with self.subTest(value=value), self.assertRaises(ContextError):
                build_context(self.root, task(), max_tokens=value)
        with self.assertRaises(ContextError):
            build_context(self.root, task(), max_bytes=20)
        with self.assertRaises(ContextError):
            build_context(self.root, task(), files=["missing.txt"])

    def test_previous_wave_handoff_is_required_and_verified(self):
        with self.assertRaises(ContextError):
            build_context(self.root, task(11, 2), files=[])
        result = write_handoff(self.root, 1, state=completed_state(), registry=self.registry)
        context = build_context(self.root, task(11, 2), files=[])
        raw = (self.root / result["json_path"]).read_bytes()
        self.assertEqual(context["prior_handoff"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertFalse(context["prior_handoff"]["truncated"])

    def test_blocked_wrong_wave_and_oversized_handoffs_are_rejected(self):
        name = ".agents/reports/handoffs/wave_01.json"
        for content in [
            {"wave": 1, "ready_for_completion": False},
            {"wave": 3, "ready_for_completion": True},
            {"wave": 1, "ready_for_completion": "true"},
            {
                "wave": 1,
                "ready_for_completion": True,
                "status": "blocked",
                "blockers": ["unresolved"],
            },
        ]:
            self.write(name, json.dumps(content))
            with self.subTest(content=content), self.assertRaises(ContextError):
                build_context(self.root, task(11, 2), files=[])
        self.write(
            name,
            json.dumps(
                {
                    "wave": 1,
                    "ready_for_completion": True,
                    "status": "ready_for_review",
                    "blockers": [],
                    "text": "x" * 5000,
                }
            ),
        )
        with self.assertRaises(ContextError):
            build_context(self.root, task(11, 2), files=[], max_bytes=1500)
        with self.assertRaises(ContextError):
            build_context(self.root, task(11, 2), files=[], max_handoff_bytes=100)


class WaveTests(TemporaryRepository):
    def test_ready_handoff_is_read_only_and_carries_actual_evidence(self):
        state = completed_state()
        before = copy.deepcopy(state)
        result = require_wave_complete(self.root, 1, state=state, registry=self.registry)
        self.assertTrue(result["ready_for_completion"])
        self.assertEqual(result["status"], "ready_for_review")
        self.assertEqual(result["build_and_test_status"][0]["test_results"], ["fixture passed"])
        self.assertEqual(result["prioritized_next_assignments"][0]["id"], "A011")
        self.assertTrue(result["next_wave_plan_requires_review"])
        self.assertEqual(state, before)

    def test_report_alone_cannot_complete_pending_task(self):
        state = completed_state()
        state["tasks"]["A001"]["status"] = "pending"
        with self.assertRaises(WaveBlocked):
            require_wave_complete(self.root, 1, state=state, registry=self.registry)

    def test_missing_or_self_review_never_approves(self):
        for reviewer in ["", "001", "A001", " a001 ", "1", "A1", "0001"]:
            state = completed_state()
            state["tasks"]["A001"]["review"]["reviewer"] = reviewer
            with self.subTest(reviewer=reviewer), self.assertRaises(WaveBlocked):
                require_wave_complete(self.root, 1, state=state, registry=self.registry)
        state = completed_state()
        state["tasks"]["A001"]["review"]["evidence"] = []
        self.assertFalse(build_handoff(self.root, 1, state, self.registry)["ready_for_completion"])

    def test_invalid_report_identity_status_evidence_and_execution_are_blocked(self):
        for field, value in [
            ("agent_id", "099"),
            ("status", "partial"),
            ("completion_evidence", []),
            ("execution_kind", "planned"),
        ]:
            state = completed_state()
            state["tasks"]["A001"]["report"][field] = value
            with self.subTest(field=field), self.assertRaises(WaveBlocked):
                require_wave_complete(self.root, 1, state=state, registry=self.registry)

    def test_equivalent_report_identity_matches_core_acceptance(self):
        for identity in ["001", "A001", " a0001 ", "1"]:
            state = completed_state()
            state["tasks"]["A001"]["report"]["agent_id"] = identity
            with self.subTest(identity=identity):
                result = require_wave_complete(self.root, 1, state=state, registry=self.registry)
                self.assertTrue(result["ready_for_completion"])

    def test_missing_required_report_field_blocks_readiness(self):
        state = completed_state()
        state["tasks"]["A001"]["report"].pop("initial_repository_state")
        self.assertFalse(build_handoff(self.root, 1, state, self.registry)["ready_for_completion"])

    def test_stale_review_snapshot_blocks_readiness(self):
        state = completed_state()
        state["tasks"]["A001"]["review"]["report_sha256"] = "0" * 64
        self.assertFalse(build_handoff(self.root, 1, state, self.registry)["ready_for_completion"])

    def test_failed_tests_and_missing_test_evidence_block(self):
        for results in [[], None, [{"exit_code": 1, "status": "failed"}]]:
            state = completed_state()
            state["tasks"]["A001"]["report"]["test_results"] = results
            self.assertFalse(
                build_handoff(self.root, 1, state, self.registry)["ready_for_completion"]
            )
        state = completed_state()
        state["tasks"]["A001"]["review"]["tests_passed"] = False
        self.assertFalse(build_handoff(self.root, 1, state, self.registry)["ready_for_completion"])

    def test_explicit_independent_alternative_verification_is_allowed(self):
        state = completed_state()
        state["tasks"]["A001"]["report"]["tests_executed"] = []
        state["tasks"]["A001"]["report"]["test_results"] = []
        state["tasks"]["A001"]["review"].update(
            tests_not_applicable="Documentation-only fixture",
            verification_evidence=["Reviewed every changed instruction."],
        )
        self.assertTrue(build_handoff(self.root, 1, state, self.registry)["ready_for_completion"])

    def test_unresolved_items_block_and_resolved_items_remain_nonblocking(self):
        state = completed_state()
        state["unresolved_items"] = [{"status": "open", "detail": "unfixed defect", "wave": 1}]
        self.assertFalse(build_handoff(self.root, 1, state, self.registry)["ready_for_completion"])
        state["unresolved_items"][0]["status"] = "resolved"
        self.assertTrue(build_handoff(self.root, 1, state, self.registry)["ready_for_completion"])
        state["tasks"]["A001"]["report"]["unresolved_defects"] = ["remaining defect"]
        self.assertFalse(build_handoff(self.root, 1, state, self.registry)["ready_for_completion"])

    def test_missing_state_and_reports_produce_truthful_blocked_handoff(self):
        result = build_handoff(self.root, 1, registry=self.registry)
        self.assertFalse(result["ready_for_completion"])
        self.assertEqual(result["tasks"][0]["state_status"], "pending")
        self.assertEqual(result["tasks"][0]["execution_kind"], "unreported")
        self.assertFalse((self.root / ".agents/state/project_state.json").exists())

    def test_embedded_report_snapshot_precedes_mutated_disk_report(self):
        self.write(".agents/reports/agents/001.json", json.dumps({"status": "partial"}))
        result = build_handoff(self.root, 1, completed_state(), self.registry)
        self.assertTrue(result["ready_for_completion"])
        self.assertEqual(result["tasks"][0]["report_source"], "state.tasks.A001.report")

    def test_disk_reports_are_hashed_when_no_embedded_snapshot_exists(self):
        state = completed_state()
        report = state["tasks"]["A001"].pop("report")
        path = self.write(".agents/reports/agents/001.json", json.dumps(report))
        result = build_handoff(self.root, 1, state, self.registry)
        self.assertTrue(result["ready_for_completion"])
        self.assertEqual(
            result["tasks"][0]["report_sha256"], hashlib.sha256(path.read_bytes()).hexdigest()
        )

    def test_writes_json_and_markdown_without_mutating_state(self):
        state = completed_state()
        result = write_handoff(self.root, 1, state, self.registry)
        self.assertEqual(
            json.loads((self.root / result["json_path"]).read_text()), result["handoff"]
        )
        self.assertIn("Readiness only", (self.root / result["markdown_path"]).read_text())
        self.assertFalse(list((self.root / ".agents/reports/handoffs").glob("*.tmp")))
        self.assertEqual(state["revision"], 4)

    def test_output_directory_symlink_is_rejected_before_outside_write(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        (self.root / ".agents").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(OSError):
            write_handoff(self.root, 1, completed_state(), self.registry)
        self.assertEqual(list(outside.iterdir()), [])

    def test_invalid_wave_and_duplicate_ids_fail(self):
        for wave in [0, 11, True]:
            with self.subTest(wave=wave), self.assertRaises(ValueError):
                build_handoff(self.root, wave, {}, self.registry)
        with self.assertRaises(ValueError):
            build_handoff(self.root, 1, {}, {"tasks": [task(), task()]})


class RegistryTests(unittest.TestCase):
    def test_one_hundred_pending_unique_definitions_and_dependency_dag(self):
        registry = json.loads((ROOT / ".agents/config/agent_registry.yaml").read_text())
        tasks = {entry["id"]: entry for entry in registry["tasks"]}
        agents = {entry["id"]: entry for entry in registry["agents"]}
        self.assertEqual(len(registry["tasks"]), 100)
        self.assertEqual(len(registry["agents"]), 100)
        self.assertEqual(set(tasks), {f"A{number:03d}" for number in range(1, 101)})
        self.assertEqual(set(agents), {f"{number:03d}" for number in range(1, 101)})
        for wave in range(1, 11):
            group = [entry for entry in tasks.values() if entry["wave"] == wave]
            self.assertEqual(len(group), 10)
            previous = (
                {f"A{x:03d}" for x in range((wave - 2) * 10 + 1, (wave - 1) * 10 + 1)}
                if wave > 1
                else set()
            )
            for entry in group:
                self.assertEqual(entry["status"], "pending")
                self.assertEqual(entry["attempts"], 0)
                self.assertTrue(previous.issubset(entry["dependencies"]))
                self.assertTrue(entry["scope"])
                self.assertGreaterEqual(len(entry["acceptance_criteria"]), 2)
                self.assertEqual(entry["scope"], agents[entry["agent_id"]]["permitted_scope"])
                self.assertIn(f".agents/reports/agents/{entry['agent_id']}.json", entry["scope"])
        visited, active = set(), set()

        def visit(task_id):
            self.assertNotIn(task_id, active, "Dependency cycle")
            if task_id in visited:
                return
            active.add(task_id)
            for dependency in tasks[task_id]["dependencies"]:
                self.assertIn(dependency, tasks)
                self.assertLessEqual(tasks[dependency]["wave"], tasks[task_id]["wave"])
                visit(dependency)
            active.remove(task_id)
            visited.add(task_id)

        for task_id in tasks:
            visit(task_id)

    def test_conservative_config_and_schema_references(self):
        configs = {
            path.stem: json.loads(path.read_text())
            for path in (ROOT / ".agents/config").glob("*.yaml")
        }
        self.assertIs(configs["system"]["auto_spawn"], False)
        self.assertIs(configs["quality_gates"]["automatic_weakening"], False)
        self.assertEqual(configs["resource_limits"]["max_campaign_api_cost_usd"], 0)
        self.assertEqual(configs["resource_limits"]["max_campaign_gpu_seconds"], 0)
        schemas = {
            path.name: json.loads(path.read_text())
            for path in (ROOT / ".agents/schemas").glob("*.json")
        }
        self.assertEqual(len(schemas), 5)

        def check(value):
            if isinstance(value, dict):
                if "$ref" in value:
                    self.assertIn(value["$ref"], schemas)
                for item in value.values():
                    check(item)
            elif isinstance(value, list):
                for item in value:
                    check(item)

        for schema in schemas.values():
            check(schema)
        self.assertEqual(
            schemas["report.schema.json"]["properties"]["execution_kind"]["enum"],
            ["independent_agent", "sequential_assignment"],
        )


if __name__ == "__main__":
    unittest.main()
