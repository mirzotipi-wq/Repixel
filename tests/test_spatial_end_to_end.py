"""A040 acceptance of the actual original-data CPU spatial pipeline.

One complete benchmark child performs four training invocations and exactly
eight returned Adam updates. All later checks reuse those same checkpoints;
the eight successful inference CLI calls and rejection controls train nothing.
Independent scalar resampling and raw-moment Gaussian11 references do not call
the implementation under test. Tiny fixtures establish plumbing, not quality.
"""

from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from repixel.evaluation.spatial_metrics import SDR_CONTRACT, evaluate_spatial


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("a040_benchmark", ROOT / "benchmarks/spatial.py")
benchmark = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(benchmark)
HAS_TORCH = importlib.util.find_spec("torch") is not None


def _canonical(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def _content(raw, shape):
    header = json.dumps(
        {"dtype": "<f4", "shape": list(shape)}, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(header.encode("utf-8") + b"\n" + raw).hexdigest()


def _array(root, reference):
    return np.frombuffer((root / reference["path"]).read_bytes(), dtype="<f4").reshape(
        reference["shape"]
    )


def _independent_ssim(reference, prediction):
    """Raw weighted moments, unlike production's centered/anchored row method.

    This oracle is deliberately limited to the bounded SDR fixtures here;
    raw-moment subtraction is unsuitable for extreme float32-range images.
    """
    gaussian = np.array([math.exp(-(i * i) / 4.5) for i in range(-5, 6)])
    gaussian /= math.fsum(gaussian)
    kernel = np.outer(gaussian, gaussian)
    x = np.lib.stride_tricks.sliding_window_view(
        reference.astype(np.float64), (11, 11), axis=(1, 2)
    )
    y = np.lib.stride_tricks.sliding_window_view(
        prediction.astype(np.float64), (11, 11), axis=(1, 2)
    )

    def moment(values):
        return np.einsum("...ij,ij->...", values, kernel, optimize=False)

    mean_x, mean_y = moment(x), moment(y)
    variance_x = moment(x * x) - mean_x * mean_x
    variance_y = moment(y * y) - mean_y * mean_y
    covariance = moment(x * y) - mean_x * mean_y
    numerator = (2 * mean_x * mean_y + 0.0001) * (2 * covariance + 0.0009)
    denominator = (mean_x**2 + mean_y**2 + 0.0001) * (variance_x + variance_y + 0.0009)
    values = numerator / denominator
    channels = [math.fsum(channel.ravel()) / channel.size for channel in values]
    return math.fsum(channels) / 3, channels


def _kernel(distance, mode):
    distance = abs(distance)
    if mode == "bilinear":
        return max(0.0, 1.0 - distance)
    if mode == "bicubic":
        if distance < 1:
            return 1.5 * distance**3 - 2.5 * distance**2 + 1
        return -0.5 * distance**3 + 2.5 * distance**2 - 4 * distance + 2 if distance < 2 else 0
    if distance == 0:
        return 1.0
    if distance >= 3:
        return 0.0
    return (
        math.sin(math.pi * distance)
        * math.sin(math.pi * distance / 3)
        / (math.pi**2 * distance**2 / 3)
    )


def _scalar_interpolation(image, scale, mode, channel, y, x):
    radius = {"bilinear": 1, "bicubic": 2, "lanczos3": 3}[mode]

    def taps(index, extent):
        coordinate = (index + 0.5) / scale - 0.5
        first = math.floor(coordinate) - radius + 1
        weights = [(i, _kernel(coordinate - i, mode)) for i in range(first, first + 2 * radius)]
        denominator = math.fsum(weight for _, weight in weights)
        return [(min(max(i, 0), extent - 1), weight / denominator) for i, weight in weights]

    return np.float32(
        math.fsum(
            float(image[channel, iy, ix]) * wy * wx
            for iy, wy in taps(y, image.shape[1])
            for ix, wx in taps(x, image.shape[2])
        )
    )


class IndependentReferenceTests(unittest.TestCase):
    def test_raw_moment_oracle_has_analytic_constant_and_identity_values(self):
        reference = np.full((3, 11, 13), 0.25, dtype=np.float32)
        prediction = np.full_like(reference, 0.5)
        expected = (2 * 0.25 * 0.5 + 0.0001) / (0.25**2 + 0.5**2 + 0.0001)
        self.assertAlmostEqual(_independent_ssim(reference, prediction)[0], expected, places=12)
        self.assertAlmostEqual(_independent_ssim(reference, reference)[0], 1.0, places=12)

    def test_metric_unavailability_domain_and_unclipped_boundaries(self):
        image = np.zeros((3, 10, 12), dtype=np.float32)
        prediction = np.full_like(image, 2.0)
        result = evaluate_spatial(
            image, prediction, reference_contract=SDR_CONTRACT, prediction_contract=SDR_CONTRACT
        )
        self.assertEqual(result["metrics"]["psnr"]["mse"], 4.0)
        self.assertEqual(result["metrics"]["psnr"]["value"], -10 * math.log10(4))
        self.assertEqual(result["preprocessing"]["clipping"], "none")
        self.assertEqual(result["metrics"]["ssim"]["status"], "unavailable")
        self.assertIsNone(result["metrics"]["ssim"]["value"])
        with self.assertRaises(ValueError):
            evaluate_spatial(
                image,
                prediction,
                reference_contract=SDR_CONTRACT,
                prediction_contract=replace(SDR_CONTRACT, color_profile="encoded_srgb"),
            )


@unittest.skipUnless(
    HAS_TORCH, "optional PyTorch unavailable; learned CPU end-to-end path unavailable"
)
class SpatialEndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="repixel-a040-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        cls.output = cls.directory / "benchmark"
        cls.result = benchmark.run_benchmark(
            cls.output, expected_protocol_hash=benchmark.PROTOCOL_SHA256
        )
        if cls.result["status"] != "completed":
            raise AssertionError(json.dumps(cls.result, indent=2))
        cls.manifests = {
            scale: json.loads((cls.output / f"data-s{scale}/manifest.json").read_text())
            for scale in (2, 4)
        }
        cls.evidence = {
            "optimizer_invocations": 4,
            "returned_optimizer_updates": cls.result["actual_returned_optimizer_updates"],
            "training_checks": [],
            "cli_checks": [],
            "cli_rejections": [],
            "independent_metrics": [],
            "baseline_probe_count": 0,
            "source_at_start": benchmark.source_identity(),
        }
        cls.cli_commands = []

    def _record(self, row):
        manifest = self.manifests[row["image"]["scale"]]
        return next(r for r in manifest["records"] if r["sample_id"] == row["image"]["sample_id"])

    def _run_cli(self, command):
        environment = dict(os.environ)
        environment.update(
            PYTHONPATH=str(ROOT / "src"),
            OMP_NUM_THREADS="1",
            MKL_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
        )
        self.cli_commands.append(command)
        return subprocess.run(
            command,
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

    def _cli_command(self, run, output):
        scale, architecture = run["scale"], run["architecture"]
        manifest = self.manifests[scale]
        inputs = {**manifest, "records": [r for r in manifest["records"] if r["split"] == "test"]}
        sample = next(
            r
            for r in inputs["records"]
            if r["generator"]["formula_id"] == "repixel_original_edge_v1"
        )
        inputs_path = self.directory / f"test-only-s{scale}.json"
        config_path = self.directory / f"config-s{scale}-{architecture}.json"
        inputs_path.write_text(json.dumps(inputs))
        config_path.write_text(json.dumps(run["config"]))
        options = {
            "checkpoint": run["summary"]["checkpoint_path"],
            "checkpoint-hash": run["summary"]["checkpoint_hash"],
            "config": str(config_path),
            "config-hash": _canonical(run["config"]),
            "training-manifest": str(self.output / f"data-s{scale}/manifest.json"),
            "training-manifest-hash": _canonical(manifest),
            "protocol-hash": run["summary"]["protocol_hash"],
            "input-manifest": str(inputs_path),
            "input-manifest-hash": _canonical(inputs),
            "input-root": str(self.output / f"data-s{scale}"),
            "sample-id": sample["sample_id"],
            "scale": str(scale),
            "layout": "CHW",
            "color-profile": "linear_srgb_d65_sdr_v1",
            "exposure": "1",
            "output-dir": str(output),
        }
        command = [sys.executable, str(ROOT / "inference/spatial.py")]
        for key, value in options.items():
            command.extend([f"--{key}", value])
        return command, inputs, sample

    def test_original_bytes_split_separation_and_independent_box_degradation(self):
        for scale, manifest in self.manifests.items():
            root = self.output / f"data-s{scale}"
            self.assertEqual(
                {r["split"] for r in manifest["records"]}, {"train", "validation", "test"}
            )
            self.assertEqual(len({r["source_id"] for r in manifest["records"]}), 5)
            self.assertEqual(_canonical(manifest), self.result["manifests"][str(scale)]["sha256"])
            for record in manifest["records"]:
                with self.subTest(scale=scale, sample=record["sample_id"]):
                    source = record["metadata"]["source_manifest"]
                    self.assertEqual(
                        _canonical(source), record["provenance"]["source_manifest_sha256"]
                    )
                    self.assertTrue(record["provenance"]["no_external_assets"])
                    for key in ("lr", "hr"):
                        raw = (root / record[key]["path"]).read_bytes()
                        self.assertEqual(_content(raw, record[key]["shape"]), record[key]["sha256"])
                    lr, hr = _array(root, record["lr"]), _array(root, record["hr"])
                    expected = (
                        hr.astype(np.float64).reshape(3, 12, scale, 16, scale).mean(axis=(2, 4))
                    )
                    np.testing.assert_array_equal(lr, expected.astype(np.float32))

    def test_actual_checkpoint_adam_cursor_head_and_trunk_updates(self):
        import torch
        from repixel.models.spatial import cnn, residual
        from repixel.training.checkpoint import load_checkpoint
        from repixel.training.tracking import read_run

        self.assertEqual(self.result["actual_returned_optimizer_updates"], 8)
        self.assertTrue(self.result["optimizer_update_accounting_complete"])
        self.assertEqual(len(self.result["training_runs"]), 4)
        for run in self.result["training_runs"]:
            with self.subTest(scale=run["scale"], architecture=run["architecture"]):
                summary = run["summary"]
                raw = Path(summary["checkpoint_path"]).read_bytes()
                magic, digest, body = raw.split(b"\n", 2)
                self.assertEqual(magic, b"REPIXEL-CKPT-1")
                self.assertEqual(hashlib.sha256(body).hexdigest(), digest.decode("ascii"))
                self.assertEqual(digest.decode("ascii"), summary["checkpoint_hash"])
                self.assertNotEqual(hashlib.sha256(raw).hexdigest(), summary["checkpoint_hash"])
                payload = load_checkpoint(
                    summary["checkpoint_path"],
                    expected_config_hash=_canonical(run["config"]),
                    expected_manifest_hash=_canonical(self.manifests[run["scale"]]),
                )
                self.assertEqual(payload["completed_steps"], 2)
                self.assertEqual(payload["data_cursor"], {"batch_index": 2, "sample_offset": 0})
                self.assertEqual(summary["result"]["steps_this_run"], 2)
                self.assertEqual(payload["config"], run["config"])
                states = payload["optimizer"]["state"]
                self.assertEqual(len(states), len(payload["model"]))
                self.assertTrue(all(float(s["step"]) == 2 for s in states.values()))
                self.assertTrue(
                    all(bool(torch.isfinite(s["exp_avg"]).all()) for s in states.values())
                )
                self.assertTrue(
                    any(bool(torch.count_nonzero(s["exp_avg"])) for s in states.values())
                )
                with torch.random.fork_rng(devices=[]):
                    torch.manual_seed(run["config"]["seed"])
                    module = cnn if run["architecture"] == "Plain24-R" else residual
                    initial = module.build_model(run["config"]["model"]).state_dict()
                head_keys = [key for key in initial if "head" in key]
                trunk_keys = [key for key in initial if "head" not in key]
                self.assertTrue(head_keys and trunk_keys)
                self.assertTrue(
                    all(not bool(torch.count_nonzero(initial[key])) for key in head_keys)
                )
                changed = [
                    key for key in initial if not torch.equal(initial[key], payload["model"][key])
                ]
                self.assertTrue(set(changed).intersection(head_keys))
                self.assertTrue(set(changed).intersection(trunk_keys))
                tracked = read_run(summary["run_id"])
                self.assertEqual(tracked["events"][-1]["status"], "completed")
                self.assertEqual(
                    tracked["events"][-1]["checkpoint_sha256"], summary["checkpoint_hash"]
                )
                self.evidence["training_checks"].append(
                    {
                        "architecture": run["architecture"],
                        "scale": run["scale"],
                        "checkpoint_body_sha256": summary["checkpoint_hash"],
                        "actual_updates": 2,
                        "adam_state_entries": len(states),
                        "changed_head_tensors": sorted(set(changed).intersection(head_keys)),
                        "changed_trunk_tensors": sorted(set(changed).intersection(trunk_keys)),
                    }
                )

    def test_cli_full_and_tiled_nonconstant_test_only_inputs_all_four_models(self):
        for run in self.result["training_runs"]:
            scale, architecture = run["scale"], run["architecture"]
            predictions, records = [], []
            for tiled in (False, True):
                with self.subTest(architecture=architecture, scale=scale, tiled=tiled):
                    output = (
                        self.directory
                        / f"cli-s{scale}-{architecture}-{'tiles' if tiled else 'full'}"
                    )
                    command, inputs, sample = self._cli_command(run, output)
                    self.assertGreater(
                        np.ptp(_array(self.output / f"data-s{scale}", sample["lr"])), 0
                    )
                    if tiled:
                        command.extend(["--tile-size", "5", "7"])
                    child = self._run_cli(command)
                    self.assertEqual(child.returncode, 0, child.stderr)
                    stdout = json.loads(child.stdout)
                    record = json.loads((output / "result.json").read_text())
                    raw = (output / "prediction.f32").read_bytes()
                    prediction = np.frombuffer(raw, dtype="<f4").reshape(3, 12 * scale, 16 * scale)
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), stdout["output_raw_sha256"])
                    self.assertEqual(
                        hashlib.sha256(raw).hexdigest(), record["output"]["raw_sha256"]
                    )
                    self.assertEqual(
                        _content(raw, prediction.shape), record["output"]["content_sha256"]
                    )
                    self.assertEqual(record["input"]["manifest_sha256"], _canonical(inputs))
                    self.assertNotEqual(
                        record["input"]["manifest_sha256"],
                        record["checkpoint"]["checkpoint_manifest_sha256"],
                    )
                    self.assertEqual(
                        record["checkpoint"]["body_sha256"], run["summary"]["checkpoint_hash"]
                    )
                    self.assertEqual(record["input"]["samples"][0]["split"], "test")
                    self.assertEqual(record["output"]["range_policy"], "unclipped")
                    self.assertEqual(record["execution"]["actual_device"], "cpu")
                    self.assertIsNone(record["execution"]["fallback"])
                    self.assertEqual(
                        record["tiling"]["required_halo_lr"],
                        4 if architecture == "Plain24-R" else 8,
                    )
                    self.assertEqual(record["tiling"]["tile_count"], 9 if tiled else 1)
                    coverage = np.zeros(prediction.shape[1:], dtype=np.uint8)
                    for tile in record["tiling"]["tiles"]:
                        y0, x0, y1, x1 = tile["write_hr_yxyx"]
                        coverage[y0:y1, x0:x1] += 1
                    np.testing.assert_array_equal(coverage, np.ones_like(coverage))
                    predictions.append(prediction)
                    records.append(record)
            row = next(
                r
                for r in self.result["rows"]
                if r["method"] == architecture and r["image"]["sample_id"] == sample["sample_id"]
            )
            benchmark_prediction = _array(self.output, row["output"])
            np.testing.assert_allclose(predictions[0], benchmark_prediction, rtol=2e-6, atol=2e-6)
            np.testing.assert_allclose(predictions[1], predictions[0], rtol=2e-6, atol=2e-6)
            baseline = next(
                r
                for r in self.result["rows"]
                if r["method"] == "bilinear" and r["image"] == row["image"]
            )
            self.assertFalse(
                np.array_equal(predictions[0], _array(self.output, baseline["output"]))
            )
            self.evidence["cli_checks"].append(
                {
                    "architecture": architecture,
                    "scale": scale,
                    "sample_id": sample["sample_id"],
                    "full_raw_sha256": records[0]["output"]["raw_sha256"],
                    "tiled_raw_sha256": records[1]["output"]["raw_sha256"],
                    "input_manifest_sha256": records[0]["input"]["manifest_sha256"],
                    "training_manifest_sha256": records[0]["checkpoint"][
                        "checkpoint_manifest_sha256"
                    ],
                    "maximum_full_vs_benchmark_difference": float(
                        np.max(np.abs(predictions[0] - benchmark_prediction))
                    ),
                    "maximum_tiled_vs_full_difference": float(
                        np.max(np.abs(predictions[1] - predictions[0]))
                    ),
                    "output_minimum": float(predictions[0].min()),
                    "output_maximum": float(predictions[0].max()),
                }
            )

    def test_retained_output_hashes_independent_mse_psnr_and_gaussian11_ssim(self):
        self.assertEqual(len(self.result["rows"]), 20)
        for row in self.result["rows"]:
            with self.subTest(method=row["method"], sample=row["image"]["sample_id"]):
                raw = (self.output / row["output"]["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), row["output"]["raw_sha256"])
                self.assertEqual(
                    _content(raw, row["output"]["shape"]), row["output"]["content_sha256"]
                )
                prediction = _array(self.output, row["output"])
                reference = _array(
                    self.output / f"data-s{row['image']['scale']}", self._record(row)["hr"]
                )
                differences = prediction.astype(np.float64) - reference.astype(np.float64)
                mse = math.fsum(float(v) ** 2 for v in differences.ravel()) / differences.size
                psnr = "infinity" if mse == 0 else -10 * math.log10(mse)
                metric = row["metrics"]["metrics"]
                self.assertTrue(
                    math.isclose(mse, metric["psnr"]["mse"], rel_tol=1e-13, abs_tol=1e-15)
                )
                self.assertAlmostEqual(psnr, metric["psnr"]["value"], places=11)
                ssim, channels = _independent_ssim(reference, prediction)
                self.assertEqual(metric["ssim"]["status"], "ok")
                self.assertAlmostEqual(ssim, metric["ssim"]["value"], delta=2e-12)
                np.testing.assert_allclose(
                    channels, metric["ssim"]["per_channel"], atol=2e-12, rtol=0
                )
                self.assertEqual(row["metrics"]["preprocessing"]["crop_border"], 0)
                self.assertEqual(row["metrics"]["preprocessing"]["clipping"], "none")
                self.evidence["independent_metrics"].append(
                    {
                        "method": row["method"],
                        "scale": row["image"]["scale"],
                        "sample_id": row["image"]["sample_id"],
                        "raw_sha256": row["output"]["raw_sha256"],
                        "mse": mse,
                        "psnr_db": psnr,
                        "ssim": ssim,
                        "ssim_absolute_difference": abs(ssim - metric["ssim"]["value"]),
                    }
                )

    def test_direct_scalar_baseline_border_and_edge_probes(self):
        for row in self.result["rows"]:
            if row["kind"] != "interpolation":
                continue
            scale, mode = row["image"]["scale"], row["method"]
            source = _array(self.output / f"data-s{scale}", self._record(row)["lr"])
            output = _array(self.output, row["output"])
            height, width = output.shape[1:]
            probes = (
                (0, 0),
                (1, width - 1),
                (height - 1, 0),
                (height - 1, width - 1),
                (height // 2, width // 2 - 1),
                (height // 2 + 1, width // 2 + 1),
            )
            for channel in range(3):
                for y, x in probes:
                    with self.subTest(
                        mode=mode,
                        scale=scale,
                        sample=row["image"]["sample_id"],
                        channel=channel,
                        y=y,
                        x=x,
                    ):
                        expected = _scalar_interpolation(source, scale, mode, channel, y, x)
                        self.assertAlmostEqual(
                            float(output[channel, y, x]), float(expected), delta=2e-7
                        )
                        self.evidence["baseline_probe_count"] += 1

    def test_real_checkpoint_input_and_cli_identity_rejections(self):
        from repixel.inference.spatial import load_raw_input, load_spatial_checkpoint

        run = self.result["training_runs"][0]
        scale, manifest = run["scale"], self.manifests[run["scale"]]
        arguments = {
            "expected_config": run["config"],
            "expected_manifest": manifest,
            "expected_protocol_hash": run["summary"]["protocol_hash"],
            "expected_checkpoint_hash": run["summary"]["checkpoint_hash"],
        }
        with self.assertRaisesRegex(ValueError, "body differs"):
            load_spatial_checkpoint(
                run["summary"]["checkpoint_path"],
                **{**arguments, "expected_checkpoint_hash": run["checkpoint_file_sha256"]},
            )
        with self.assertRaisesRegex(ValueError, "CPU|cpu"):
            load_spatial_checkpoint(run["summary"]["checkpoint_path"], **arguments, device="cuda")
        corrupted = self.directory / "corrupt.rpx"
        raw = bytearray(Path(run["summary"]["checkpoint_path"]).read_bytes())
        raw[-1] ^= 1
        corrupted.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "body differs"):
            load_spatial_checkpoint(corrupted, **arguments)
        command, _, sample = self._cli_command(run, self.directory / "must-not-exist")
        for name, value, reason in (
            ("--checkpoint-hash", run["checkpoint_file_sha256"], "body differs"),
            ("--color-profile", "encoded_srgb", "color profile"),
        ):
            rejected = list(command)
            rejected[rejected.index(name) + 1] = value
            child = self._run_cli(rejected)
            self.assertEqual(child.returncode, 2)
            self.assertEqual(child.stdout, "")
            error = json.loads(child.stderr)
            self.assertEqual(error["status"], "failed")
            self.assertIn(reason, error["error"])
            self.assertFalse((self.directory / "must-not-exist").exists())
            self.evidence["cli_rejections"].append(
                {"argument": name, "returncode": child.returncode, "error": error}
            )
        corrupt_data = self.directory / "corrupt-data"
        corrupt_data.mkdir()
        original = bytearray((self.output / f"data-s{scale}" / sample["lr"]["path"]).read_bytes())
        original[-1] ^= 1
        (corrupt_data / sample["lr"]["path"]).write_bytes(original)
        with self.assertRaisesRegex(ValueError, "content hash mismatch"):
            load_raw_input(
                corrupt_data,
                manifest,
                expected_manifest_hash=_canonical(manifest),
                sample_id=sample["sample_id"],
                scale=scale,
            )

    def test_missing_capabilities_and_mismatched_comparisons_remain_explicit(self):
        from repixel.evaluation.perceptual import measure_lpips

        result = self.result
        self.assertFalse(any(result["claims"].values()))
        self.assertEqual(result["capabilities"]["gpu"]["status"], "not_executed")
        self.assertEqual(result["capabilities"]["memory"]["status"], "unavailable")
        self.assertFalse(result["capabilities"]["lpips"]["available"])
        self.assertIsNone(result["capabilities"]["lpips"]["value"])
        row = next(r for r in result["rows"] if r["image"]["scale"] == 4 and r["kind"] == "neural")
        reference = _array(self.output / "data-s4", self._record(row)["hr"])
        prediction = _array(self.output, row["output"])
        lpips = measure_lpips(
            reference,
            prediction,
            reference_contract=SDR_CONTRACT,
            prediction_contract=SDR_CONTRACT,
            overshoot="clip",
        )
        self.assertEqual(lpips["status"], "unavailable")
        self.assertEqual(lpips["reason"], "approved_weights_missing")
        self.assertIsNone(lpips["value"])
        self.assertFalse(lpips["preprocessing"]["transformation_applied"])
        self.evidence["lpips"] = lpips
        baseline = next(
            r for r in result["rows"] if r["method"] == "bilinear" and r["image"] == row["image"]
        )
        comparison = benchmark.comparison_status(row, baseline)
        self.assertTrue(comparison["distortion_comparable"])
        self.assertFalse(comparison["latency_comparable"])
        self.assertFalse(comparison["superiority_claim_allowed"])
        mismatched = deepcopy(row)
        mismatched["evaluation"]["crop_border"] = 1
        self.assertFalse(benchmark.comparison_status(row, mismatched)["distortion_comparable"])
        for path, digest in result["source"]["code_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
