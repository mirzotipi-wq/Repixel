"""Bounded original scalar-phase optimizer fixtures; no graphics quality claim."""

import builtins
import inspect
import itertools
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from repixel.training.engine import train_steps

try:
    import torch
except ImportError:
    torch = None


def configuration(**changes):
    value = json.loads(
        (Path(__file__).resolve().parents[1] / "configs/training/base.json").read_text()
    )
    value.update(changes)
    return value


if torch is not None:

    class PhaseModel(torch.nn.Module):
        """One original scalar on a checkerboard residual over constant LR."""

        def __init__(self):
            super().__init__()
            self.theta = torch.nn.Parameter(torch.tensor(0.0))
            self.calls = 0

        def forward(self, lr):
            self.calls += 1
            base = torch.nn.functional.interpolate(lr, scale_factor=2, mode="nearest")
            phase = torch.tensor([[1.0, -1.0], [-1.0, 1.0]]).repeat(lr.shape[2], lr.shape[3])
            return base + self.theta * phase

    def original_batch(amplitudes=(0.05,), *, height=2, width=3):
        lr = torch.full((len(amplitudes), 3, height, width), 0.4)
        base = torch.nn.functional.interpolate(lr, scale_factor=2, mode="nearest")
        phase = torch.tensor([[1.0, -1.0], [-1.0, 1.0]]).repeat(height, width)
        hr = base + torch.tensor(amplitudes)[:, None, None, None] * phase
        return {"lr": lr, "hr": hr}


class TrainingContractTests(unittest.TestCase):
    def test_exact_signature_and_explicit_safe_configuration(self):
        self.assertEqual(
            str(inspect.signature(train_steps)),
            "(model, optimizer, batches, *, config, start_step=0, stop_requested, on_step)",
        )
        self.assertEqual(configuration()["device"], "cpu")
        self.assertEqual(configuration()["precision"], "fp32")
        self.assertEqual(configuration()["loss"], "mse")
        self.assertLessEqual(configuration()["max_wall_seconds"], 45)

    def test_unsupported_modes_and_invalid_caps_fail_before_data_access(self):
        for key, values in (
            ("device", ("cuda", "mps", "cpu:0", None)),
            ("precision", ("fp16", "bf16", "mixed", "fp64")),
            ("loss", ("l1", None)),
            ("batch_size", (0, -1, True, 1.0)),
            ("accumulation_steps", (0, -1, False, "1")),
            ("max_steps", (-1, True, float("inf"))),
            ("max_wall_seconds", (-1, float("inf"), float("nan"), True, "1")),
        ):
            for value in values:
                with self.subTest(key=key, value=value):
                    with self.assertRaises((ValueError, TypeError)):
                        train_steps(
                            None,
                            None,
                            None,
                            config=configuration(**{key: value}),
                            stop_requested=lambda: False,
                            on_step=lambda event: None,
                        )
        for start in (-1, True, 1.5, 5):
            with self.subTest(start=start), self.assertRaises((ValueError, TypeError)):
                train_steps(
                    None,
                    None,
                    None,
                    config=configuration(),
                    start_step=start,
                    stop_requested=lambda: False,
                    on_step=lambda event: None,
                )
        for config in ({}, configuration(unrecognized=True)):
            with self.assertRaises(ValueError):
                train_steps(
                    None,
                    None,
                    None,
                    config=config,
                    stop_requested=lambda: False,
                    on_step=lambda event: None,
                )

    def test_noop_and_initial_stop_do_not_touch_model_or_data(self):
        for config, start, cancel, status, reason in (
            (configuration(max_steps=0), 0, False, "completed", "max_steps"),
            (configuration(), 4, False, "completed", "max_steps"),
            (configuration(max_wall_seconds=0), 0, False, "interrupted", "max_wall_seconds"),
            (configuration(), 0, True, "interrupted", "stop_requested"),
        ):
            with self.subTest(reason=reason, start=start):
                result = train_steps(
                    None,
                    None,
                    None,
                    config=config,
                    start_step=start,
                    stop_requested=lambda: cancel,
                    on_step=lambda event: None,
                )
                self.assertEqual((result["status"], result["stop_reason"]), (status, reason))
                self.assertEqual(result["completed_steps"], start)
                self.assertEqual(result["steps_this_run"], 0)
                self.assertEqual(result["losses"], [])

    def test_optional_torch_absence_is_explicit(self):
        real_import = builtins.__import__

        def without_torch(name, *args, **kwargs):
            if name == "torch":
                raise ImportError("simulated optional dependency absence")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=without_torch):
            with self.assertRaisesRegex(RuntimeError, "optional PyTorch"):
                train_steps(
                    None,
                    None,
                    None,
                    config=configuration(),
                    stop_requested=lambda: False,
                    on_step=lambda event: None,
                )


