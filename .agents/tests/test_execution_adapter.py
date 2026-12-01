"""Real bounded commands, separate CLI processes, and conservative crash recovery."""

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents/orchestration"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from execution_adapter import process_identity, run_local  # noqa: E402
from state_store import StateStore  # noqa: E402
from test_state_cli import fixture_registry, fixture_report  # noqa: E402

SCRIPT = ROOT / ".agents/orchestration/orchestrator.py"
FIXTURES = ROOT / ".agents/runs/test-fixtures"


class LocalExecutionTests(unittest.TestCase):
    def setUp(self):
        FIXTURES.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="execution-", dir=FIXTURES)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.state_dir = self.root / "state"
        self.registry = self.root / "registry.json"
        self.registry.write_text(json.dumps(fixture_registry()))
        self.policy = self.root / "policy.json"
        self.limits = {
            "schema_version": 1,
            "max_concurrent_agents": 2,
            "max_attempts_per_task": 2,
            "agent_timeout_seconds": 3,
            "max_campaign_compute_seconds": 50,
            "max_campaign_wall_seconds": 60,
            "max_command_output_bytes": 1024,
        }
        self.initialize()

    @property
    def store(self):
        return StateStore(self.state_dir)

    def initialize(self, **changes):
        self.limits.update(changes)
        self.policy.write_text(json.dumps(self.limits))
        if self.state_dir.exists():
            # Each policy scenario gets a new canonical campaign, never a reset.
            self.state_dir = self.root / (self.state_dir.name + "-new")
        self.invoke("init", "--registry", str(self.registry), "--campaign-id", "local-test")
        self.invoke("start")

    def command(self, *arguments):
        return [
            sys.executable,
            str(SCRIPT),
            "--state-dir",
            str(self.state_dir),
            "--resource-limits",
            str(self.policy),
            *arguments,
        ]

    def invoke(self, *arguments, code=0):
        result = subprocess.run(
            self.command(*arguments),
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        return json.loads(result.stdout or result.stderr)

    def run_local(self, source, *, task="A001", timeout=1, code=0, arguments=()):
        return self.invoke(
            "run-local",
            "--task-id",
            task,
            "--cwd",
            str(self.root),
            "--timeout-seconds",
            str(timeout),
            "--",
            sys.executable,
            "-c",
            source,
            *arguments,
            code=code,
        )

    def await_condition(self, predicate, *, timeout=5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.01)
        self.fail("Owned test process did not reach its synchronization point")

    def stop_owned_process(self, identity):
        current = process_identity(identity["pid"])
        if current and all(
            current[key] == identity[key] for key in ("pid", "start_ticks", "boot_id")
        ):
            if current["process_state"] not in {"Z", "X"}:
                os.kill(identity["pid"], signal.SIGKILL)

    def launch_waiting(self, *, timeout=3):
        marker = self.root / "ready"
        marker.unlink(missing_ok=True)
        source = (
            "import pathlib,signal,sys,time; "
            "signal.signal(signal.SIGTERM,signal.SIG_IGN); "
            "print('preserved-before-stop',flush=True); "
            "pathlib.Path(sys.argv[1]).write_text('ready'); time.sleep(30)"
        )
        process = subprocess.Popen(
            self.command(
                "run-local",
                "--task-id",
                "A001",
                "--cwd",
                str(self.root),
                "--timeout-seconds",
                str(timeout),
                "--",
                sys.executable,
                "-c",
                source,
                str(marker),
            ),
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        def cleanup():
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=5)

        self.addCleanup(cleanup)
        self.await_condition(marker.exists)
        reservation = next(
            iter(self.store.read()["local_execution_budget"]["reservations"].values())
        )
        identity = reservation["process"]
        self.assertIsNotNone(identity)
        self.addCleanup(self.stop_owned_process, identity)
        return process, reservation

    def collect(self, process, code):
        output, errors = process.communicate(timeout=5)
        self.assertEqual(process.returncode, code, errors or output)
        return json.loads(output or errors)

    def test_success_preserves_argv_output_and_is_never_assignment_acceptance(self):
        literal = "literal; $(touch should-not-exist)"
        result = self.run_local("import sys; print(sys.argv[1])", arguments=[literal])
        self.assertEqual(result["output"].strip(), literal)
        self.assertFalse((self.root / "should-not-exist").exists())
        self.assertEqual(result["exit_code"], 0)
        self.assertTrue(Path(result["output_path"]).is_file())
        snapshot = self.store.read()
        attempt = snapshot["tasks"]["A001"]["attempts"][0]
        self.assertEqual(attempt["command_result"]["run_id"], result["run_id"])
        self.assertIsNone(attempt["execution_kind"])
        self.assertIsNone(snapshot["tasks"]["A001"]["review"])
        self.assertEqual(snapshot["tasks"]["A001"]["status"], "running")
        status = self.invoke("status")
        self.assertEqual(status["observed_local_commands"], 1)
        self.assertEqual(status["reported_executions"], 0)
        self.assertEqual(status["accepted_assignments"], 0)
        self.assertGreater(status["local_execution_budget"]["spent"]["compute_seconds"], 0)
        self.assertEqual(status["local_execution_budget"]["reservations"], {})
        self.assertEqual(status["resource_policy"]["max_campaign_api_cost_usd"], 0)
        self.assertEqual(status["resource_policy"]["max_campaign_gpu_seconds"], 0)
        self.assertFalse(status["local_execution_budget"]["external_billing_enforced"])

    def test_nonzero_exit_two_attempts_and_report_keep_original_process_history(self):
        for index in range(2):
            result = self.run_local(f"print('attempt {index + 1}'); raise SystemExit(7)", code=7)
            self.assertEqual(result["attempt"], index + 1)
            self.assertEqual(result["exit_code"], 7)
        original = self.store.path.read_bytes()
        self.run_local("print('must not execute')", code=2)
        self.assertEqual(self.store.path.read_bytes(), original)
        report = fixture_report(status="partial")
        report["completion_evidence"] = ["Actual local commands failed with exit 7"]
        report_path = self.root / "report.json"
        report_path.write_text(json.dumps(report))
        self.invoke("record-report", "--task-id", "A001", "--report", str(report_path))
        task = self.store.read()["tasks"]["A001"]
        self.assertEqual(len(task["attempts"]), 2)
        self.assertEqual(task["attempts"][0]["command_result"]["exit_code"], 7)
        self.assertEqual(task["attempts"][1]["command_result"]["output"].strip(), "attempt 2")
        self.assertEqual(task["status"], "partial")

    def test_timeout_escalation_and_output_limit_are_recorded(self):
        source = (
            "import os,signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); "
            "os.write(1,b'x'*100000); time.sleep(30)"
        )
        result = self.run_local(source, timeout=0.5, code=124)
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["exit_code"], -signal.SIGKILL)
        self.assertLess(result["elapsed_seconds"], 2.5)
        self.assertEqual(result["output_bytes_kept"], 1024)
        self.assertEqual(Path(result["output_path"]).stat().st_size, 1024)
        self.assertTrue(result["output_truncated"])
        self.assertGreater(result["settlement"]["charged"]["compute_seconds"], 0.5)
        self.assertFalse(result["settlement"]["budget_frozen"])
        self.assertEqual(self.store.read()["tasks"]["A001"]["status"], "failed")

    def test_spawn_failure_consumes_attempt_and_preserves_error_without_observed_execution(self):
        result = self.invoke(
            "run-local",
            "--task-id",
            "A001",
            "--cwd",
            str(self.root),
            "--timeout-seconds",
            "1",
            "--",
            str(self.root / "missing-program"),
            code=125,
        )
        self.assertIsNone(result["exit_code"])
        self.assertFalse(result["execution_started"])
        self.assertIn("FileNotFoundError", result["spawn_error"])
        self.assertEqual(self.invoke("status")["observed_local_commands"], 0)
        self.assertEqual(len(self.store.read()["tasks"]["A001"]["attempts"]), 1)

    def test_policy_blocks_oversized_cli_overrides_and_changed_policy_on_restart(self):
        for option, value in [
            ("--max-parallel", "3"),
            ("--max-attempts", "3"),
            ("--timeout-seconds", "4"),
            ("--output-limit-bytes", "1025"),
        ]:
            with self.subTest(option=option):
                self.invoke(
                    "run-local",
                    "--task-id",
                    "A001",
                    option,
                    value,
                    "--",
                    sys.executable,
                    "-c",
                    "print('never')",
                    code=2,
                )
        self.assertEqual(self.store.read()["tasks"]["A001"]["attempts"], [])
        self.limits["max_campaign_compute_seconds"] = 500
        self.policy.write_text(json.dumps(self.limits))
        result = self.run_local("print('never')", code=2)
        self.assertIn("pinned", result["error"])

    def test_measured_compute_cap_persists_between_cli_processes(self):
        self.initialize(max_campaign_compute_seconds=2)
        result = self.run_local(
            "import time; time.sleep(.25); raise SystemExit(7)", timeout=0.3, code=7
        )
        charged = result["settlement"]["charged"]["compute_seconds"]
        self.assertGreater(charged, 0.2)
        blocked = self.run_local("print('never')", task="A002", timeout=0.3, code=2)
        self.assertIn("remaining campaign budget", blocked["error"])
        snapshot = self.store.read()
        self.assertEqual(snapshot["local_execution_budget"]["spent"]["compute_seconds"], charged)
        self.assertEqual(snapshot["tasks"]["A002"]["attempts"], [])

    def test_live_reservations_prevent_concurrent_budget_oversubscription(self):
        self.initialize(max_campaign_compute_seconds=3.6)
        process, reservation = self.launch_waiting(timeout=2)
        self.assertEqual(reservation["amounts"]["compute_seconds"], 3.5)
        blocked = self.run_local("print('never')", task="A002", timeout=2, code=2)
        self.assertIn("remaining campaign budget", blocked["error"])
        self.assertEqual(len(self.store.read()["local_execution_budget"]["reservations"]), 1)
        self.invoke("pause")
        self.collect(process, 130)

    def test_configured_concurrency_and_distinct_task_limits_apply_to_local_runs(self):
        self.initialize(max_concurrent_agents=1)
        process, _ = self.launch_waiting()
        blocked = self.run_local("print('never')", task="A002", code=2)
        self.assertIn("capacity", blocked["error"])
        self.invoke("pause")
        self.collect(process, 130)
        self.initialize(max_concurrent_agents=2, max_campaign_tasks=1)
        self.run_local("print('first task')")
        blocked = self.run_local("print('never')", task="A002", code=2)
        self.assertIn("Distinct-task", blocked["error"])

    def test_pause_cancels_owned_command_and_resume_does_not_erase_stop_request(self):
        process, _ = self.launch_waiting()
        self.invoke("pause", "--reason", "test stop")
        self.run_local("print('never')", task="A002", code=2)
        self.invoke("resume")
        result = self.collect(process, 130)
        self.assertTrue(result["cancelled"])
        self.assertIn("campaign_paused", result["cancellation_reason"])
        self.assertIn("preserved-before-stop", result["output"])
        self.assertEqual(self.store.read()["tasks"]["A001"]["status"], "blocked")
        self.run_local("print('explicit retry')")
        self.assertEqual(len(self.store.read()["tasks"]["A001"]["attempts"]), 2)

    def test_termination_cancels_owned_command_and_never_resurrects_campaign(self):
        process, _ = self.launch_waiting()
        self.invoke("terminate", "--reason", "test terminal stop")
        result = self.collect(process, 130)
        self.assertTrue(result["cancelled"])
        self.assertEqual(result["exit_code"], -signal.SIGKILL)
        self.assertEqual(self.store.read()["status"], "terminated")
        self.assertEqual(self.store.read()["tasks"]["A001"]["attempts"][0]["status"], "interrupted")
        self.invoke("resume", code=2)
        self.run_local("print('never')", task="A002", code=2)
        self.assertEqual(self.store.read()["local_execution_budget"]["reservations"], {})

    def test_sigint_is_settled_with_output_and_interrupt_metadata(self):
        process, _ = self.launch_waiting()
        process.send_signal(signal.SIGINT)
        result = self.collect(process, 130)
        self.assertEqual(result["cancellation_reason"], "signal_SIGINT")
        self.assertIn("preserved-before-stop", result["output"])
        self.assertEqual(self.store.read()["local_execution_budget"]["reservations"], {})

    def test_runner_crash_keeps_reservation_until_explicit_conservative_recovery(self):
        process, reservation = self.launch_waiting()
        recovery = [
            "recover-local",
            "--task-id",
            "A001",
            "--confirm-stopped",
            "--reason",
            "Owned test descendants stopped",
        ]
        self.assertIn("lease", self.invoke(*recovery, code=2)["error"])
        process.kill()
        process.communicate(timeout=5)
        self.assertEqual(process.returncode, -signal.SIGKILL)
        self.assertEqual(len(self.invoke("status")["local_execution_budget"]["reservations"]), 1)
        self.assertIn("command is still alive", self.invoke(*recovery, code=2)["error"])
        self.stop_owned_process(reservation["process"])
        self.await_condition(
            lambda: (
                (process_identity(reservation["process"]["pid"]) or {}).get("process_state", "Z")
                == "Z"
            )
        )
        self.invoke(
            "recover-local", "--task-id", "A001", "--reason", "missing confirmation", code=2
        )
        result = self.invoke(*recovery)
        self.assertIsNone(result["exit_code"])
        self.assertIsNone(result["elapsed_seconds"])
        self.assertEqual(result["outcome"], "unknown_after_runner_loss")
        self.assertGreaterEqual(
            result["settlement"]["charged"]["compute_seconds"],
            reservation["amounts"]["compute_seconds"],
        )
        self.assertEqual(self.store.read()["local_execution_budget"]["reservations"], {})
        self.assertTrue(Path(result["output_directory"]).is_dir())
        self.assertIn("preserved-before-stop", result["output"])
        self.assertTrue(result["output_is_partial"])
        self.run_local("print('retry after verified stop')")
        self.assertEqual(len(self.store.read()["tasks"]["A001"]["attempts"]), 2)
        self.invoke(*recovery, code=2)

    def test_real_cleanup_overrun_commits_usage_before_freezing_future_work(self):
        source = "import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); time.sleep(30)"
        # Fault injection models an adapter that underreserved cleanup. The
        # command is real; the extra elapsed usage must survive the failing run.
        with mock.patch("execution_adapter.CLEANUP_ALLOWANCE_SECONDS", 0):
            result, code = run_local(
                self.store,
                "A001",
                [sys.executable, "-c", source],
                self.root,
                config_path=self.policy,
                timeout_seconds=0.3,
            )
        self.assertEqual(code, 124)
        self.assertTrue(result["settlement"]["budget_frozen"])
        budget = self.store.read()["local_execution_budget"]
        self.assertGreater(budget["spent"]["compute_seconds"], 0.3)
        self.assertTrue(budget["breaches"])
        self.assertEqual(budget["reservations"], {})
        self.assertIn("frozen", self.run_local("print('never')", task="A002", code=2)["error"])

    def test_wall_clock_budget_survives_restart(self):
        self.initialize(max_campaign_wall_seconds=0)
        result = self.run_local("print('never')", timeout=0.1, code=2)
        self.assertIn("wall-clock", result["error"])
        self.assertEqual(self.store.read()["tasks"]["A001"]["attempts"], [])


if __name__ == "__main__":
    unittest.main()
