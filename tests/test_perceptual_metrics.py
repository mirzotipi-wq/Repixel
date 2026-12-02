"""Original adapter fixtures and test doubles; no pretrained LPIPS measurement.

No external weights/images or provider installations are used. A dummy module's
constant sentinel checks wiring only. Its values are never reference LPIPS scores.
"""

from contextlib import ExitStack
from dataclasses import replace
from decimal import Decimal, localcontext
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from repixel.evaluation import perceptual as metric

try:
    import numpy as np
    from repixel.evaluation.spatial_metrics import SDR_CONTRACT
except ImportError:
    np = None

try:
    import torch
except ImportError:
    torch = None


VERSIONS = {name: "original-test-double" for name in metric._PACKAGES}
VERSIONS["lpips"] = "0.1.4"
TEST_SHAPES = {"sentinel": (1,)}


def declaration(body):
    """Structurally valid TEST ONLY declaration; never an upstream approval."""
    artifact = {
        "artifact_id": "ORIGINAL_TEST_DOUBLE_NOT_PRETRAINED_WEIGHTS",
        "source_url": "test-only:generated-one-element-sentinel",
        "license": "Apache-2.0",
        "license_evidence": "test-only:original-repixel-fixture",
        "attribution": "RePixel A036 original test double; no perceptual meaning",
        "sha256": hashlib.sha256(body).hexdigest(),
        "byte_size": len(body),
    }
    return {
        **artifact,
        "schema_version": 1,
        "format": metric.WEIGHT_FORMAT,
        "sources": [
            {**artifact, "role": "backbone", "artifact_id": "torchvision.alexnet.IMAGENET1K_V1"},
            {**artifact, "role": "calibration", "artifact_id": "lpips.alex.v0.1"},
        ],
        "approval": {
            "status": "approved",
            "intended_use": "local_perceptual_evaluation",
            "artifact_sha256": artifact["sha256"],
            "reviewer": "TEST_DOUBLE_NOT_AN_APPROVER",
            "review_reference": "test-only:does-not-authorize-real-provider-use",
        },
        "construction": {
            "recipe": metric.CONSTRUCTION,
            "review_reference": "test-only:original-adapter-call-contract",
            "runtime_versions": VERSIONS.copy(),
            "source_sha256": {path: "a" * 64 for path in metric._SOURCE_FILES},
        },
    }


