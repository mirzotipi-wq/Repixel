"""Independent behavioral probes for bounded reads, review gates and recovery.

Subprocess watchdogs bound regressions that could otherwise hang the test run.
Every filesystem fixture is a fresh owned child of this worktree's runs folder.
"""

import os
from pathlib import Path
import select
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents/orchestration"))
sys.path.insert(0, str(ROOT / "scripts"))

from budget_manager import BudgetExceeded, BudgetManager  # noqa: E402
from context_builder import ContextError, build_context  # noqa: E402
import orchestrator  # noqa: E402
from scheduler import independently_approved, ready_tasks  # noqa: E402
from state_store import MAX_JSON_BYTES, StateError, StateStore, load_json  # noqa: E402
from validate_repository import check_workflows  # noqa: E402
from validate_scope import inspect as inspect_scope  # noqa: E402
from wave_manager import build_handoff, write_handoff  # noqa: E402


def assignment(number=1, *, completed=False, research_bytes=0):
    identity = f"{number:03d}"
    value = {
        "id": "A" + identity,
        "agent_id": identity,
        "wave": (number - 1) // 10 + 1,
        "title": "Adversarial fixture",
        "scope": [f"component-{identity}"],
        "dependencies": [],
        "status": "completed" if completed else "pending",
        "attempts": [],
    }
    if completed:
        report = {field: [] for field in orchestrator.REPORT_FIELDS}
        report.update(
            agent_id=identity,
            specialization="Fixture author",
            objective="Exercise a synthetic campaign boundary.",
            initial_repository_state="Isolated synthetic test fixture",
            research_conducted=["x" * research_bytes] if research_bytes else [],
            commands_executed=["synthetic fixture command"],
            tests_executed=["synthetic fixture command"],
            test_results=[{"exit_code": 0}],
            completion_evidence=["Synthetic evidence for unit testing only"],
            status="completed",
            execution_kind="independent_agent",
        )
        value.update(
            report=report,
            review={
                "status": "approved",
                "reviewer": "fixture-reviewer",
                "evidence": ["Synthetic review for unit testing only"],
                "report_sha256": orchestrator.digest(report),
            },
        )
    return value


def campaign(tasks):
    return {
        "schema_version": 1,
        "campaign_id": "a005-synthetic-fixture",
        "status": "running",
        "tasks": {item["id"]: item for item in tasks},
        "events": [],
    }


class OwnedFixture(unittest.TestCase):
    def setUp(self):
        fixtures = ROOT / ".agents/runs/adversarial-fixtures"
        fixtures.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="case-", dir=fixtures)
        self.root = Path(temporary.name)
        self.assertEqual(self.root.resolve().parent, fixtures.resolve())
        self.addCleanup(temporary.cleanup)

    def child(self, code, *arguments):
        return [
            sys.executable,
            "-S",
            "-c",
            "import sys; sys.path.insert(0, sys.argv[1]);\n" + code,
            str(ROOT / ".agents/orchestration"),
            *map(str, arguments),
        ]


