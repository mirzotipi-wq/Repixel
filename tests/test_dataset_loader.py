"""Bounded original CPU fixtures for A025; no data acquisition or training."""

from copy import deepcopy
import hashlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import random
import socket
import subprocess
import sys
import unittest

import numpy as np

from repixel.data.augmentation import ARRAY_FIELDS, MASK_FIELDS, transform_sample
from repixel.data.dataset import PairDataset, collate_samples, seed_worker
from repixel.data.degradation import make_pair
from repixel.data.manifests import content_digest


HAS_TORCH = importlib.util.find_spec("torch") is not None
ROOT = Path(__file__).resolve().parents[1]


def original_sample(scale=2, height=4, width=6, identity="original"):
    hr = np.linspace(0, 1, 3 * scale * height * scale * width, dtype="<f4").reshape(
        3, scale * height, scale * width
    )
    lr, hr, degradation = make_pair(
        hr, scale=scale, source_id=identity, seed=11, crop_origin=(2 * scale, 3 * scale)
    )
    code_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return {
        "lr": lr,
        "hr": hr,
        "schema_version": 1,
        "sample_id": identity,
        "source_id": identity,
        "split": "train",
        "scale": scale,
        "protocol_id": "ReplicateResidual-SDR-v1",
        "color_profile": "linear_srgb_d65_sdr_v1",
        "exposure": 1.0,
        "seed": 11,
        "generator": {
            "formula_id": "a025_linear_ramp_v1",
            "code_sha256": code_hash,
            "version": "1",
            "parameters": {"height": height, "width": width},
        },
        "provenance": {
            "origin": "original_generated",
            "license": "Apache-2.0",
            "attribution": "RePixel original synthetic author; A025 /root/a025",
            "no_external_assets": True,
            "source_manifest_sha256": hashlib.sha256(b"A025 original ramp fixture v1").hexdigest(),
        },
        "degradation": degradation,
        "lineage": {"parent_ids": [], "augmentation": {"type": "identity"}},
    }


def temporal_sample(**kwargs):
    sample = original_sample(**kwargs)
    height, width = sample["lr"].shape[1:]
    scale = sample["scale"]
    grid = np.arange(height * width).reshape(1, height, width)
    sample.update(
        {
            "frame_schema_id": "FrameRecord-v1",
            "sequence_id": "sequence-" + sample["source_id"],
            "frame_id": 1,
            "timestamp": 1 / 60,
            "render_extent": [width, height],
            "output_extent": [scale * width, scale * height],
            "viewport": {"origin": [10, 20], "size": [scale * width, scale * height]},
            "jitter_xy": [0.25, -0.125],
            "backward_uv": np.stack(
                [
                    np.full((height, width), 1 / width, dtype="<f4"),
                    np.full((height, width), -0.5 / height, dtype="<f4"),
                ]
            ),
            "geometry_valid": np.ones((1, height, width), dtype=bool),
            "correspondence_valid": (grid % 2 == 0),
            "photometric_compatible": (grid % 3 == 0),
            "reactive": (grid % 5 == 0),
            "visible_previous": (grid % 7 == 0),
            "disocclusion": (grid % 7 != 0),
            "z_current_m": (grid + 1).astype("<f4"),
            "z_pred_prev_m": (grid + 2).astype("<f4"),
            "surface_id": (grid + 100).astype("<i8"),
            "projection": {
                "type": "orthographic",
                "near_m": 0.1,
                "far_m": 100.0,
                "infinite_far": False,
                "meters_per_unit": 1.0,
                "forward_axis_sign": 1,
                "ndc_interval": "zero_to_one",
                "viewport_depth": [0.0, 1.0],
                "reversed": False,
            },
            "reset_reason": None,
        }
    )
    return sample


class ArrayStore:
    """Picklable injected memory loader; the dataset never accesses a filesystem."""

    def __init__(self):
        self.arrays = {}

    def record(self, sample):
        record = deepcopy(sample)
        for key in ARRAY_FIELDS:
            if key not in sample:
                continue
            array = record[key]
            path = f"original/{sample['sample_id']}-{key}.bin"
            self.arrays[path] = array.copy()
            record[key] = {
                "path": path,
                "dtype": array.dtype.str,
                "shape": list(array.shape),
                "sha256": content_digest(array.tobytes(), dtype=array.dtype.str, shape=array.shape),
            }
        return record

    def __call__(self, ref):
        return self.arrays[ref["path"]]


