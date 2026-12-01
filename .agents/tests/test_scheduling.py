"""Behavioral gates for dependency, scope, subprocess and budget boundaries."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import signal
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "orchestration"))

from budget_manager import BudgetExceeded, BudgetManager
from conflict_resolver import scopes_conflict
from dependency_graph import validate_dependencies
from dispatcher import run_command
from scheduler import ready_tasks


def task(task_id, *, wave=1, dependencies=(), scope=None, status="pending", approved=False):
    result = {
        "id": task_id,
        "agent_id": task_id.removeprefix("A"),
        "wave": wave,
        "dependencies": list(dependencies),
        "scope": [task_id] if scope is None else scope,
        "status": status,
    }
    if approved:
        result["review"] = {
            "status": "approved",
            "reviewer": "independent-reviewer",
            "evidence": ["tested"],
        }
    return result


class DependencyTests(unittest.TestCase):
    def test_valid_mapping_and_list(self):
        tasks = [task("A001"), task("A002", dependencies=["A001"])]
        self.assertEqual(set(validate_dependencies(tasks)), {"A001", "A002"})
        self.assertEqual(
            validate_dependencies({"A001": {"dependencies": []}})["A001"]["id"], "A001"
        )

    def test_missing_cycle_self_cycle_and_duplicates(self):
        invalid = [
            [task("A001", dependencies=["missing"])],
            [task("A001", dependencies=["A002"]), task("A002", dependencies=["A001"])],
            [task("A001", dependencies=["A001"])],
            [task("A001"), task("A001")],
        ]
        for tasks in invalid:
            with self.subTest(tasks=tasks), self.assertRaises(ValueError):
                validate_dependencies(tasks)

    def test_large_dag_does_not_use_recursive_dfs(self):
        tasks = [
            task(str(index), dependencies=[str(index - 1)] if index else [])
            for index in range(1500)
        ]
        self.assertEqual(len(validate_dependencies(tasks)), 1500)


class ScopeTests(unittest.TestCase):
    def test_paths_globs_and_disjoint_prefixes(self):
        for left, right in [
            ("src", "src/a.py"),
            ("src/**/*.py", "src/x/y.py"),
            ("src/*.py", "src/*.json"),
            (".", "docs/a.md"),
        ]:
            with self.subTest(left=left, right=right):
                self.assertTrue(scopes_conflict(left, right))
                self.assertTrue(scopes_conflict(right, left))
        self.assertFalse(scopes_conflict("src/a.py", "src/a.py.bak"))
        self.assertFalse(scopes_conflict("src/a/**", "src/b/**"))
        self.assertFalse(scopes_conflict("src/**", "docs/**"))
        self.assertFalse(scopes_conflict([], ["**"]))

    def test_bad_paths_rejected_even_after_overlap(self):
        for bad in ["../secret", "src/../secret", "/etc/passwd", "src\\..\\secret", "", "a\x00b"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                scopes_conflict(["**", bad], ["src"])


class SchedulingTests(unittest.TestCase):
    def test_completed_without_review_does_not_release_dependency(self):
        first = task("A001", status="completed")
        following = task("A002", dependencies=["A001"])
        self.assertEqual(ready_tasks([first, following]), [])
        first["review"] = {"status": "approved", "reviewer": "001", "evidence": ["self review"]}
        self.assertEqual(ready_tasks([first, following]), [])
        first["review"]["reviewer"] = "reviewer"
        self.assertEqual([item["id"] for item in ready_tasks([first, following])], ["A002"])

    def test_wave_barrier_cannot_be_skipped(self):
        first = task("A001", status="blocked")
        following = task("A011", wave=2)
        self.assertEqual(ready_tasks([first, following]), [])
        self.assertEqual(ready_tasks([first, following], current_wave=2), [])
        first = task("A001", status="completed", approved=True)
        self.assertEqual([item["id"] for item in ready_tasks([first, following])], ["A011"])

    def test_conflicts_capacity_and_external_locks(self):
        tasks = [
            task("A001", scope=["src/a"], status="running"),
            task("A002", scope=["docs"], status="awaiting_review"),
            task("A003", scope=["src/a/file.py"]),
            task("A004", scope=["docs/readme.md"]),
            task("A005", scope=["src/b"]),
            task("A006", scope=["tests"]),
        ]
        self.assertEqual([item["id"] for item in ready_tasks(tasks)], ["A005"])
        self.assertEqual(
            [item["id"] for item in ready_tasks(tasks, active_scopes=["src/b"])], ["A006"]
        )
        self.assertEqual(ready_tasks(tasks, max_parallel=2), [])

    def test_selected_batch_does_not_overlap_or_mutate_input(self):
        tasks = [
            task("A001", scope=["src/**"]),
            task("A002", scope=["src/a.py"]),
            task("A003", scope=["tests"]),
            task("A004", scope=["docs"]),
        ]
        original = json.dumps(tasks)
        self.assertEqual([item["id"] for item in ready_tasks(tasks)], ["A001", "A003", "A004"])
        self.assertEqual(json.dumps(tasks), original)


class DispatcherTests(unittest.TestCase):
    def run_bounded(self, code, *, timeout=1, limit=1024, args=()):
        # Keep cleanup boundaries explicit: only a fresh child of this fixture
        # directory is recursively removed, never the repository or its parents.
        fixtures = Path(__file__).resolve().parents[1] / "runs" / "test-fixtures"
        fixtures.mkdir(parents=True, exist_ok=True)
        directory = tempfile.TemporaryDirectory(prefix="dispatcher-", dir=fixtures)
        self.assertEqual(Path(directory.name).resolve().parent, fixtures.resolve())
        self.addCleanup(directory.cleanup)
        result = run_command([sys.executable, "-c", code, *args], directory.name, timeout, limit)
        self.assertTrue(
            Path(result["output_path"]).resolve().is_relative_to(Path(directory.name).resolve())
        )
        self.addCleanup(Path(result["output_path"]).unlink, missing_ok=True)
        return result

    def assert_process_stopped(self, pid):
        proc_stat = Path(f"/proc/{pid}/stat")
        deadline = time.monotonic() + 0.2
        while True:
            try:
                state = proc_stat.read_text().split()[2]
            except (FileNotFoundError, ProcessLookupError):
                return
            if state == "Z":
                return  # Orphan zombies require the host's reaper.
            if time.monotonic() >= deadline:
                self.fail(f"descendant {pid} is still running: {state}")
            time.sleep(0.005)

    def test_argument_list_and_actual_exit_status(self):
        result = self.run_bounded(
            "import sys; print(sys.argv[1]); sys.exit(7)", args=("literal; $(echo not-executed)",)
        )
        self.assertEqual(result["exit_code"], 7)
        self.assertEqual(result["output"].strip(), "literal; $(echo not-executed)")
        self.assertFalse(result["timed_out"])
        self.assertGreater(result["elapsed_seconds"], 0)
        with self.assertRaises(ValueError):
            run_command("echo unsafe", ".", 1, 100)

    def test_output_is_drained_but_disk_and_memory_are_bounded(self):
        result = self.run_bounded(
            "import os; os.write(1,b'x'*150000); os.write(2,b'y'*150000)", limit=257
        )
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["output_bytes_seen"], 300000)
        self.assertEqual(result["output_bytes_kept"], 257)
        self.assertEqual(len(result["output"]), 257)
        self.assertEqual(Path(result["output_path"]).stat().st_size, 257)
        self.assertTrue(result["output_truncated"])
        self.assertEqual(
            Path(result["output_path"]).parent, Path(result["cwd"]) / ".agents/runs/logs"
        )

    @unittest.skipUnless(sys.platform == "linux", "Linux process groups")
    def test_timeout_kills_ordinary_descendants(self):
        code = (
            "import os,signal,time; child=os.fork(); "
            "signal.signal(signal.SIGTERM,signal.SIG_IGN); "
            "print('child='+str(child),flush=True) if child else None; time.sleep(30)"
        )
        # Allow interpreter startup and handler installation under integration
        # load before testing escalation; the operation remains strictly bounded.
        result = self.run_bounded(code, timeout=0.5)
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["exit_code"], -signal.SIGKILL)
        self.assertFalse(result["cleanup_incomplete"])
        self.assertLess(result["elapsed_seconds"], 2.0)
        child = int(result["output"].strip().split("=")[1])
        self.assert_process_stopped(child)

    @unittest.skipUnless(sys.platform == "linux", "Linux process groups")
    def test_successful_leader_cannot_leave_silent_background_child(self):
        code = """import os, time