def manifest_digest(manifest):
    return hashlib.sha256(
        json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def pair(height=32, width=32):
    reference = (np.arange(3 * height * width).reshape(3, height, width) % 19 / 18).astype("<f4")
    return reference, reference.copy()


def measure(reference, prediction, **kwargs):
    return metric.measure_lpips(
        reference,
        prediction,
        reference_contract=SDR_CONTRACT,
        prediction_contract=SDR_CONTRACT,
        **kwargs,
    )


class AvailabilityTests(unittest.TestCase):
    def test_standard_library_import_and_no_dependency_import(self):
        source = str(Path(__file__).resolve().parents[1] / "src")
        code = (
            "import sys,json;sys.path.insert(0,sys.argv[1]);"
            "from repixel.evaluation.perceptual import perceptual_availability;"
            "r=perceptual_availability();"
            "assert not any(x in sys.modules for x in ('numpy','torch','torchvision','lpips'));"
            "assert r['value'] is None and not r['available'];"
            "print(json.dumps(r,allow_nan=False))"
        )
        result = subprocess.run(
            [sys.executable, "-S", "-c", code, source],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(json.loads(result.stdout)["reason"], "approved_weights_missing")

    def test_real_environment_has_no_approved_metric_or_weights(self):
        with patch.object(
            metric.importlib, "import_module", side_effect=AssertionError("no import")
        ):
            record = metric.perceptual_availability()
        self.assertFalse(record["available"])
        self.assertIsNone(record["value"])
        self.assertEqual(record["status"], "unavailable")
        self.assertEqual(
            record["protocol"]["repository_weight_policy"], "no_approved_pretrained_artifacts"
        )
        self.assertEqual(record["metric"]["version"], "0.1")
        self.assertEqual(record["metric"]["required_package_version"], "0.1.4")
        self.assertEqual(record["metric"]["network"], "alex")
        self.assertIn("not_perceptual_validity", record["metric"]["interpretation"])
        json.dumps(record, allow_nan=False)

    def test_caller_approved_field_cannot_override_repository_policy(self):
        weights = metric.LocalLPIPSWeights("does-not-exist.npz", declaration(b"original fixture"))
        with patch.object(
            metric.importlib, "import_module", side_effect=AssertionError("no import")
        ):
            record = metric.perceptual_availability(weights=weights)
        self.assertEqual(record["reason"], "artifact_not_approved_in_repository_register")
        self.assertFalse(record["weights"]["verified"])
        self.assertIsNone(record["value"])

    def test_malformed_provenance_fails_closed(self):
        for change, reason in (
            ({"format": "pickle"}, "unsupported_weight_format"),
            ({"sha256": "wrong"}, "invalid_weights_provenance"),
            ({"byte_size": True}, "invalid_weights_provenance"),
            ({"schema_version": True}, "invalid_weights_provenance"),
            ({"approval": {"status": "approved"}}, "weights_not_approved_for_evaluation"),
            ({"sources": []}, "incomplete_weight_source_provenance"),
            ({"construction": {}}, "missing_no_download_construction_review"),
            ({"unknown": float("nan")}, "invalid_weights_provenance"),
        ):
            with self.subTest(change=change):
                manifest = {**declaration(b"original"), **change}
                record = metric.perceptual_availability(
                    weights=metric.LocalLPIPSWeights("x", manifest)
                )
                self.assertEqual(record["reason"], reason)
                self.assertIsNone(record["value"])
                json.dumps(record, allow_nan=False)

    def test_missing_dependencies_are_recorded_without_import(self):
        manifest = declaration(b"original")
        versions = {**VERSIONS, "lpips": None, "torchvision": None}
        with (
            patch.object(metric, "_APPROVED_MANIFEST_SHA256", {manifest_digest(manifest)}),
            patch.object(metric, "_versions", return_value=versions),
            patch.object(
                metric.importlib, "import_module", side_effect=AssertionError("no import")
            ),
        ):
            record = metric.perceptual_availability(weights=metric.LocalLPIPSWeights("x", manifest))
        self.assertEqual(record["reason"], "missing_optional_dependencies")
        self.assertEqual(record["missing_dependencies"], ["torchvision", "lpips"])

    def test_local_file_boundaries_reject_remote_symlink_and_fifo(self):
        with tempfile.TemporaryDirectory(prefix="repixel-a036-file-") as directory:
            root = Path(directory)
            ordinary = root / "original.bin"
            ordinary.write_bytes(b"original")
            (root / "link").symlink_to(ordinary)
            os.mkfifo(root / "fifo")
            for path in ("https://example.invalid/weights", root / "link", root / "fifo", root):
                with self.subTest(path=path), self.assertRaises(metric._Unavailable):
                    metric._local_bytes(path, 100)
            with self.assertRaisesRegex(metric._Unavailable, "size_or_type"):
                metric._local_bytes(ordinary, 2)
            self.assertEqual(metric._local_bytes(ordinary, 100), b"original")

    def test_reviewed_source_hash_and_runtime_binding(self):
        manifest = declaration(b"original")
        with tempfile.TemporaryDirectory(prefix="repixel-a036-source-") as directory:
            root = Path(directory)
            for relative in metric._SOURCE_FILES:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"# Original test source; not upstream code.\n")
                manifest["construction"]["source_sha256"][relative] = hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
            with patch.object(
                metric.metadata,
                "distribution",
                return_value=SimpleNamespace(locate_file=lambda value: root / value),
            ):
                metric._verify_provider_sources(manifest, VERSIONS)
                with self.assertRaisesRegex(metric._Unavailable, "runtime_versions"):
                    metric._verify_provider_sources(manifest, {**VERSIONS, "torch": "different"})
                (root / "lpips/lpips.py").write_text("# Changed original fixture\n")
                with self.assertRaisesRegex(metric._Unavailable, "source_hash_mismatch"):
                    metric._verify_provider_sources(manifest, VERSIONS)


@unittest.skipIf(np is None, "optional NumPy unavailable")
class ContainerAndInputTests(unittest.TestCase):
    def test_unknown_keys_reject_before_numpy_allocation(self):
        body = io.BytesIO()
        np.savez(body, malicious_unknown=np.zeros(1, dtype="<f4"))
        with patch.object(np, "load", side_effect=AssertionError("must reject before allocation")):
            with self.assertRaisesRegex(metric._Unavailable, "invalid_weight_archive"):
                metric._npz_state(body.getvalue(), np)

    def test_array_headers_reject_wrong_shape_dtype_nonfinite_and_compression(self):
        for array, compressed in (
            (np.zeros(2, dtype="<f4"), False),
            (np.zeros(1, dtype=np.float64), False),
            (np.array([np.nan], dtype="<f4"), False),
            (np.array([object()], dtype=object), False),
            (np.zeros(1, dtype="<f4"), True),
        ):
            with self.subTest(dtype=str(array.dtype), compressed=compressed):
                body = io.BytesIO()
                (np.savez_compressed if compressed else np.savez)(body, sentinel=array)
                with (
                    patch.object(metric, "_STATE_SHAPES", TEST_SHAPES),
                    self.assertRaises(metric._Unavailable),
                ):
                    metric._npz_state(body.getvalue(), np)

    def test_forged_huge_header_and_duplicate_members_reject_before_allocation(self):
        array = io.BytesIO()
        np.lib.format.write_array_header_1_0(
            array, {"descr": "<f4", "fortran_order": False, "shape": (10**12,)}
        )
        body = io.BytesIO()
        with zipfile.ZipFile(body, "w") as archive:
            archive.writestr("sentinel.npy", array.getvalue())
        with (
            patch.object(metric, "_STATE_SHAPES", TEST_SHAPES),
            patch.object(np, "load", side_effect=AssertionError("must reject before allocation")),
            self.assertRaisesRegex(metric._Unavailable, "invalid_weight_array"),
        ):
            metric._npz_state(body.getvalue(), np)
        valid = io.BytesIO()
        np.save(valid, np.zeros(1, dtype="<f4"), allow_pickle=False)
        body = io.BytesIO()
        with zipfile.ZipFile(body, "w") as archive:
            archive.writestr("sentinel.npy", valid.getvalue())
            with self.assertWarns(UserWarning):
                archive.writestr("sentinel.npy", valid.getvalue())
        with (
            patch.object(metric, "_STATE_SHAPES", TEST_SHAPES),
            self.assertRaisesRegex(metric._Unavailable, "invalid_weight_archive"),
        ):
            metric._npz_state(body.getvalue(), np)

    def test_valid_original_test_container_is_pickle_free(self):
        body = io.BytesIO()
        np.savez(body, sentinel=np.array([0.125], dtype="<f4"))
        with patch.object(metric, "_STATE_SHAPES", TEST_SHAPES):
            state = metric._npz_state(body.getvalue(), np)
        self.assertEqual(float(state["sentinel"][0]), 0.125)

    def test_overshoot_default_is_unavailable_and_never_clips(self):
        reference, prediction = pair()
        prediction[0, 4, 4] = -0.25
        prediction[1, 8, 8] = 1.25
        before = prediction.copy()
        with patch.object(metric, "_load", side_effect=AssertionError("no provider load")):
            record = measure(reference, prediction)
        self.assertEqual(record["reason"], "prediction_outside_provider_range")
        self.assertEqual(record["preprocessing"]["actual_clipped_value_count"], 0)
        self.assertEqual(record["preprocessing"]["prediction_values_requiring_clipping"], 2)
        np.testing.assert_array_equal(prediction, before)

    def test_a035_image_contracts_and_whole_input_validation_are_preserved(self):
        reference, prediction = pair(36, 36)
        for contract in (
            replace(SDR_CONTRACT, color_profile="encoded_srgb"),
            replace(SDR_CONTRACT, channel_order="BGR"),
            replace(SDR_CONTRACT, data_range=(0.0, 255.0)),
            replace(SDR_CONTRACT, exposure=2.0),
        ):
            with self.subTest(contract=contract), self.assertRaises((TypeError, ValueError)):
                metric.measure_lpips(
                    reference,
                    prediction,
                    reference_contract=contract,
                    prediction_contract=SDR_CONTRACT,
                )
        for value in (np.nan, np.inf, -0.1, 1.1):
            broken = reference.copy()
            broken[0, 0, 0] = value
            with self.subTest(reference=value), self.assertRaises(ValueError):
                measure(broken, prediction, crop_border=2)
        broken = prediction.copy()
        broken[0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            measure(reference, broken, crop_border=2)
        for bad in (reference.astype(np.float64), reference[:, :-1], reference[0]):
            with self.subTest(shape=bad.shape), self.assertRaises((ValueError, TypeError)):
                measure(reference, bad)
        for border in (True, 1.5, -1, 18):
            with self.subTest(crop=border), self.assertRaises((ValueError, TypeError)):
                measure(reference, prediction, crop_border=border)
        with self.assertRaises(ValueError):
            measure(reference, prediction, overshoot="silent")

    def test_small_geometry_and_resource_limits_never_resize(self):
        for reference, prediction, reason in (
            (*pair(31, 32), "retained_image_smaller_than_32x32"),
            (*pair(256, 257), "input_exceeds_resource_limit"),
            (*pair(32, 513), "input_exceeds_resource_limit"),
        ):
            with (
                self.subTest(reason=reason),
                patch.object(metric, "_load", side_effect=AssertionError("no load")),
            ):
                record = measure(reference, prediction)
            self.assertEqual(record["reason"], reason)
            self.assertEqual(record["protocol"]["resize"], "none")
            self.assertIsNone(record["value"])


@unittest.skipIf(np is None or torch is None, "optional NumPy/PyTorch unavailable")
class OriginalProviderDoubleTests(unittest.TestCase):
    """The sentinel outputs below are call-contract fixtures, NEVER LPIPS scores."""

    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        directory = self.stack.enter_context(
            tempfile.TemporaryDirectory(prefix="repixel-a036-double-")
        )
        self.path = Path(directory) / "original-test-double.npz"
        np.savez(self.path, sentinel=np.array([0.125], dtype="<f4"))
        self.manifest = declaration(self.path.read_bytes())
        self.weights = metric.LocalLPIPSWeights(self.path, self.manifest)
        self.calls = []
        self.output = 0.375  # Original sentinel, not a measured distance.
        owner = self

        class OriginalDouble(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.sentinel = torch.nn.Parameter(torch.rand(1))

            def forward(self, reference, prediction, *, normalize):
                owner.calls.append(
                    (reference.clone(), prediction.clone(), normalize, self.training)
                )
                if isinstance(owner.output, Exception):
                    raise owner.output
                return self.sentinel.new_tensor(owner.output)

        self.factory_options = []

        def factory(**options):
            self.factory_options.append(options)
            self.model = OriginalDouble()
            return self.model

        def importer(name):
            return {"numpy": np, "torch": torch, "lpips": SimpleNamespace(LPIPS=factory)}[name]

        for target, value in (
            ("_versions", lambda: VERSIONS.copy()),
            ("_APPROVED_MANIFEST_SHA256", {manifest_digest(self.manifest)}),
            ("_STATE_SHAPES", TEST_SHAPES),
            ("_verify_provider_sources", lambda *_: None),
        ):
            self.stack.enter_context(patch.object(metric, target, value))
        self.stack.enter_context(
            patch.object(metric.importlib, "import_module", side_effect=importer)
        )

    def test_no_download_flags_cpu_fp32_frozen_eval_and_rng_preservation(self):
        before = torch.get_rng_state().clone()
        with torch.device("meta"):
            record = metric.perceptual_availability(weights=self.weights)
            self.assertEqual(torch.empty(0).device.type, "meta")
        self.assertEqual(record["status"], "available")
        self.assertIsNone(record["value"])
        self.assertEqual(record["reason"], "measurement_not_requested")
        torch.testing.assert_close(before, torch.get_rng_state(), rtol=0, atol=0)
        self.assertEqual(self.model.sentinel.device.type, "cpu")
        self.assertEqual(self.model.sentinel.dtype, torch.float32)
        self.assertFalse(self.model.sentinel.requires_grad)
        self.assertFalse(self.model.training)
        self.assertEqual(float(self.model.sentinel.item()), 0.125)
        self.assertEqual(
            self.factory_options,
            [
                {
                    "pretrained": False,
                    "net": "alex",
                    "version": "0.1",
                    "lpips": True,
                    "spatial": False,
                    "pnet_rand": True,
                    "pnet_tune": False,
                    "use_dropout": True,
                    "model_path": None,
                    "eval_mode": True,
                    "verbose": False,
                }
            ],
        )

    def test_non_fp32_default_is_explicitly_unavailable_without_global_mutation(self):
        original = torch.get_default_dtype()
        try:
            torch.set_default_dtype(torch.float64)
            record = metric.perceptual_availability(weights=self.weights)
            self.assertEqual(torch.get_default_dtype(), torch.float64)
        finally:
            torch.set_default_dtype(original)
        self.assertEqual(record["reason"], "global_default_dtype_not_float32")
        self.assertEqual(self.factory_options, [])

    def test_scalar_decimal_normalization_oracle_and_readonly_strided_input(self):
        samples = np.array([0, 0.0031308, 0.18, 0.5, 1], dtype="<f4")
        reference = np.resize(samples, (3, 32, 64))[:, :, ::-2]
        prediction = reference.copy()
        reference.flags.writeable = False
        prediction.flags.writeable = False
        record = measure(reference, prediction, weights=self.weights)
        captured = self.calls[0]
        with localcontext() as context:
            context.prec = 60
            expected = []
            for sample in reference.flat:
                value = Decimal.from_float(float(sample))
                encoded = (
                    Decimal("12.92") * value
                    if value <= Decimal("0.0031308")
                    else Decimal("1.055") * value ** (Decimal(1) / Decimal("2.4"))
                    - Decimal("0.055")
                )
                expected.append(float(2 * encoded - 1))
        expected = np.array(expected, dtype="<f4").reshape(1, 3, 32, 32)
        np.testing.assert_allclose(captured[0].numpy(), expected, rtol=0, atol=6e-8)
        torch.testing.assert_close(captured[0], captured[1], rtol=0, atol=0)
        self.assertEqual(captured[2:], (False, False))
        self.assertEqual(record["status"], "ok")
        self.assertEqual(record["value"], 0.375)  # Constant test-double sentinel only.
        self.assertTrue(record["preprocessing"]["transformation_applied"])
        self.assertEqual(record["preprocessing"]["normalization"]["provider_interval"], [-1.0, 1.0])
        self.assertEqual(record["preprocessing"]["resampling"], "none")
        self.assertEqual(record["preprocessing"]["quantization"], "none")
        json.dumps(record, allow_nan=False)

    def test_explicit_clipping_and_crop_record_every_transformation(self):
        reference, prediction = pair(36, 40)
        prediction[0, 0, 0] = -4.0  # Cropped away, counted in full input only.
        prediction[0, 4, 5] = -0.5
        prediction[1, 8, 9] = 1.5
        before = prediction.copy()
        record = measure(
            reference, prediction, weights=self.weights, crop_border=2, overshoot="clip"
        )
        self.assertEqual(record["preprocessing"]["evaluated_shape"], [3, 32, 36])
        self.assertEqual(record["preprocessing"]["actual_clipped_value_count"], 2)
        self.assertEqual(record["observed_values"]["prediction"]["below_range_count"], 2)
        self.assertEqual(record["observed_values"]["evaluated_prediction"]["below_range_count"], 1)
        self.assertEqual(float(self.calls[0][1][0, 0, 2, 3]), -1.0)
        self.assertEqual(float(self.calls[0][1][0, 1, 6, 7]), 1.0)
        np.testing.assert_array_equal(prediction, before)

    def test_hash_version_resource_import_and_state_failures_never_measure(self):
        self.path.write_bytes(b"changed")
        record = metric.perceptual_availability(weights=self.weights)
        self.assertEqual(record["reason"], "weight_size_or_hash_mismatch")
        self.assertEqual(self.factory_options, [])
        np.savez(self.path, sentinel=np.array([0.125], dtype="<f4"))
        with patch.object(metric, "_versions", return_value={**VERSIONS, "lpips": "0.0"}):
            self.assertEqual(
                metric.perceptual_availability(weights=self.weights)["reason"],
                "unsupported_lpips_package_version",
            )
        with patch.object(torch, "get_num_threads", return_value=5):
            self.assertEqual(
                metric.perceptual_availability(weights=self.weights)["reason"],
                "cpu_thread_limit_exceeded",
            )
        with patch.object(
            metric.importlib,
            "import_module",
            side_effect=ImportError("original simulated missing dependency"),
        ):
            self.assertEqual(
                metric.perceptual_availability(weights=self.weights)["reason"],
                "provider_load_failed",
            )
        with patch.object(metric, "_npz_state", return_value={"wrong": np.zeros(1, dtype="<f4")}):
            self.assertEqual(
                metric.perceptual_availability(weights=self.weights)["reason"],
                "incomplete_or_incompatible_model_state",
            )

    def test_nonfinite_bad_shape_and_failed_provider_outputs_are_null(self):
        reference, prediction = pair()
        for output, reason in (
            (float("nan"), "nonfinite_provider_output"),
            (float("inf"), "nonfinite_provider_output"),
            ([0.1, 0.2], "invalid_provider_output"),
            (RuntimeError("original simulated provider failure"), "provider_evaluation_failed"),
        ):
            with self.subTest(output=str(output)):
                self.output = output
                record = measure(reference, prediction, weights=self.weights)
                self.assertEqual(record["reason"], reason)
                self.assertIsNone(record["value"])
                self.assertFalse(record["available"])
                json.dumps(record, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
