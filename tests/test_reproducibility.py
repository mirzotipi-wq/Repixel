"""Original CPU optimizer checks; no GPU, external data or quality benchmark."""

import builtins
import hashlib
import importlib.util
import inspect
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from repixel.training.reproducibility import configure_cpu


ROOT = Path(__file__).resolve().parents[1]
CPU_AVAILABLE = all(importlib.util.find_spec(name) is not None for name in ("numpy", "torch"))
ATOL = 1e-8


def presets():
    return json.loads((ROOT / "configs/training/resource_presets.json").read_text())


def _seeded_training_run():
    import numpy as np
    import torch

    from repixel.training.engine import train_steps

    preset = presets()["presets"]["cpu_smoke"]
    environment = configure_cpu(**preset["reproducibility"])
    samples = [random.random(), float(np.random.random()), float(torch.rand(()))]

    class PhaseModel(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.theta = torch.nn.Parameter(torch.rand(()) * 0.01)

        def forward(self, lr):
            base = torch.nn.functional.interpolate(lr, scale_factor=2, mode="nearest")
            phase = torch.tensor([[1.0, -1.0], [-1.0, 1.0]]).repeat(2, 3)
            return base + self.theta * phase

    model = PhaseModel()
    initial = float(model.theta.detach())
    batches = []
    for _ in range(4):
        lr = torch.full((1, 3, 2, 3), random.uniform(0.3, 0.5))
        base = torch.nn.functional.interpolate(lr, scale_factor=2, mode="nearest")
        phase = torch.tensor([[1.0, -1.0], [-1.0, 1.0]]).repeat(2, 3)
        hr = base + float(np.random.uniform(0.04, 0.06)) * phase
        batches.append({"lr": lr, "hr": hr})
    data_hash = hashlib.sha256(
        b"".join(batch[key].numpy().tobytes() for batch in batches for key in ("lr", "hr"))
    ).hexdigest()
    optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
    updates, events = [], []
    optimizer.register_step_post_hook(lambda *args: updates.append(float(model.theta.detach())))
    result = train_steps(
        model,
        optimizer,
        batches,
        config=preset["engine_config"],
        stop_requested=lambda: False,
        on_step=lambda event: events.append(dict(event)),
    )
    return {
        "fixture": "A029-seeded-original-phase-v1 (not P0)",
        "environment": environment,
        "engine_config": preset["engine_config"],
        "rng_samples": samples,
        "data_sha256": data_hash,
        "initial_parameter": initial,
        "final_parameter": float(model.theta.detach()),
        "optimizer_updates": updates,
        "callback_steps": [event["completed_steps"] for event in events],
        "result": result,
    }


def _runtime_controls_probe():
    import numpy as np
    import torch

    # Exercise an already fixed inter-op pool, including when fixed by a caller.
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True, warn_only=True)
    before_hash = hash("A029 startup hash property")
    with (
        patch.dict(os.environ, {"PYTHONHASHSEED": "918"}),
        patch("torch.manual_seed", side_effect=AssertionError("all-device seed was called")),
        patch("torch.cuda.manual_seed_all", side_effect=AssertionError("GPU seed was called")),
    ):
        record = configure_cpu(29)
        assert record["actual"] == {
            "intra_op_threads": 1,
            "inter_op_threads": 1,
            "deterministic_algorithms": True,
            "deterministic_warn_only": False,
        }
        first = [random.random(), float(np.random.random()), float(torch.rand(()))]
        torch.set_num_threads(2)
        again = configure_cpu(29)
        second = [random.random(), float(np.random.random()), float(torch.rand(()))]
        assert first == second
        assert again["actual"] == record["actual"]
        assert os.environ["PYTHONHASHSEED"] == "918"
        assert hash("A029 startup hash property") == before_hash
        assert record["python_hash_seed"]["effective_seed"] is None
        assert record["python_hash_seed"]["environment_value"] == "918"
        configure_cpu(30)
        assert [random.random(), float(np.random.random()), float(torch.rand(()))] != first
        states = (random.getstate(), np.random.get_state(), torch.get_rng_state())
        try:
            configure_cpu(123, threads=2, deterministic=False)
        except RuntimeError as error:
            failure = str(error)
            assert "inter-op" in failure and "new process" in failure
        else:
            raise AssertionError("changing the fixed inter-op setting succeeded")
        assert random.getstate() == states[0]
        assert all(np.array_equal(a, b) for a, b in zip(np.random.get_state(), states[1]))
        assert torch.equal(torch.get_rng_state(), states[2])
        assert torch.get_num_threads() == torch.get_num_interop_threads() == 1
        assert torch.are_deterministic_algorithms_enabled()
        disabled = configure_cpu(29, deterministic=False)
        assert not disabled["actual"]["deterministic_algorithms"]
        assert not disabled["actual"]["deterministic_warn_only"]
        for seed in (0, 2**32 - 1):
            assert configure_cpu(seed)["torch_cpu_initial_seed"] == seed
    return {"passed": True, "record": record, "rejected_change": failure}


def isolated_probe(function):
    environment = {
        **os.environ,
        **presets()["presets"]["cpu_smoke"]["startup_environment"],
        "PYTHONPATH": str(ROOT / "src"),
    }
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json, runpy, sys; "
            "print(json.dumps(runpy.run_path(sys.argv[1])[sys.argv[2]](), allow_nan=False))",
            str(Path(__file__).resolve()),
            function,
        ],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    return json.loads(completed.stdout)