child = os.fork()
if child:
    print(child, flush=True)
    os._exit(0)
os.close(1)
os.close(2)
time.sleep(30)
"""
        result = self.run_bounded(code)
        self.assertEqual(result["exit_code"], 0)
        self.assertFalse(result["timed_out"])
        self.assertTrue(result["process_group_cleanup_attempted"])
        self.assertTrue(result["process_group_cleanup_signal_sent"])
        self.assert_process_stopped(int(result["output"].strip()))


class BudgetTests(unittest.TestCase):
    def test_reservation_and_actual_settlement(self):
        manager = BudgetManager({"max_campaign_tokens": 10, "max_campaign_compute_seconds": 5})
        reservation = manager.reserve("A001", tokens=10, compute_seconds=5)
        with self.assertRaises(BudgetExceeded):
            manager.reserve("A002", tokens=1)
        manager.settle(reservation, actual_tokens=4, actual_compute_seconds=2)
        next_reservation = manager.reserve("A002", tokens=6, compute_seconds=3)
        self.assertEqual(manager.snapshot()["spent"]["tokens"], 4)
        self.assertEqual(manager.snapshot()["reserved"]["tokens"], 6)
        manager.cancel(next_reservation)
        with self.assertRaises(ValueError):
            manager.settle(reservation)

    def test_paid_api_and_gpu_are_denied_by_default(self):
        manager = BudgetManager({})
        for resource in ["api_cost_usd", "gpu_seconds", "gpu_cost_usd"]:
            with self.subTest(resource=resource), self.assertRaises(BudgetExceeded):
                manager.reserve("paid", **{resource: 0.01})
        self.assertFalse(manager.snapshot()["external_billing_enforced"])

    def test_decimal_cost_cap_is_exact(self):
        manager = BudgetManager({"max_campaign_api_cost_usd": "0.3"})
        manager.reserve("A001", api_cost_usd="0.1")
        manager.reserve("A002", api_cost_usd="0.2")
        with self.assertRaises(BudgetExceeded):
            manager.reserve("A003", api_cost_usd="0.000001")

    def test_retry_and_distinct_task_limits(self):
        manager = BudgetManager({"max_campaign_tasks": 1, "max_attempts_per_task": 2})
        first = manager.reserve("A001")
        manager.cancel(first)
        second = manager.reserve("A001")
        manager.settle(second)
        with self.assertRaises(BudgetExceeded):
            manager.reserve("A001")
        with self.assertRaises(BudgetExceeded):
            manager.reserve("A002")

    def test_wall_clock_and_late_usage_preservation(self):
        clock = [0.0]
        manager = BudgetManager({"max_campaign_wall_seconds": 1}, clock=lambda: clock[0])
        reservation = manager.reserve("A001", tokens=10)
        clock[0] = 1.0
        with self.assertRaises(BudgetExceeded):
            manager.check()
        with self.assertRaises(BudgetExceeded):
            manager.settle(reservation, actual_tokens=7)
        self.assertEqual(manager.snapshot()["spent"]["tokens"], 7)
        self.assertEqual(manager.snapshot()["reserved"]["tokens"], 0)

    def test_overrun_records_real_usage_and_freezes_further_allocations(self):
        manager = BudgetManager({"max_campaign_tokens": 10})
        reservation = manager.reserve("A001", tokens=5)
        with self.assertRaises(ValueError):
            manager.settle(reservation)
        with self.assertRaises(BudgetExceeded):
            manager.settle(reservation, actual_tokens=11)
        self.assertEqual(manager.snapshot()["spent"]["tokens"], 11)
        with self.assertRaises(BudgetExceeded):
            manager.reserve("A002")

    def test_concurrent_allocations_cannot_oversubscribe(self):
        manager = BudgetManager({"max_campaign_tokens": 10})
        barrier = threading.Barrier(2)

        def allocate(task_id):
            barrier.wait(timeout=1)
            try:
                return manager.reserve(task_id, tokens=10)
            except BudgetExceeded:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(allocate, ["A001", "A002"]))
        self.assertEqual(sum(result is not None for result in results), 1)
        self.assertEqual(manager.snapshot()["reserved"]["tokens"], 10)

    def test_invalid_quantities_rejected(self):
        for value in [-1, float("inf"), float("nan"), True, 1.5]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                BudgetManager({"max_campaign_tokens": value})


if __name__ == "__main__":
    unittest.main()