def random_spatial_transform(sample):
    width = sample["lr"].shape[2]
    spec = {
        "crop": [0, int(np.random.randint(0, width - 1)), 2, 2],
        "hflip": random.random() < 0.5,
        "vflip": random.random() < 0.5,
    }
    return transform_sample(sample, spec)


def numpy_worker_collate(samples):
    """Test-only transport without Torch's socket-based file descriptor sharing."""
    import torch

    batch = collate_samples(samples)
    info = torch.utils.data.get_worker_info()
    return batch["lr"].numpy().copy(), batch["metadata"], (info.id, info.seed)


class AugmentationTests(unittest.TestCase):
    def test_identity_copies_arrays_and_metadata_without_rng_changes(self):
        sample = original_sample()
        python_state, numpy_state = random.getstate(), np.random.get_state()
        result = transform_sample(sample, None)
        for key in ("lr", "hr"):
            np.testing.assert_array_equal(result[key], sample[key])
            self.assertFalse(np.shares_memory(result[key], sample[key]))
        self.assertEqual(result["degradation"], sample["degradation"])
        self.assertNotIn("runtime_augmentation", result)
        result["degradation"]["crop_origin"][0] = 999
        self.assertNotEqual(result["degradation"], sample["degradation"])
        self.assertEqual(random.getstate(), python_state)
        for actual, expected in zip(np.random.get_state(), numpy_state):
            np.testing.assert_equal(actual, expected)

    def test_crop_flip_transpose_preserve_exact_block_alignment_2x_and_4x(self):
        for scale, hflip, vflip, transpose in itertools.product(
            (2, 4), (False, True), (False, True), (False, True)
        ):
            with self.subTest(scale=scale, hflip=hflip, vflip=vflip, transpose=transpose):
                sample = original_sample(scale=scale)
                result = transform_sample(
                    sample,
                    {"crop": [1, 2, 2, 3], "hflip": hflip, "vflip": vflip, "transpose": transpose},
                )
                expected_hr = sample["hr"][:, scale : 3 * scale, 2 * scale : 5 * scale]
                expected_lr = sample["lr"][:, 1:3, 2:5]
                for axis, enabled in ((2, hflip), (1, vflip)):
                    if enabled:
                        expected_hr, expected_lr = (
                            np.flip(expected_hr, axis),
                            np.flip(expected_lr, axis),
                        )
                if transpose:
                    expected_hr, expected_lr = (
                        expected_hr.transpose(0, 2, 1),
                        expected_lr.transpose(0, 2, 1),
                    )
                np.testing.assert_array_equal(result["hr"], expected_hr)
                np.testing.assert_array_equal(result["lr"], expected_lr)
                regenerated, _, _ = make_pair(result["hr"], scale=scale, source_id="check", seed=0)
                np.testing.assert_array_equal(result["lr"], regenerated)
                self.assertTrue(result["hr"].flags.c_contiguous)
                self.assertEqual(
                    result["runtime_augmentation"]["source_hr_crop_origin_yx"],
                    [3 * scale, 5 * scale],
                )
                self.assertEqual(
                    result["runtime_augmentation"]["crop_hr_yxhw"],
                    [scale, 2 * scale, 2 * scale, 3 * scale],
                )
                self.assertEqual(result["source_id"], sample["source_id"])
                self.assertEqual(result["degradation"], sample["degradation"])

    def test_non_square_temporal_transpose_flip_changes_vectors_jitter_and_geometry(self):
        sample = temporal_sample()
        result = transform_sample(sample, {"hflip": True, "vflip": True, "transpose": True})
        np.testing.assert_allclose(result["backward_uv"][0], 0.5 / 4)
        np.testing.assert_allclose(result["backward_uv"][1], -1 / 6)
        self.assertEqual(result["jitter_xy"], [0.125, -0.25])
        self.assertEqual(result["render_extent"], [4, 6])
        self.assertEqual(result["output_extent"], [8, 12])
        self.assertEqual(result["viewport"], {"origin": [20, 10], "size": [8, 12]})
        for key in (*MASK_FIELDS, "z_current_m", "z_pred_prev_m", "surface_id"):
            np.testing.assert_array_equal(
                result[key], sample[key][:, ::-1, ::-1].transpose(0, 2, 1)
            )
        self.assertEqual(result["projection"], sample["projection"])
        self.assertEqual(sample["jitter_xy"], [0.25, -0.125])

    def test_temporal_shared_crop_has_correct_uv_units_and_raw_coordinate_mapping(self):
        sample = temporal_sample()
        sample["correspondence_valid"].fill(True)
        sample["visible_previous"].fill(True)
        sample["disocclusion"].fill(False)
        crop = [1, 2, 2, 3]
        result = transform_sample(
            sample, {"crop": crop, "previous_crop": crop, "previous_render_extent": [6, 4]}
        )
        np.testing.assert_allclose(result["backward_uv"][0], 1 / 3)
        np.testing.assert_allclose(result["backward_uv"][1], -0.5 / 2)
        self.assertEqual(result["viewport"], {"origin": [14, 22], "size": [6, 4]})
        self.assertEqual(result["render_extent"], [3, 2])
        self.assertEqual(result["jitter_xy"], sample["jitter_xy"])
        expected_coverage = np.array([[[False, False, False], [True, True, False]]])
        np.testing.assert_array_equal(result["correspondence_valid"], expected_coverage)
        np.testing.assert_array_equal(result["visible_previous"], expected_coverage)
        np.testing.assert_array_equal(result["disocclusion"], ~expected_coverage)
        # Mapping p -> p + R*d + J_current - J_previous commutes with a shared crop.
        p_original = np.array([3.0, 2.0])
        displacement = sample["backward_uv"][:, 2, 3]
        previous_jitter = np.array([-0.25, 0.125])
        q_original = (
            p_original + np.array([6, 4]) * displacement + sample["jitter_xy"] - previous_jitter
        )
        p_crop = p_original - [2, 1]
        q_crop = (
            p_crop
            + np.array([3, 2]) * result["backward_uv"][:, 1, 1]
            + result["jitter_xy"]
            - previous_jitter
        )
        np.testing.assert_allclose(q_crop, q_original - [2, 1], atol=1e-7)

    def test_unknown_previous_crop_and_temporal_rotations_reject(self):
        sample = temporal_sample()
        for spec in (
            {"crop": [1, 2, 2, 3]},
            {"crop": [1, 2, 2, 3], "previous_crop": [0, 2, 2, 3], "previous_render_extent": [6, 4]},
            {"crop": [1, 2, 2, 3], "previous_crop": [1, 2, 2, 3], "previous_render_extent": [8, 4]},
            {"rotation": 90},
            {"rot90": 1},
        ):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                transform_sample(sample, spec)

    def test_invalid_specs_pixel_values_and_partial_temporal_fields_reject(self):
        for spec in (
            {"crop": [-1, 0, 2, 2]},
            {"crop": [0, 0, 0, 2]},
            {"crop": [0, 0, 10, 2]},
            {"crop": [0.5, 0, 2, 2]},
            {"hflip": 1},
            {"type": "identity", "hflip": True},
        ):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                transform_sample(original_sample(), spec)
        for bad in (np.nan, np.inf, -0.01, 1.01):
            sample = original_sample()
            sample["lr"][0, 0, 0] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                transform_sample(sample, None)
        sample = temporal_sample()
        del sample["backward_uv"]
        with self.assertRaisesRegex(ValueError, "complete group"):
            transform_sample(sample, None)
        sample = temporal_sample()
        sample["jitter_xy"][0] = -0.5
        with self.assertRaisesRegex(ValueError, "jitter"):
            transform_sample(sample, {"hflip": True})