class ReproducibilityContractTests(unittest.TestCase):
    def test_signature_and_lazy_import_without_site_packages(self):
        self.assertEqual(
            str(inspect.signature(configure_cpu)),
            "(seed, *, threads=1, deterministic=True)",
        )
        completed = subprocess.run(
            [
                sys.executable,
                "-S",
                "-c",
                "import sys; from repixel.training.reproducibility import configure_cpu; "
                "assert 'numpy' not in sys.modules and 'torch' not in sys.modules",
            ],
            env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_invalid_inputs_fail_before_imports_or_rng_mutation(self):
        state = random.getstate()
        real_import = builtins.__import__

        def no_dependencies(name, *args, **kwargs):
            if name in {"numpy", "torch"}:
                raise AssertionError("invalid configuration imported a runtime dependency")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=no_dependencies):
            for seed in (-1, 2**32, True, 1.5, "29", None):
                with self.subTest(seed=seed), self.assertRaises((TypeError, ValueError)):
                    configure_cpu(seed)
            for threads in (0, -1, 65, 2**31, True, 1.5, "1", None):
                with self.subTest(threads=threads), self.assertRaises((TypeError, ValueError)):
                    configure_cpu(29, threads=threads)
            for deterministic in (0, 1, "true", None):
                with self.subTest(deterministic=deterministic), self.assertRaises(TypeError):
                    configure_cpu(29, deterministic=deterministic)
        self.assertEqual(random.getstate(), state)

    def test_missing_dependencies_are_explicit_before_mutation(self):
        real_import = builtins.__import__
        for missing, message in (("numpy", "requires NumPy"), ("torch", "optional PyTorch")):
            state = random.getstate()

            def without_dependency(name, *args, **kwargs):
                if name == missing:
                    raise ImportError("simulated missing optional runtime")
                if name in {"numpy", "torch"}:
                    return SimpleNamespace()
                return real_import(name, *args, **kwargs)

            with self.subTest(missing=missing):
                with patch("builtins.__import__", side_effect=without_dependency):
                    with self.assertRaisesRegex(RuntimeError, message):
                        configure_cpu(29)
                self.assertEqual(random.getstate(), state)

    def test_cpu_preset_is_the_only_enabled_engine_recipe(self):
        value = presets()
        self.assertEqual(value["default"], "cpu_smoke")
        cpu = value["presets"][value["default"]]
        self.assertTrue(cpu["enabled"] and cpu["supported_by_current_engine"])
        self.assertEqual(
            cpu["engine_config"], json.loads((ROOT / "configs/training/base.json").read_text())
        )
        self.assertEqual(cpu["data_loader_workers"], 0)
        self.assertIsNone(cpu["memory"]["measured_peak_rss_bytes"])
        for name, preset in value["presets"].items():
            if name == "cpu_smoke":
                continue
            with self.subTest(preset=name):
                self.assertFalse(preset["enabled"] or preset["supported_by_current_engine"])
                self.assertTrue(preset["requires_explicit_authorization"])
                self.assertIsNone(preset["engine_config"])
                self.assertEqual(preset["memory_status"], "estimated_unmeasured")
                self.assertIsNone(preset["measured_peak_vram_bytes"])
                self.assertIsNone(preset["estimated_total_peak_vram_bytes"])
                proposal = preset["proposal"]
                estimate = 16 * 21328 + 4 * proposal["batch_size"] * proposal[
                    "lr_patch_size"
                ] ** 2 * (8 * 16 + 4 * 3 * 4**2)
                self.assertEqual(preset["estimated_tensor_bytes"], estimate)
                self.assertLess(
                    preset["planning_working_budget_bytes"], preset["device_capacity_bytes"]
                )


@unittest.skipUnless(CPU_AVAILABLE, "optional CPU PyTorch/NumPy is unavailable")
class ReproducibilityRuntimeTests(unittest.TestCase):
    def test_actual_controls_repeated_configuration_and_locked_interop(self):
        evidence = isolated_probe("_runtime_controls_probe")
        self.assertTrue(evidence["passed"])
        self.assertFalse(evidence["record"]["gpu"]["configured"])
        self.assertEqual(evidence["record"]["device"], "cpu")

    def test_two_independent_seeded_cpu_runs_perform_matching_real_updates(self):
        first = isolated_probe("_seeded_training_run")
        second = isolated_probe("_seeded_training_run")
        self.assertEqual(first["rng_samples"], second["rng_samples"])
        self.assertEqual(first["data_sha256"], second["data_sha256"])
        differences = []
        for run in (first, second):
            self.assertEqual(run["result"]["status"], "completed")
            self.assertEqual(run["result"]["steps_this_run"], 4)
            self.assertEqual(run["callback_steps"], [1, 2, 3, 4])
            self.assertEqual(len(run["optimizer_updates"]), 4)
            self.assertNotEqual(run["initial_parameter"], run["final_parameter"])
            self.assertTrue(all(math.isfinite(loss) for loss in run["result"]["losses"]))
        for field in ("initial_parameter", "final_parameter"):
            differences.append(abs(first[field] - second[field]))
        for left, right in zip(
            first["result"]["losses"] + first["optimizer_updates"],
            second["result"]["losses"] + second["optimizer_updates"],
            strict=True,
        ):
            differences.append(abs(left - right))
        self.assertLessEqual(max(differences), ATOL)
        print(
            "A029_REPRODUCIBILITY_EVIDENCE="
            + json.dumps(
                {
                    "atol": ATOL,
                    "rtol": 0,
                    "max_abs_difference": max(differences),
                    "runs": [first, second],
                },
                allow_nan=False,
            )
        )


if __name__ == "__main__":
    unittest.main()