class StateReadAndRecoveryTests(OwnedFixture):
    def assert_bounded_rejection(self, operation, path):
        code = (
            "from state_store import StateError, StateStore, load_json\n"
            "try:\n"
            f"    {operation}\n"
            "except StateError as error:\n"
            "    print('rejected:', error)\n"
            "else:\n"
            "    raise SystemExit('unsafe document accepted')\n"
        )
        try:
            result = subprocess.run(
                self.child(code, path), capture_output=True, text=True, timeout=3, check=False
            )
        except subprocess.TimeoutExpired:
            self.fail("JSON reader blocked; child killed by the three-second watchdog")
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertIn("rejected:", result.stdout)

    def test_fifo_json_is_rejected_before_open_can_wait_for_a_writer(self):
        path = self.root / "document.json"
        os.mkfifo(path)
        inode = path.stat().st_ino
        self.assert_bounded_rejection("load_json(sys.argv[2])", path)
        self.assertTrue(stat.S_ISFIFO(path.stat().st_mode))
        self.assertEqual(path.stat().st_ino, inode)

    def test_authoritative_fifo_is_preserved_and_rejected_without_hanging(self):
        path = self.root / "project_state.json"
        os.mkfifo(path)
        self.assert_bounded_rejection("StateStore(sys.argv[2]).read()", self.root)
        self.assertTrue(stat.S_ISFIFO(path.stat().st_mode))

    def test_final_symlink_is_rejected_but_regular_json_still_reads(self):
        path = self.root / "regular.json"
        path.write_text('{"value": "fixture"}', encoding="utf-8")
        link = self.root / "alias.json"
        link.symlink_to(path)
        self.assertEqual(load_json(path), {"value": "fixture"})
        with self.assertRaises(StateError):
            load_json(link)
        self.assertEqual(load_json(path), {"value": "fixture"})

    def test_invalid_size_limits_cannot_disable_the_read_bound(self):
        path = self.root / "regular.json"
        path.write_text("{}", encoding="utf-8")
        for limit in (-2, -1, 0, True, 1.5, float("inf")):
            with self.subTest(limit=limit), self.assertRaisesRegex(StateError, "positive integer"):
                load_json(path, max_bytes=limit)

    def test_killed_lock_owner_releases_flock_without_unlinking_lock(self):
        store = StateStore(self.root)
        store.initialize(campaign([assignment()]))
        child = subprocess.Popen(
            self.child(
                "import signal\n"
                "from state_store import StateStore\n"
                "with StateStore(sys.argv[2])._locked():\n"
                "    print('locked', flush=True)\n"
                "    signal.pause()\n",
                self.root,
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            ready, _, _ = select.select([child.stdout], [], [], 3)
            self.assertTrue(ready, "Child did not acquire the lock before its deadline")
            self.assertEqual(child.stdout.readline().strip(), "locked")
            inode = store.lock_path.stat().st_ino
            with self.assertRaisesRegex(StateError, "Timed out"):
                StateStore(self.root, lock_timeout=0.02).read()
            child.kill()
            child.communicate(timeout=2)
            recovered = StateStore(self.root, lock_timeout=0.5).read()
            self.assertEqual(recovered["campaign_id"], "a005-synthetic-fixture")
            self.assertEqual(store.lock_path.stat().st_ino, inode)
        finally:
            if child.poll() is None:
                child.kill()
            child.communicate(timeout=2)


class CampaignSizeTests(OwnedFixture):
    def test_handoff_reads_a_valid_100_report_snapshot_above_four_mib(self):
        tasks = [assignment(n, completed=True, research_bytes=48 * 1024) for n in range(1, 101)]
        registry = {"tasks": tasks}
        store = StateStore(self.root / ".agents/state")
        store.initialize(campaign(tasks))
        self.assertGreater(store.path.stat().st_size, 4 * 1024 * 1024)
        self.assertLess(store.path.stat().st_size, MAX_JSON_BYTES)
        original = store.path.read_bytes()
        self.assertEqual(len(store.read()["tasks"]), 100)
        result = write_handoff(self.root, 1, registry=registry)
        self.assertTrue(result["handoff"]["ready_for_completion"])
        self.assertEqual(len(result["handoff"]["tasks"]), 10)
        self.assertEqual(store.path.read_bytes(), original)
        with self.assertRaises(ContextError):
            build_context(self.root, assignment(11), files=[], max_bytes=2048, max_tokens=512)

    def test_handoff_rejects_state_above_the_authoritative_size_ceiling(self):
        state = self.root / ".agents/state/project_state.json"
        state.parent.mkdir(parents=True)
        with state.open("wb") as target:
            target.truncate(MAX_JSON_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            build_handoff(self.root, 1, registry={"tasks": [assignment()]})


class ReviewBoundaryTests(unittest.TestCase):
    def test_author_aliases_cannot_release_dependencies_or_a_later_wave(self):
        for alias in ("001", "A001", "1", "A1", "0001", " a0001 ", "a001"):
            for successor in (assignment(2), assignment(11)):
                first = assignment(completed=True)
                first["review"]["reviewer"] = alias
                successor["dependencies"] = ["A001"]
                with self.subTest(alias=alias, wave=successor["wave"]):
                    self.assertEqual(ready_tasks([first, successor]), [])

    def test_structural_scheduler_review_is_not_proof_of_report_acceptance(self):
        # This is an explicit contract boundary, not a claim that evidence is authenticated.
        first = assignment(completed=True)
        del first["report"]
        self.assertTrue(independently_approved(first))
        self.assertFalse(orchestrator.accepted(first))

    def test_reviewer_evidence_requires_nonempty_strings(self):
        for evidence in (None, "claimed", [], [" "], [{"claim": "passed"}], [True]):
            first = assignment(completed=True)
            first["review"]["evidence"] = evidence
            following = assignment(2)
            following["dependencies"] = ["A001"]
            with self.subTest(evidence=evidence):
                self.assertEqual(ready_tasks([first, following]), [])


class BudgetBoundaryTests(unittest.TestCase):
    def test_invalid_settlement_cannot_erase_a_reservation_or_partially_charge(self):
        manager = BudgetManager({"max_campaign_tokens": 2, "max_campaign_api_cost_usd": 1})
        reservation = manager.reserve("A001", tokens=2, api_cost_usd=1)
        before = manager.snapshot()
        with self.assertRaises(ValueError):
            manager.settle(reservation, actual_tokens=1, actual_api_cost_usd="NaN")
        after = manager.snapshot()
        for field in ("spent", "reserved", "active_reservations", "attempts_reserved"):
            self.assertEqual(before[field], after[field])
        with self.assertRaises(BudgetExceeded):
            manager.reserve("A002", tokens=1)
        manager.settle(reservation, actual_tokens=1, actual_api_cost_usd=1)
        self.assertEqual(manager.snapshot()["spent"]["tokens"], 1)


class ActualGitScopeTests(OwnedFixture):
    def test_rename_into_allowed_scope_still_exposes_outside_deletion(self):
        def git(*arguments):
            return subprocess.run(
                ["git", *arguments],
                cwd=self.root,
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            ).stdout.strip()

        git("init", "--quiet")
        git("config", "user.name", "A005 fixture")
        git("config", "user.email", "a005-fixture@example.invalid")
        (self.root / "outside.txt").write_text("fixture content", encoding="utf-8")
        (self.root / "allowed").mkdir()
        registry = self.root / "registry.json"
        registry.write_text('{"tasks":[{"id":"A005","scope":["allowed/**"]}]}', encoding="utf-8")
        git("add", "outside.txt", "registry.json")
        git("commit", "--quiet", "-m", "fixture base")
        base = git("rev-parse", "HEAD")
        git("mv", "outside.txt", "allowed/renamed.txt")
        git("commit", "--quiet", "-m", "fixture rename")
        result = inspect_scope(self.root, "A005", base, "HEAD", registry)
        self.assertFalse(result["passed"])
        self.assertEqual(result["scope_violations"], ["outside.txt"])
        self.assertEqual(result["changed_files"], ["allowed/renamed.txt", "outside.txt"])


class WorkflowPolicyTests(OwnedFixture):
    def check(self, jobs, *, concurrency="  group: fixture\n  cancel-in-progress: true\n"):
        path = self.root / ".github/workflows/test.yml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "name: Fixture\non: [push]\nconcurrency:\n" + concurrency + "jobs:\n" + jobs,
            encoding="utf-8",
        )
        return check_workflows(self.root)

    def test_sibling_timeout_cannot_bound_another_job(self):
        errors = self.check(
            "  bounded:\n    runs-on: ubuntu-24.04\n    timeout-minutes: 5\n"
            "  unbounded:\n    runs-on: ubuntu-24.04\n"
            "    steps:\n      - run: echo fixture\n"
        )
        self.assertTrue(errors)
        self.assertTrue(any("unbounded" in error for error in errors))

    def test_step_timeout_and_script_text_cannot_supply_job_policy(self):
        for body in (
            "    runs-on: ubuntu-24.04\n    steps:\n"
            "      - run: echo fixture\n        timeout-minutes: 5\n",
            "    steps:\n      - run: |\n"
            "          runs-on: ubuntu-24.04\n          timeout-minutes: 5\n",
        ):
            with self.subTest(body=body):
                self.assertTrue(self.check("  job:\n" + body))

    def test_unsupported_or_ambiguous_job_policies_fail_closed(self):
        good = "  job:\n    runs-on: ubuntu-24.04\n    timeout-minutes: 5\n"
        cases = [
            good.replace("timeout-minutes: 5", "timeout-minutes: 0"),
            good.replace("timeout-minutes: 5", "timeout-minutes: 5.5"),
            good + "    timeout-minutes: 0\n",
            good + "  job:\n    runs-on: ubuntu-24.04\n",
            good + "  alias: *job\n",
            good + "    <<: *job\n",
            good.replace("runs-on: ubuntu-24.04", "runs-on: [ubuntu-24.04]"),
            good.replace("runs-on: ubuntu-24.04", "runs-on: ${{ matrix.runner }}"),
        ]
        for body in cases:
            with self.subTest(body=body):
                self.assertTrue(self.check(body))

    def test_comment_cannot_claim_concurrency_cancellation(self):
        self.assertTrue(
            self.check(
                "  job:\n    runs-on: ubuntu-24.04\n    timeout-minutes: 5\n",
                concurrency="  group: fixture\n  # cancel-in-progress: true\n",
            )
        )

    def test_literal_policy_with_comments_and_block_scripts_passes(self):
        self.assertEqual(
            self.check(
                "  first:\n    runs-on: 'ubuntu-24.04' # literal runner\n"
                "    timeout-minutes: 5 # job bound\n    steps:\n"
                "      - run: |\n          timeout-minutes: 0\n"
                "  second:\n    runs-on: ubuntu-24.04\n    timeout-minutes: 10\n"
            ),
            [],
        )
        result = subprocess.run(
            [
                sys.executable,
                "-S",
                str(ROOT / "scripts/validate_repository.py"),
                "workflows",
                "--root",
                str(self.root),
            ],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout or result.stderr)

    def test_checked_in_workflows_satisfy_the_literal_subset(self):
        self.assertEqual(check_workflows(ROOT), [])


if __name__ == "__main__":
    unittest.main()