@unittest.skipUnless(HAS_TORCH, "optional PyTorch unavailable")
class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch

        torch.set_num_threads(1)

    def test_dataset_real_manifest_loader_and_source_metadata_are_independent(self):
        import torch

        store = ArrayStore()
        original = original_sample()
        record = store.record(original)
        dataset = PairDataset(
            [record], load_array=store, transform={"crop": [1, 2, 2, 3], "transpose": True}
        )
        record["degradation"]["crop_origin"][0] = 999
        sample = dataset[0]
        self.assertEqual(sample["lr"].dtype, torch.float32)
        self.assertEqual(tuple(sample["lr"].shape), (3, 3, 2))
        self.assertEqual(sample["metadata"]["storage_refs"]["lr"]["shape"], [3, 4, 6])
        self.assertEqual(sample["metadata"]["degradation"], original["degradation"])
        sample["lr"].fill_(0)
        sample["metadata"]["storage_refs"]["lr"]["shape"][0] = 999
        self.assertGreater(float(dataset[0]["lr"].sum()), 0)
        self.assertEqual(dataset[0]["metadata"]["storage_refs"]["lr"]["shape"][0], 3)
        self.assertEqual(len(dataset), 1)
        with self.assertRaises(IndexError):
            dataset[1]
        with self.assertRaises(TypeError):
            dataset[True]

    def test_collation_retains_separate_sequence_metadata_and_all_auxiliary_tensors(self):
        store = ArrayStore()
        records = [store.record(temporal_sample(identity=f"member-{i}")) for i in range(2)]
        dataset = PairDataset(records, load_array=store)
        samples = [dataset[0], dataset[1]]
        batch = collate_samples(samples)
        self.assertEqual(tuple(batch["lr"].shape), (2, 3, 4, 6))
        self.assertEqual(tuple(batch["hr"].shape), (2, 3, 8, 12))
        self.assertEqual(tuple(batch["backward_uv"].shape), (2, 2, 4, 6))
        self.assertEqual(tuple(batch["surface_id"].shape), (2, 1, 4, 6))
        self.assertNotEqual(
            batch["metadata"][0]["sequence_id"], batch["metadata"][1]["sequence_id"]
        )
        batch["metadata"][0]["viewport"]["origin"][0] = 999
        self.assertEqual(samples[0]["metadata"]["viewport"]["origin"][0], 10)
        self.assertEqual(batch["metadata"][1]["viewport"]["origin"][0], 10)

    def test_batch_shape_scale_profile_protocol_and_optional_field_mismatches_reject(self):
        store = ArrayStore()
        records = [
            store.record(original_sample()),
            store.record(original_sample(scale=4, identity="other")),
            store.record(original_sample(height=5, identity="tall")),
        ]
        dataset = PairDataset(records, load_array=store)
        for other in (dataset[1], dataset[2]):
            with self.assertRaises(ValueError):
                collate_samples([dataset[0], other])
        for field, value in (("color_profile", "encoded_srgb"), ("protocol_id", "unknown")):
            sample = dataset[0]
            sample["metadata"][field] = value
            with self.assertRaises(ValueError):
                collate_samples([dataset[0], sample])
        with self.assertRaises(ValueError):
            collate_samples([])
        temporal_store = ArrayStore()
        temporal_dataset = PairDataset(
            [temporal_store.record(temporal_sample())], load_array=temporal_store
        )
        with self.assertRaises(ValueError):
            collate_samples([dataset[0], temporal_dataset[0]])

    def test_corrupt_hash_dtype_shape_layout_decode_and_numerical_values_reject(self):
        replacements = (
            lambda a: np.zeros_like(a),
            lambda a: a.astype(np.float64),
            lambda a: a[:, :-1],
            lambda a: a[:, :, ::-1],
            lambda a: None,
        )
        for replacement in replacements:
            store = ArrayStore()
            record = store.record(original_sample())
            store.arrays[record["lr"]["path"]] = replacement(store.arrays[record["lr"]["path"]])
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                PairDataset([record], load_array=store)[0]
        for value in (np.nan, np.inf, -1, 2):
            sample = original_sample()
            sample["lr"][0, 0, 0] = value
            store = ArrayStore()
            record = store.record(sample)  # Even a matching hash does not make pixels valid.
            with self.subTest(value=value), self.assertRaises(ValueError):
                PairDataset([record], load_array=store)[0]
        store = ArrayStore()
        record = store.record(original_sample())

        def broken_loader(ref):
            raise OSError("corrupt image bytes")

        with self.assertRaisesRegex(ValueError, "could not load"):
            PairDataset([record], load_array=broken_loader)[0]

    def test_manifest_rejected_before_loading_and_random_temporal_spec_disallowed(self):
        store = ArrayStore()
        record = store.record(original_sample())
        del record["provenance"]

        def forbidden(ref):
            self.fail("invalid manifest attempted a load")

        with self.assertRaises(ValueError):
            PairDataset([record], load_array=forbidden)
        record = store.record(temporal_sample())
        with self.assertRaisesRegex(ValueError, "fixed transform"):
            PairDataset([record], load_array=store, transform=random_spatial_transform)

    def test_callable_sample_transform_and_source_provenance_guard(self):
        store = ArrayStore()
        record = store.record(original_sample())
        dataset = PairDataset(
            [record],
            load_array=store,
            transform=lambda sample: transform_sample(sample, {"hflip": True}),
        )
        np.testing.assert_array_equal(dataset[0]["lr"].numpy(), store(record["lr"])[:, :, ::-1])

        def invalid_source(sample):
            sample["metadata"]["source_id"] = "different-source"
            return sample

        with self.assertRaisesRegex(ValueError, "source metadata"):
            PairDataset([record], load_array=store, transform=invalid_source)[0]

    def test_worker_seed_controls_both_rngs_and_distinguishes_worker_seeds(self):
        import torch

        previous_torch = torch.get_rng_state()
        previous_python, previous_numpy = random.getstate(), np.random.get_state()
        try:
            observations = []
            for seed in (2**40 + 19, 2**40 + 19, 2**40 + 20):
                torch.manual_seed(seed)
                seed_worker(0)
                observations.append((random.random(), float(np.random.random())))
            self.assertEqual(observations[0], observations[1])
            self.assertNotEqual(observations[0], observations[2])
        finally:
            torch.set_rng_state(previous_torch)
            random.setstate(previous_python)
            np.random.set_state(previous_numpy)

    def test_actual_two_worker_dataloader_repeats_fixed_generator_batches(self):
        import torch

        try:
            with socket.socket(socket.AF_UNIX):
                pass
        except PermissionError:
            self.skipTest("sandbox denies Unix sockets required for Torch tensor FD sharing")

        store = ArrayStore()
        records = [
            store.record(original_sample(height=2, width=9, identity=f"worker-{i}"))
            for i in range(8)
        ]
        dataset = PairDataset(records, load_array=store, transform=random_spatial_transform)

        def run(seed):
            loader = torch.utils.data.DataLoader(
                dataset,
                batch_size=2,
                num_workers=2,
                collate_fn=collate_samples,
                worker_init_fn=seed_worker,
                generator=torch.Generator().manual_seed(seed),
                timeout=20,
                multiprocessing_context="fork",
            )
            return [(batch["lr"].clone(), batch["metadata"]) for batch in loader]

        first, repeated = run(73), run(73)
        self.assertEqual(len(first), 4)
        for (left, left_meta), (right, right_meta) in zip(first, repeated):
            self.assertTrue(torch.equal(left, right))
            self.assertEqual(left_meta, right_meta)
        descriptors = [item["runtime_augmentation"] for _, metadata in first for item in metadata]
        self.assertGreater(len({json.dumps(item, sort_keys=True) for item in descriptors}), 1)

    def test_actual_two_workers_repeat_seeds_with_numpy_ipc_payloads(self):
        import torch

        store = ArrayStore()
        records = [
            store.record(original_sample(height=2, width=9, identity=f"rng-{i}")) for i in range(8)
        ]
        dataset = PairDataset(records, load_array=store, transform=random_spatial_transform)

        def run():
            return list(
                torch.utils.data.DataLoader(
                    dataset,
                    batch_size=2,
                    num_workers=2,
                    collate_fn=numpy_worker_collate,
                    worker_init_fn=seed_worker,
                    generator=torch.Generator().manual_seed(73),
                    timeout=20,
                    multiprocessing_context="fork",
                )
            )

        first, repeated = run(), run()
        self.assertEqual(len(first), 4)
        worker_seeds = {}
        for (left, left_meta, left_worker), (right, right_meta, right_worker) in zip(
            first, repeated
        ):
            np.testing.assert_array_equal(left, right)
            self.assertEqual(left_meta, right_meta)
            self.assertEqual(left_worker, right_worker)
            worker_seeds[left_worker[0]] = left_worker[1]
        self.assertEqual(set(worker_seeds), {0, 1})
        self.assertEqual(worker_seeds[1], worker_seeds[0] + 1)

    def test_single_process_dataloader_returns_real_nchw_tensors(self):
        import torch

        store = ArrayStore()
        records = [store.record(original_sample(identity=f"single-{i}")) for i in range(3)]
        loader = torch.utils.data.DataLoader(
            PairDataset(records, load_array=store),
            batch_size=2,
            num_workers=0,
            collate_fn=collate_samples,
        )
        batches = list(loader)
        self.assertEqual(
            [tuple(batch["lr"].shape) for batch in batches], [(2, 3, 4, 6), (1, 3, 4, 6)]
        )
        self.assertEqual([len(batch["metadata"]) for batch in batches], [2, 1])


class OptionalDependencyTests(unittest.TestCase):
    def test_torch_free_import_and_augmentation_then_explicit_loader_failure(self):
        script = """
import importlib.abc, sys
class NoTorch(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "torch" or fullname.startswith("torch."):
            raise ImportError("simulated optional Torch absence")
sys.meta_path.insert(0, NoTorch())
from repixel.data.dataset import PairDataset, collate_samples, seed_worker
from repixel.data.augmentation import transform_sample
assert "torch" not in sys.modules
for action in (lambda: PairDataset([], load_array=lambda ref: None),
               lambda: collate_samples([]), lambda: seed_worker(0)):
    try:
        action()
    except ImportError as error:
        assert "repixel[train]" in str(error)
    else:
        raise AssertionError("missing Torch did not fail explicitly")
print("optional boundary passed")
"""
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
        result = subprocess.run(
            [sys.executable, "-c", script],
            env=env,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("optional boundary passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