@unittest.skipIf(torch is None, "optional CPU PyTorch is unavailable")
class TrainingEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def run_model(
        self,
        batches,
        *,
        model=None,
        optimizer=None,
        config=None,
        start_step=0,
        stop_requested=lambda: False,
        on_step=lambda event: None,
    ):
        model = PhaseModel() if model is None else model
        optimizer = torch.optim.SGD(model.parameters(), lr=0.1) if optimizer is None else optimizer
        result = train_steps(
            model,
            optimizer,
            batches,
            config=configuration() if config is None else config,
            start_step=start_step,
            stop_requested=stop_requested,
            on_step=on_step,
        )
        return model, result

    def test_four_real_updates_match_scalar_recurrence_with_immutable_events(self):
        events = []

        def record(event):
            with self.assertRaises(TypeError):
                event["completed_steps"] = 100
            events.append(dict(event))

        model = PhaseModel().eval()
        model, result = self.run_model(
            itertools.repeat(original_batch()),
            model=model,
            on_step=record,
        )
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["stop_reason"], "max_steps")
        self.assertEqual((result["completed_steps"], result["steps_this_run"]), (4, 4))
        self.assertEqual(model.calls, 4)
        self.assertAlmostEqual(model.theta.item(), 0.05 * (1 - 0.8**4), places=7)
        self.assertGreater(model.theta.item(), 0)
        self.assertTrue(all(math.isfinite(loss) for loss in result["losses"]))
        self.assertTrue(all(a > b for a, b in itertools.pairwise(result["losses"])))
        self.assertEqual([e["completed_steps"] for e in events], [1, 2, 3, 4])
        self.assertEqual([e["loss"] for e in events], result["losses"])
        self.assertTrue(all(e["samples"] == e["accumulation_steps"] == 1 for e in events))
        self.assertIsNone(model.theta.grad)
        self.assertFalse(model.training)
        json.dumps(result, allow_nan=False)

    def test_partial_effective_batch_matches_full_batch_and_analytic_gradient(self):
        batch = original_batch((0.05, 0.1, 0.25))
        events = []
        accumulated, result = self.run_model(
            [batch],
            config=configuration(batch_size=2, accumulation_steps=4, max_steps=1),
            on_step=lambda e: events.append(dict(e)),
        )
        full, reference = self.run_model(
            [batch],
            config=configuration(batch_size=3, max_steps=1),
        )
        self.assertEqual((result["status"], reference["status"]), ("completed", "completed"))
        self.assertAlmostEqual(accumulated.theta.item(), 0.2 * (0.05 + 0.1 + 0.25) / 3, places=7)
        torch.testing.assert_close(accumulated.theta, full.theta, rtol=0, atol=1e-8)
        self.assertAlmostEqual(result["losses"][0], reference["losses"][0], places=8)
        self.assertEqual((events[0]["samples"], events[0]["accumulation_steps"]), (3, 2))
        self.assertEqual(accumulated.calls, 2)

    def test_target_element_weighting_handles_different_spatial_extents(self):
        model, result = self.run_model(
            [original_batch((0.05,), height=1, width=1), original_batch((0.2,), height=2, width=2)],
            config=configuration(accumulation_steps=2, max_steps=1),
        )
        self.assertEqual(result["status"], "completed")
        self.assertAlmostEqual(model.theta.item(), 0.2 * (0.05 + 4 * 0.2) / 5, places=7)

    def test_batch_size_and_accumulation_control_actual_update_count(self):
        events = []
        model, result = self.run_model(
            [original_batch((0.05,) * 5)],
            config=configuration(batch_size=2, accumulation_steps=2, max_steps=4),
            on_step=lambda e: events.append(dict(e)),
        )
        self.assertEqual(
            (result["status"], result["stop_reason"]), ("interrupted", "data_exhausted")
        )
        self.assertEqual(result["completed_steps"], 2)
        self.assertEqual(model.calls, 3)
        self.assertEqual([e["samples"] for e in events], [4, 1])
        self.assertEqual([e["accumulation_steps"] for e in events], [2, 1])
        self.assertAlmostEqual(model.theta.item(), 0.05 * (1 - 0.8**2), places=7)

    def test_resume_absolute_step_target_does_not_consume_extra_batch(self):
        yielded = []

        def source():
            for index in range(3):
                yielded.append(index)
                yield original_batch()

        _, result = self.run_model(source(), start_step=2)
        self.assertEqual((result["completed_steps"], result["steps_this_run"]), (4, 2))
        self.assertEqual(len(result["losses"]), 2)
        self.assertEqual(yielded, [0, 1])

    def test_empty_data_reports_interrupted_and_no_updates(self):
        model, result = self.run_model([])
        self.assertEqual(
            (result["status"], result["stop_reason"]), ("interrupted", "data_exhausted")
        )
        self.assertEqual(result["completed_steps"], 0)
        self.assertEqual(model.theta.item(), 0)

    def test_cancellation_discards_incomplete_accumulation(self):
        model = PhaseModel()
        stopped = False

        def after_backward(gradient):
            nonlocal stopped
            stopped = True
            return gradient

        model.theta.register_hook(after_backward)
        _, result = self.run_model(
            itertools.repeat(original_batch()),
            model=model,
            config=configuration(accumulation_steps=3),
            stop_requested=lambda: stopped,
        )
        self.assertEqual(
            (result["status"], result["stop_reason"]), ("interrupted", "stop_requested")
        )
        self.assertEqual(result["completed_steps"], 0)
        self.assertEqual(model.calls, 1)
        self.assertEqual(model.theta.item(), 0)
        self.assertIsNone(model.theta.grad)

    def test_cancellation_after_update_reports_exact_progress(self):
        events = []
        model, result = self.run_model(
            itertools.repeat(original_batch()),
            stop_requested=lambda: len(events) == 2,
            on_step=events.append,
        )
        self.assertEqual(result["stop_reason"], "stop_requested")
        self.assertEqual(result["completed_steps"], 2)
        self.assertEqual(model.calls, 2)
        self.assertEqual(len(result["losses"]), 2)

    def test_deadline_after_forward_or_backward_prevents_update(self):
        for boundary in ("forward", "backward"):
            with self.subTest(boundary=boundary):
                clock = [0.0]
                model = PhaseModel()
                if boundary == "forward":
                    model.register_forward_hook(lambda *args: clock.__setitem__(0, 1.0))
                else:

                    def finish_backward(gradient):
                        clock[0] = 1.0
                        return gradient

                    model.theta.register_hook(finish_backward)
                with patch("repixel.training.engine.time.monotonic", side_effect=lambda: clock[0]):
                    _, result = self.run_model(
                        [original_batch()],
                        model=model,
                        config=configuration(max_wall_seconds=1),
                    )
                self.assertEqual(result["stop_reason"], "max_wall_seconds")
                self.assertEqual(result["completed_steps"], 0)
                self.assertEqual(model.theta.item(), 0)
                self.assertIsNone(model.theta.grad)

    def test_deadline_after_data_fetch_prevents_forward(self):
        clock = [0.0]

        def delayed_data():
            clock[0] = 1.0
            yield original_batch()

        with patch("repixel.training.engine.time.monotonic", side_effect=lambda: clock[0]):
            model, result = self.run_model(delayed_data(), config=configuration(max_wall_seconds=1))
        self.assertEqual(result["stop_reason"], "max_wall_seconds")
        self.assertEqual(result["completed_steps"], 0)
        self.assertEqual(model.calls, 0)

    def test_deadline_after_optimizer_counts_update_without_starting_callback(self):
        clock, events = [0.0], []
        model = PhaseModel()
        optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
        optimizer.register_step_post_hook(lambda *args: clock.__setitem__(0, 1.0))
        with patch("repixel.training.engine.time.monotonic", side_effect=lambda: clock[0]):
            _, result = self.run_model(
                [original_batch()],
                model=model,
                optimizer=optimizer,
                config=configuration(max_wall_seconds=1),
                on_step=events.append,
            )
        self.assertEqual(result["stop_reason"], "max_wall_seconds")
        self.assertEqual(result["completed_steps"], 1)
        self.assertGreater(model.theta.item(), 0)
        self.assertEqual(events, [])

    def test_callback_failure_preserves_actual_step_count(self):
        def broken_callback(event):
            raise RuntimeError("original tracker fixture failure")

        model, result = self.run_model(itertools.repeat(original_batch()), on_step=broken_callback)
        self.assertEqual((result["status"], result["stop_reason"]), ("failed", "on_step_error"))
        self.assertEqual(result["completed_steps"], 1)
        self.assertEqual(len(result["losses"]), 1)
        self.assertGreater(model.theta.item(), 0)
        self.assertEqual(result["error_type"], "RuntimeError")
        self.assertIsNone(model.theta.grad)

    def test_nonfinite_data_prediction_loss_or_gradient_prevents_optimizer_step(self):
        for boundary in ("data", "prediction", "loss", "gradient"):
            with self.subTest(boundary=boundary):
                model, batch = PhaseModel(), original_batch()
                if boundary == "data":
                    batch["hr"][0, 0, 0, 0] = float("nan")
                elif boundary == "prediction":
                    model.register_forward_hook(lambda module, args, output: output * float("nan"))
                elif boundary == "loss":
                    batch["hr"].fill_(1e30)
                else:
                    model.theta.register_hook(lambda grad: grad * float("inf"))
                _, result = self.run_model([batch], model=model)
                expected = "batch" if boundary == "data" else boundary
                self.assertEqual(result["stop_reason"], f"nonfinite_{expected}")
                self.assertEqual(result["status"], "failed")
                self.assertEqual(result["completed_steps"], 0)
                self.assertEqual(model.theta.item(), 0)
                self.assertIsNone(model.theta.grad)

    def test_nonfinite_model_before_or_after_update_counts_returned_steps(self):
        for before in (True, False):
            with self.subTest(before=before):
                model = PhaseModel()
                optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
                if before:
                    with torch.no_grad():
                        model.theta.fill_(float("nan"))
                else:

                    def corrupt(*args):
                        with torch.no_grad():
                            model.theta.fill_(float("nan"))

                    optimizer.register_step_post_hook(corrupt)
                _, result = self.run_model([original_batch()], model=model, optimizer=optimizer)
                self.assertEqual(
                    (result["status"], result["stop_reason"]), ("failed", "nonfinite_model")
                )
                self.assertEqual(result["completed_steps"], 0 if before else 1)
                self.assertEqual(len(result["losses"]), 0 if before else 1)

    def test_invalid_shapes_dtype_and_optimizer_ownership_fail_explicitly(self):
        for field, value in (
            ("lr", torch.zeros(3, 2, 3)),
            ("lr", torch.zeros(1, 3, 2, 3, dtype=torch.float64)),
            ("hr", torch.zeros(2, 3, 4, 6)),
            ("hr", torch.zeros(1, 3, 3, 6)),
            ("hr", torch.zeros(1, 1, 4, 6)),
        ):
            with self.subTest(field=field, shape=tuple(value.shape)):
                batch = original_batch()
                batch[field] = value
                model, result = self.run_model([batch])
                self.assertEqual(result["status"], "failed")
                self.assertEqual(result["completed_steps"], 0)
                self.assertEqual(model.theta.item(), 0)
                self.assertEqual(result["error_type"], "ValueError")
        model = PhaseModel().double()
        with self.assertRaisesRegex(ValueError, "fp32"):
            self.run_model([original_batch()], model=model)
        model, other = PhaseModel(), PhaseModel()
        with self.assertRaisesRegex(ValueError, "optimizer must own"):
            self.run_model(
                [original_batch()],
                model=model,
                optimizer=torch.optim.SGD(other.parameters(), lr=0.1),
            )


if __name__ == "__main__":
    unittest.main()
