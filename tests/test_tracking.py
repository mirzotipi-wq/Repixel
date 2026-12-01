"""Original local evidence fixtures; no data acquisition or performance claims."""

from concurrent.futures import ThreadPoolExecutor
import copy
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from repixel.training import tracking


def configuration():
    return {
        "device": "cpu",
        "precision": "fp32",
        "loss": "mse",
        "batch_size": 1,
        "accumulation_steps": 1,
        "max_steps": 2,
        "max_wall_seconds": 5.0,
    }


def provenance():
    return {
        "experiment_id": "A028-original-unit-fixture",
        "protocol_id": "ReplicateResidual-SDR-v1",
        "protocol_hash": "1" * 64,
        "source_commit": "2" * 40,
        "source_hashes": {"original_fixture": "3" * 64},
        "manifest_hash": "4" * 64,
        "license_register_sha256": "5" * 64,
        "environment": {"fixture": "stdlib-unit-test"},
        "seed": 19,
    }


def step(number, loss=0.25):
    return {
        "completed_steps": number,
        "loss": loss,
        "samples": 1,
        "accumulation_steps": 1,
        "elapsed_seconds": number / 10,
    }


def result(status="completed", completed=2, losses=None, start=0):
    return {
        "status": status,
        "completed_steps": completed,
        "steps_this_run": completed - start,
        "stop_reason": "max_steps" if status == "completed" else "stop_requested",
        "losses": [0.25] * (completed - start) if losses is None else losses,
        "elapsed_seconds": completed / 10,
    }


class TrackingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="repixel-a028-")
        self.root = Path(self.temporary.name)
        self.config = configuration()
        self.config["tracking_dir"] = self.root / "runs"
        self.p = provenance()

    def tearDown(self):
        self.temporary.cleanup()

    def start(self, running=False):
        run_id = tracking.start_run(self.config, self.p)
        if running:
            tracking.append_event(run_id, {"status": "running"})
        return run_id

    def snapshot(self, run_id):
        return {p.name: p.read_bytes() for p in Path(run_id).glob("*.json")}

    def test_planned_has_no_execution_and_preserves_semantic_config_hash(self):
        run_id = self.start()
        self.assertTrue(Path(run_id).is_absolute())
        self.assertEqual(Path(run_id).parent, self.root / "runs")
        history = tracking.read_run(run_id)
        header, event = history["metadata"], history["events"][0]
        expected = json.dumps(
            configuration(), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
        self.assertEqual(header["config_sha256"], hashlib.sha256(expected).hexdigest())
        self.assertEqual(header["config"], configuration())
        self.assertEqual(event["status"], "planned")
        self.assertEqual(event["actual_steps"], 0)
        for key in ("wall_seconds", "process_cpu_seconds", "peak_rss_bytes", "external_usage"):
            self.assertIsNone(event[key])
            self.assertTrue(event["missing_measurements"][key])
        self.assertIsNone(event["started_at"])
        self.assertIsNone(event["ended_at"])
        self.config["max_steps"] = 9
        self.p["source_hashes"]["original_fixture"] = "6" * 64
        history["metadata"]["config"]["max_steps"] = 100
        self.assertEqual(tracking.read_run(run_id)["metadata"]["config"], configuration())

    def test_complete_lifecycle_is_immutable_and_timed(self):
        run_id = self.start()
        planned = self.snapshot(run_id)
        tracking.append_event(run_id, {"status": "running"})
        first = tracking.append_event(run_id, step(1))
        second = tracking.append_event(run_id, step(2, 0.125))
        self.assertNotEqual(first, second)
        before = self.snapshot(run_id)
        tracking.finish_run(run_id, result(losses=[0.25, 0.125]))
        final = tracking.read_run(run_id)["events"][-1]
        self.assertEqual(final["status"], "completed")
        self.assertEqual(final["actual_steps"], 2)
        self.assertEqual(final["data"]["losses"], [0.25, 0.125])
        self.assertGreaterEqual(final["wall_seconds"], 0)
        self.assertGreaterEqual(final["process_cpu_seconds"], 0)
        self.assertTrue(final["recorded_at"].endswith("+00:00"))
        self.assertIsNotNone(final["started_at"])
        self.assertIsNotNone(final["ended_at"])
        metric = final["metrics_with_domains_and_denominators"][-1]
        self.assertEqual(metric["value"], 0.125)
        self.assertIsNone(metric["denominator"])
        self.assertTrue(metric["missing_reason"])
        after = self.snapshot(run_id)
        self.assertTrue(all(after[name] == raw for name, raw in before.items()))
        self.assertTrue(all(after[name] == raw for name, raw in planned.items()))
        with self.assertRaises(tracking.TrackingError):
            tracking.finish_run(run_id, result())
        self.assertEqual(after, self.snapshot(run_id))

    def test_final_result_retains_uncallbacked_deadline_update(self):
        run_id = self.start(running=True)
        tracking.append_event(run_id, step(1))
        final = result("interrupted", 2, [0.25, 0.125])
        final["stop_reason"] = "max_wall_seconds"
        tracking.finish_run(run_id, final)
        record = tracking.read_run(run_id)["events"][-1]
        self.assertEqual(record["actual_steps"], 2)
        self.assertEqual(record["steps_this_run"], 2)
        self.assertEqual(record["status"], "interrupted")
        self.assertEqual(record["data"]["losses"], [0.25, 0.125])

    def test_failed_update_and_uncertain_optimizer_are_retained(self):
        run_id = self.start(running=True)
        output = result("failed", 1)
        output.update(
            stop_reason="post_update_error",
            error_type="RuntimeError",
            error="fixture",
            optimizer_state_uncertain=True,
        )
        tracking.finish_run(run_id, output)
        event = tracking.read_run(run_id)["events"][-1]
        self.assertEqual(event["actual_steps"], 1)
        self.assertTrue(event["data"]["optimizer_state_uncertain"])

    def test_resume_links_closed_parent_without_modifying_earlier_metrics(self):
        parent = self.start(running=True)
        tracking.append_event(parent, step(1))
        interrupted = result("interrupted", 1)
        interrupted["checkpoint_hash"] = "a" * 64
        tracking.finish_run(parent, interrupted)
        original = self.snapshot(parent)
        child_provenance = {
            **self.p,
            "parent_run_id": parent,
            "parent_checkpoint_hash": "a" * 64,
            "start_step": 1,
        }
        child = tracking.start_run(self.config, child_provenance)
        tracking.append_event(child, {"status": "running"})
        tracking.append_event(child, step(2, 0.125))
        tracking.finish_run(child, result(completed=2, losses=[0.125], start=1))
        history = tracking.read_run(child)
        self.assertEqual(
            history["metadata"]["lineage"],
            {
                "run_id": child,
                "parent_run_id": parent,
                "parent_checkpoint_hash": "a" * 64,
            },
        )
        self.assertEqual(history["events"][-1]["steps_this_run"], 1)
        self.assertEqual(history["events"][-1]["actual_steps"], 2)
        self.assertEqual(original, self.snapshot(parent))

    def test_resume_rejects_running_parent_and_all_identity_mismatches(self):
        parent = self.start(running=True)
        p = {**self.p, "parent_run_id": parent, "parent_checkpoint_hash": "a" * 64, "start_step": 1}
        with self.assertRaises(tracking.TrackingError):
            tracking.start_run(self.config, p)
        tracking.finish_run(parent, {**result("interrupted", 1), "checkpoint_hash": "a" * 64})
        variants = [
            {**p, "start_step": 0},
            {**p, "parent_checkpoint_hash": "b" * 64},
            {**p, "manifest_hash": "c" * 64},
            {**p, "protocol_hash": "c" * 64},
            {**p, "source_commit": "c" * 40},
            {**p, "seed": 20},
            {**p, "source_hashes": {"other": "c" * 64}},
            {**p, "parent_checkpoint_hash": None},
            {key: value for key, value in p.items() if key != "start_step"},
        ]
        for variant in variants:
            with self.subTest(variant=variant), self.assertRaises(tracking.TrackingError):
                tracking.start_run(self.config, variant)
        with self.assertRaises(tracking.TrackingError):
            tracking.start_run({**self.config, "batch_size": 2}, p)

    def test_malformed_or_unearned_completions_leave_no_event(self):
        planned = self.start()
        with self.assertRaises(tracking.TrackingError):
            tracking.finish_run(planned, result())
        run_id = self.start(running=True)
        tracking.append_event(run_id, step(1))
        before = self.snapshot(run_id)
        bad = [
            result(completed=1),
            result(completed=3),
            result(losses=[0.25]),
            result(losses=[0.99, 0.25]),
            {**result(), "steps_this_run": 1},
            {**result(), "stop_reason": "data_exhausted"},
            {**result(), "elapsed_seconds": 0.01},
            {**result(), "status": "running"},
            {**result(), "completed_steps": True},
            {**result(), "losses": [0.25, float("nan")]},
            {**result(), "optimizer_state_uncertain": True},
            {**result(), "error": "failed but claimed success"},
            {**result(), "external_usage": 0},
            {**result(), "status": []},
        ]
        for output in bad:
            with self.subTest(output=output), self.assertRaises(tracking.TrackingError):
                tracking.finish_run(run_id, output)
        self.assertEqual(before, self.snapshot(run_id))

    def test_no_duplicate_running_decreasing_steps_or_mutated_metric(self):
        run_id = self.start(running=True)
        for event in (
            {"status": "running"},
            step(0),
            step(3),
            {**step(1), "loss": -1},
            {**step(1), "samples": 0},
            {**step(1), "elapsed_seconds": float("inf")},
        ):
            with self.subTest(event=event), self.assertRaises(tracking.TrackingError):
                tracking.append_event(run_id, event)
        mutable = step(1)
        tracking.append_event(run_id, mutable)
        mutable["loss"] = 99
        self.assertEqual(tracking.read_run(run_id)["events"][-1]["data"]["loss"], 0.25)
        with self.assertRaises(tracking.TrackingError):
            tracking.append_event(run_id, step(1))

    def test_blocked_before_execution_and_zero_target_completion_are_explicit(self):
        run_id = self.start()
        tracking.finish_run(run_id, result("blocked", 0))
        event = tracking.read_run(run_id)["events"][-1]
        self.assertEqual(event["status"], "blocked")
        self.assertIsNone(event["wall_seconds"])
        self.assertIsNone(event["started_at"])
        self.config["max_steps"] = 0
        noop = self.start(running=True)
        tracking.finish_run(noop, result(completed=0))
        self.assertEqual(tracking.read_run(noop)["events"][-1]["actual_steps"], 0)

    def test_metrics_require_domains_and_denominators_unknowns_have_reasons(self):
        run_id = self.start(running=True)
        base = {
            "name": "psnr",
            "value": "infinity",
            "domain": "linear RGB peak 1",
            "denominator": 12,
        }
        for metric in (
            {"name": "psnr", "value": 50},
            {**base, "denominator": None},
            {**base, "value": float("inf")},
            {**base, "value": 10**400},
        ):
            with self.assertRaises(tracking.TrackingError):
                tracking.finish_run(
                    run_id, {**result(), "metrics_with_domains_and_denominators": [metric]}
                )
        missing = {**base, "value": None, "denominator": None, "missing_reason": "empty mask"}
        tracking.finish_run(
            run_id, {**result(), "metrics_with_domains_and_denominators": [base, missing]}
        )
        metrics = tracking.read_run(run_id)["events"][-1]["metrics_with_domains_and_denominators"]
        self.assertEqual(metrics[:2], [base, missing])

    def test_missing_wrong_config_and_provenance_reject_before_creation(self):
        for config in (
            {"max_steps": 2},
            {**self.config, "precision": "fp16"},
            {**self.config, "max_steps": True},
            {**self.config, "device": "cuda"},
            {**self.config, "max_wall_seconds": float("nan")},
        ):
            with self.assertRaises(tracking.TrackingError):
                tracking.start_run(config, self.p)
        for p in (
            {},
            {**self.p, "start_step": 1},
            {**self.p, "manifest_hash": "bad"},
            {**self.p, "source_commit": "short"},
            {**self.p, "environment": {}},
            {**self.p, "parent_checkpoint_hash": "a" * 64},
        ):
            with self.assertRaises(tracking.TrackingError):
                tracking.start_run(self.config, p)
        self.assertFalse((self.root / "runs").exists())

    def test_symlinks_traversal_and_special_evidence_files_are_refused(self):
        real = self.root / "real"
        real.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(real, target_is_directory=True)
        for path in (alias / "runs", self.root / "x" / ".." / "runs"):
            with self.assertRaises(tracking.TrackingError):
                tracking.start_run({**self.config, "tracking_dir": path}, self.p)
        run_id = self.start()
        event = Path(run_id) / "00000000.json"
        saved = self.root / "saved.json"
        event.rename(saved)
        event.symlink_to(saved)
        with self.assertRaises(tracking.TrackingError):
            tracking.read_run(run_id)
        event.unlink()
        os.mkfifo(event)
        with self.assertRaises(tracking.TrackingError):
            tracking.read_run(run_id)
        with self.assertRaises(tracking.TrackingError):
            tracking.read_run("relative/run-" + "a" * 32)

    def test_corrupt_truncated_and_gapped_histories_fail_closed(self):
        for fault in ("corrupt", "truncate", "gap", "duplicate_json_key", "wrong_payload"):
            with self.subTest(fault=fault):
                run_id = self.start(running=True)
                before = self.snapshot(run_id)
                path = Path(run_id) / "00000001.json"
                if fault == "corrupt":
                    raw = json.loads(path.read_text())
                    raw["payload"]["actual_steps"] = 99
                    path.write_text(json.dumps(raw))
                elif fault == "truncate":
                    path.write_bytes(path.read_bytes()[:31])
                elif fault == "gap":
                    path.rename(path.with_name("00000002.json"))
                elif fault == "duplicate_json_key":
                    path.write_text('{"payload":{},"payload":{},"sha256":"a"}')
                else:
                    path.write_text(
                        json.dumps({"payload": [], "sha256": hashlib.sha256(b"[]").hexdigest()})
                    )
                corrupt = self.snapshot(run_id)
                with self.assertRaises(tracking.TrackingError):
                    tracking.append_event(run_id, step(1))
                self.assertEqual(self.snapshot(run_id), corrupt)
                self.assertEqual(
                    (Path(run_id) / "00000000.json").read_bytes(), before["00000000.json"]
                )

    def test_interrupted_atomic_publication_leaves_previous_evidence_untouched(self):
        run_id = self.start(running=True)
        before = self.snapshot(run_id)
        with patch.object(tracking.os, "link", side_effect=OSError("injected interruption")):
            with self.assertRaises(tracking.TrackingError):
                tracking.append_event(run_id, step(1))
        self.assertEqual(before, self.snapshot(run_id))
        self.assertFalse(list(Path(run_id).glob(".pending-*")))
        tracking.append_event(run_id, step(1))
        self.assertEqual(tracking.read_run(run_id)["events"][-1]["actual_steps"], 1)

    def test_bounded_records_tree_events_and_storage(self):
        p = copy.deepcopy(self.p)
        p["environment"]["oversized"] = "x" * tracking.MAX_RECORD_BYTES
        with self.assertRaises(tracking.TrackingError):
            tracking.start_run(self.config, p)
        p["environment"]["oversized"] = [[]]
        for _ in range(25):
            p["environment"]["oversized"] = [p["environment"]["oversized"]]
        with self.assertRaises(tracking.TrackingError):
            tracking.start_run(self.config, p)
        run_id = self.start(running=True)
        before = self.snapshot(run_id)
        with patch.object(tracking, "MAX_EVENTS", 2), self.assertRaises(tracking.TrackingError):
            tracking.append_event(run_id, step(1))
        used = sum(len(v) for v in before.values())
        with (
            patch.object(tracking, "MAX_RUN_BYTES", used + 1),
            self.assertRaises(tracking.TrackingError),
        ):
            tracking.append_event(run_id, step(1))
        self.assertEqual(before, self.snapshot(run_id))

    def test_thread_competitors_cannot_overwrite_or_double_complete(self):
        run_id = self.start(running=True)

        def finish(_):
            try:
                tracking.finish_run(run_id, result())
            except tracking.TrackingError:
                return False
            return True

        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(finish, range(8)))
        self.assertEqual(outcomes.count(True), 1)
        self.assertEqual(len(tracking.read_run(run_id)["events"]), 3)

    def test_busy_lock_has_bounded_wait(self):
        run_id = self.start()
        with open(Path(run_id) / ".lock", "rb") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            before = time.monotonic()
            with patch.object(tracking, "LOCK_TIMEOUT_SECONDS", 0.02):
                with self.assertRaisesRegex(tracking.TrackingError, "busy"):
                    tracking.append_event(run_id, {"status": "running"})
            self.assertLess(time.monotonic() - before, 1)

    def test_new_process_uses_run_id_and_does_not_invent_prior_process_cpu(self):
        run_id = self.start(running=True)
        before = self.snapshot(run_id)
        code = (
            "import json,sys; from repixel.training.tracking import finish_run; "
            "finish_run(sys.argv[1],json.loads(sys.argv[2]))"
        )
        env = dict(os.environ)
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        process = subprocess.run(
            [sys.executable, "-S", "-c", code, run_id, json.dumps(result())],
            env=env,
            text=True,
            capture_output=True,
            timeout=5,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        event = tracking.read_run(run_id)["events"][-1]
        self.assertIsNone(event["process_cpu_seconds"])
        self.assertIn("process changed", event["missing_measurements"]["process_cpu_seconds"])
        self.assertGreaterEqual(event["wall_seconds"], 0)
        self.assertTrue(all(self.snapshot(run_id)[name] == data for name, data in before.items()))

    def test_clock_identity_change_retains_unknown_wall_instead_of_zero(self):
        run_id = self.start(running=True)
        current = tracking._clock()
        current["clock_id"] = "different-boot"
        current["process_id"] = "different-process"
        with patch.object(tracking, "_clock", return_value=current):
            tracking.finish_run(run_id, result("interrupted", 0))
        event = tracking.read_run(run_id)["events"][-1]
        self.assertIsNone(event["wall_seconds"])
        self.assertIsNone(event["process_cpu_seconds"])
        self.assertIn("identity changed", event["missing_measurements"]["wall_seconds"])

    @unittest.skipUnless(importlib.util.find_spec("torch"), "optional CPU PyTorch is unavailable")
    def test_actual_engine_post_update_deadline_without_callback(self):
        import torch
        from repixel.training.engine import train_steps

        class Scalar(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.theta = torch.nn.Parameter(torch.zeros(()))

            def forward(self, lr):
                return lr + self.theta

        model = Scalar()
        optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
        real_step = optimizer.step
        clock = [0.0]

        def overrun_step():
            returned = real_step()
            clock[0] = 10.0
            return returned

        config = configuration()
        config.update(max_steps=1, max_wall_seconds=1.0)
        run_id = tracking.start_run({**config, "tracking_dir": self.root / "engine"}, self.p)
        tracking.append_event(run_id, {"status": "running"})
        callbacks = []
        with (
            patch.object(optimizer, "step", side_effect=overrun_step),
            patch("repixel.training.engine.time.monotonic", side_effect=lambda: clock[0]),
        ):
            outcome = train_steps(
                model,
                optimizer,
                [{"lr": torch.zeros(1, 3, 1, 1), "hr": torch.ones(1, 3, 1, 1)}],
                config=config,
                stop_requested=lambda: False,
                on_step=callbacks.append,
            )
        self.assertEqual(callbacks, [])
        self.assertGreater(model.theta.item(), 0)
        self.assertEqual(outcome["completed_steps"], 1)
        self.assertEqual(outcome["status"], "interrupted")
        tracking.finish_run(run_id, outcome)
        final = tracking.read_run(run_id)["events"][-1]
        self.assertEqual(final["actual_steps"], 1)
        self.assertEqual(final["stop_reason"], "max_wall_seconds")
        self.assertEqual(final["data"]["losses"], [1.0])


if __name__ == "__main__":
    unittest.main()
