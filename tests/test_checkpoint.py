"""Bounded original-state checkpoint tests; optional CPU Torch tests run when installed."""

import copy
from collections import OrderedDict
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import stat
import tempfile
import unittest
from unittest import mock

import numpy as np

from repixel.data.manifests import content_digest
from repixel.training import checkpoint as cp
from repixel.training.checkpoint import load_checkpoint, save_checkpoint


ROOT = Path(__file__).resolve().parents[1]


def digest_json(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def payload():
    manifest = json.loads((ROOT / "datasets/manifests/original_synthetic_v1.json").read_text())
    config = {
        "device": "cpu",
        "precision": "fp32",
        "loss": "mse",
        "batch_size": 1,
        "accumulation_steps": 1,
        "max_steps": 4,
        "max_wall_seconds": 15,
    }
    return {
        "checkpoint_version": 1,
        "model": {"weight": np.array([0.25, -0.5], dtype=np.float32)},
        "optimizer": {
            "state": {0: {"momentum_buffer": np.array([0.5, 1.0], dtype=np.float32)}},
            "param_groups": [{"params": [0], "lr": 0.1, "momentum": 0.9}],
        },
        "scheduler": None,
        "rng": {
            "python": random.Random(37).getstate(),
            "numpy": np.random.RandomState(37).get_state(),
            "torch": None,
        },
        "data_cursor": {"batch_index": 0, "sample_offset": 2},
        "completed_steps": 2,
        "config": config,
        "config_hash": digest_json(config),
        "protocol_hash": hashlib.sha256(b"A027 original test protocol identity").hexdigest(),
        "manifest": manifest,
        "manifest_hash": digest_json(manifest),
        "source_hashes": {
            r["source_id"]: r["provenance"]["source_manifest_sha256"] for r in manifest["records"]
        },
        "lineage": {"run_id": "run-1", "parent_run_id": None, "parent_checkpoint_hash": None},
    }


def load(path, original):
    return load_checkpoint(
        path,
        expected_config_hash=original["config_hash"],
        expected_manifest_hash=original["manifest_hash"],
    )


def write_body(path, body):
    path.write_bytes(cp._MAGIC + hashlib.sha256(body).hexdigest().encode() + b"\n" + body)


def write_tree(path, tree):
    write_body(path, json.dumps(tree, separators=(",", ":"), sort_keys=True).encode())


def unchecked_payload(path, value):
    """Produce a checksum-valid invalid schema without using the public writer."""
    write_tree(path, cp._encode(value, cp._Budget()))


def assert_tree(test, left, right):
    test.assertIs(type(left), type(right))
    if isinstance(left, np.ndarray):
        test.assertEqual(left.dtype, right.dtype)
        test.assertEqual(left.shape, right.shape)
        test.assertEqual(left.tobytes(), right.tobytes())
    elif isinstance(left, np.generic):
        test.assertEqual(left.dtype, right.dtype)
        test.assertEqual(left.tobytes(), right.tobytes())
    elif type(left).__module__.startswith("torch"):
        test.assertEqual(left.dtype, right.dtype)
        test.assertEqual(left.shape, right.shape)
        test.assertTrue(left.equal(right))
    elif isinstance(left, dict):
        test.assertEqual(list(left), list(right))
        for key in left:
            assert_tree(test, left[key], right[key])
        if hasattr(left, "_metadata"):
            assert_tree(test, left._metadata, right._metadata)
    elif isinstance(left, (list, tuple)):
        test.assertEqual(len(left), len(right))
        for a, b in zip(left, right, strict=True):
            assert_tree(test, a, b)
    else:
        test.assertEqual(left, right)


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="repixel-a027-")
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "state.ckpt"
        self.original = payload()

    def test_exact_numpy_tuple_integer_key_and_state_dict_metadata_roundtrip(self):
        model = OrderedDict(
            weight=np.arange(12, dtype=np.float32).reshape(3, 4).T,
            scalar=np.float64(-0.0),
            empty=np.empty((0, 3), dtype=np.float32),
            big_endian=np.array([1.5, -2.5], dtype=">f8"),
            complex=np.array([1 + 2j], dtype=np.complex128),
        )
        model._metadata = OrderedDict({"": {"version": 1}})
        self.original["model"] = model
        self.original["scheduler"] = {"last_epoch": 2, "settings": (True, None, "é λ")}
        before = copy.deepcopy(self.original)
        save_checkpoint(self.path, self.original)
        restored = load(self.path, self.original)
        assert_tree(self, restored, self.original)
        assert_tree(self, self.original, before)

    def test_digest_is_exact_body_hash_and_same_payload_is_deterministic(self):
        digest = save_checkpoint(self.path, self.original)
        first = self.path.read_bytes()
        other = self.path.with_name("second.ckpt")
        self.assertEqual(save_checkpoint(other, self.original), digest)
        self.assertEqual(other.read_bytes(), first)
        self.assertEqual(digest, hashlib.sha256(first[cp._HEADER_SIZE :]).hexdigest())
        self.assertEqual(first.split(b"\n", 2)[1], digest.encode())
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_save_and_load_do_not_change_global_python_or_numpy_rng(self):
        python_state, numpy_state = random.getstate(), np.random.get_state()
        save_checkpoint(self.path, self.original)
        load(self.path, self.original)
        assert_tree(self, random.getstate(), python_state)
        assert_tree(self, np.random.get_state(), numpy_state)

    def test_all_fields_required_unknown_fields_and_versions_rejected(self):
        for field in self.original:
            with self.subTest(missing=field):
                value = copy.deepcopy(self.original)
                del value[field]
                with self.assertRaisesRegex(ValueError, "requires exactly"):
                    save_checkpoint(self.path, value)
        for version in (True, 0, 2, "1"):
            with self.subTest(version=version):
                value = copy.deepcopy(self.original)
                value["checkpoint_version"] = version
                unchecked_payload(self.path, value)
                with self.assertRaisesRegex(ValueError, "unsupported checkpoint version"):
                    load(self.path, self.original)
        value = {**self.original, "future_extension": {}}
        with self.assertRaisesRegex(ValueError, "requires exactly"):
            save_checkpoint(self.path, value)

    def test_expected_configuration_and_full_manifest_hashes_are_enforced(self):
        save_checkpoint(self.path, self.original)
        for key in ("expected_config_hash", "expected_manifest_hash"):
            kwargs = {
                "expected_config_hash": self.original["config_hash"],
                "expected_manifest_hash": self.original["manifest_hash"],
            }
            with self.subTest(key=key):
                kwargs[key] = "0" * 64
                with self.assertRaisesRegex(ValueError, "trusted expected"):
                    load_checkpoint(self.path, **kwargs)
                kwargs[key] = "not-a-digest"
                with self.assertRaisesRegex(ValueError, "lowercase SHA256"):
                    load_checkpoint(self.path, **kwargs)
        self.assertNotEqual(
            self.original["manifest_hash"], digest_json(self.original["source_hashes"])
        )

    def test_rechecks_embedded_config_manifest_and_source_binding_after_checksum(self):
        for name in ("config", "manifest", "source_hashes"):
            value = copy.deepcopy(self.original)
            if name == "config":
                value[name]["max_steps"] = 99
            elif name == "manifest":
                value[name]["records"][0]["seed"] = 99
            else:
                value[name][next(iter(value[name]))] = "0" * 64
            with self.subTest(changed=name):
                unchecked_payload(self.path, value)
                with self.assertRaisesRegex(ValueError, "hash does not match|source_hashes"):
                    load(self.path, self.original)

    def test_actual_a022_manifest_validation_is_required(self):
        value = copy.deepcopy(self.original)
        value["manifest"]["records"][0]["provenance"]["origin"] = "external_download"
        value["manifest_hash"] = digest_json(value["manifest"])
        unchecked_payload(self.path, value)
        with self.assertRaisesRegex(ValueError, "original"):
            load(self.path, value)

    def test_protocol_identity_is_preserved_but_independent_approval_is_callers_job(self):
        self.original["protocol_hash"] = "f" * 64
        save_checkpoint(self.path, self.original)
        self.assertEqual(load(self.path, self.original)["protocol_hash"], "f" * 64)

    def test_child_checkpoint_preserves_parent_file_and_exact_lineage(self):
        parent_digest = save_checkpoint(self.path, self.original)
        parent_bytes = self.path.read_bytes()
        child = load(self.path, self.original)
        child["lineage"] = {
            "run_id": "run-2",
            "parent_run_id": "run-1",
            "parent_checkpoint_hash": parent_digest,
        }
        child["completed_steps"] = 3
        child["data_cursor"] = {"batch_index": 0, "sample_offset": 3}
        child_path = self.path.with_name("child.ckpt")
        save_checkpoint(child_path, child)
        self.assertEqual(self.path.read_bytes(), parent_bytes)
        assert_tree(self, load(child_path, child), child)

    def test_bad_cursor_steps_hashes_and_lineage_rejected(self):
        cases = [
            ("completed_steps", -1),
            ("completed_steps", True),
            ("data_cursor", {"batch_index": 0}),
            ("data_cursor", {"batch_index": 0, "sample_offset": -1}),
            ("data_cursor", {"batch_index": False, "sample_offset": 1}),
            ("protocol_hash", "A" * 64),
            ("lineage", {"run_id": "r", "parent_run_id": "p", "parent_checkpoint_hash": None}),
            ("lineage", {"run_id": "r", "parent_run_id": "r", "parent_checkpoint_hash": "a" * 64}),
        ]
        for key, replacement in cases:
            with self.subTest(field=key, replacement=replacement):
                value = copy.deepcopy(self.original)
                value[key] = replacement
                with self.assertRaises(ValueError):
                    save_checkpoint(self.path, value)

    def test_interruption_before_replace_keeps_previous_valid_bytes(self):
        save_checkpoint(self.path, self.original)
        before = self.path.read_bytes()
        changed = copy.deepcopy(self.original)
        changed["completed_steps"] = 3
        for operation, error in (
            ("replace", KeyboardInterrupt()),
            ("fsync", OSError("disk fault")),
        ):
            with self.subTest(operation=operation):
                with mock.patch.object(cp.os, operation, side_effect=error):
                    with self.assertRaises(type(error)):
                        save_checkpoint(self.path, changed)
                self.assertEqual(self.path.read_bytes(), before)
                assert_tree(self, load(self.path, self.original), self.original)
                self.assertEqual(list(self.path.parent.glob(".*.tmp")), [])

    def test_temporary_file_and_old_destination_are_both_valid_at_atomic_replace(self):
        save_checkpoint(self.path, self.original)
        changed = copy.deepcopy(self.original)
        changed["completed_steps"] = 3
        real_replace = os.replace
        observed = []

        def inspect_replace(temporary, destination):
            observed.append(load(Path(temporary), changed)["completed_steps"])
            self.assertEqual(load(Path(destination), self.original)["completed_steps"], 2)
            self.assertEqual(Path(temporary).parent, Path(destination).parent)
            real_replace(temporary, destination)

        with mock.patch.object(cp.os, "replace", side_effect=inspect_replace):
            save_checkpoint(self.path, changed)
        self.assertEqual(observed, [3])
        self.assertEqual(load(self.path, changed)["completed_steps"], 3)

    def test_directory_fsync_failure_leaves_new_complete_valid_checkpoint(self):
        save_checkpoint(self.path, self.original)
        changed = copy.deepcopy(self.original)
        changed["completed_steps"] = 3
        real_fsync = os.fsync
        calls = []

        def sync(fd):
            calls.append(fd)
            if len(calls) == 2:
                raise OSError("directory durability failure")
            real_fsync(fd)

        with mock.patch.object(cp.os, "fsync", side_effect=sync):
            with self.assertRaisesRegex(OSError, "directory durability"):
                save_checkpoint(self.path, changed)
        self.assertEqual(len(calls), 2)
        self.assertEqual(load(self.path, changed)["completed_steps"], 3)
        self.assertEqual(list(self.path.parent.glob(".*.tmp")), [])

    def test_invalid_save_preserves_existing_checkpoint(self):
        save_checkpoint(self.path, self.original)
        before = self.path.read_bytes()
        self.original["model"]["weight"][0] = np.nan
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            save_checkpoint(self.path, self.original)
        self.assertEqual(self.path.read_bytes(), before)

    def test_corruption_truncation_appended_bytes_and_foreign_formats_rejected(self):
        save_checkpoint(self.path, self.original)
        good = self.path.read_bytes()
        variants = [good[:-1], good[:30], good + b"x", b"X" + good[1:]]
        corrupt = bytearray(good)
        corrupt[-4] ^= 1
        variants.extend((bytes(corrupt), b"\x80\x04pickle-format" + b"x" * 100))
        for index, data in enumerate(variants):
            with self.subTest(variant=index):
                self.path.write_bytes(data)
                with self.assertRaises(ValueError):
                    load(self.path, self.original)

    def test_links_special_files_and_remote_paths_are_rejected(self):
        save_checkpoint(self.path, self.original)
        link = self.path.with_name("link")
        link.symlink_to(self.path)
        with self.assertRaises(ValueError):
            save_checkpoint(link, self.original)
        with self.assertRaises(OSError):
            load(link, self.original)
        fifo = self.path.with_name("fifo")
        os.mkfifo(fifo)
        with self.assertRaisesRegex(ValueError, "regular file"):
            load(fifo, self.original)
        with self.assertRaises(ValueError):
            save_checkpoint(fifo, self.original)
        with self.assertRaisesRegex(ValueError, "local filesystem"):
            load("https://example.invalid/checkpoint", self.original)

    def test_oversize_file_rejected_before_payload_read(self):
        with self.path.open("wb") as stream:
            stream.truncate(cp.MAX_CHECKPOINT_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "file size"):
            load(self.path, self.original)

    def test_wire_depth_tokens_duplicate_keys_and_unknown_tags_rejected(self):
        bodies = [
            b"[" * 105 + b"0" + b"]" * 105,
            b'{"t":"dict","t":"tuple","v":[]}',
            b'{"t":"pickle","v":"do not execute"}',
            b'{"t":"dict","v":[["a",0],["a",1]]}',
        ]
        for index, body in enumerate(bodies):
            with self.subTest(case=index):
                write_body(self.path, body)
                with self.assertRaises(ValueError):
                    load(self.path, self.original)
        write_body(self.path, b"[" + b"0," * 100 + b"0]")
        with mock.patch.object(cp, "_MAX_NODES", 5):
            with self.assertRaisesRegex(ValueError, "structural budget"):
                load(self.path, self.original)

    def test_array_shape_dtype_and_encoded_length_rejected_before_allocation(self):
        for dtype, shape, data in (
            ("<f4", [2**50], ""),
            ("<f4", [True], "AAAAAA=="),
            ("object", [1], "AAAAAA=="),
            ("<f4", [1], "not-base64"),
            ("<f4", [1], "!!!!!!!!"),
            ("<f4", [1], "AAAA"),
        ):
            with self.subTest(dtype=dtype, shape=shape, data=data):
                write_tree(self.path, {"t": "numpy", "dtype": dtype, "shape": shape, "data": data})
                with self.assertRaises(ValueError):
                    load(self.path, self.original)

    def test_budget_and_arbitrary_object_rejection_do_not_invoke_pickle_hooks(self):
        class NeverSerialize:
            def __reduce__(self):
                raise AssertionError("pickle hook must never run")

        invalid_metadata = OrderedDict()
        invalid_metadata._metadata = "invalid"
        for value in (
            NeverSerialize(),
            np.array([object()], dtype=object),
            float("nan"),
            1 << 65,
            invalid_metadata,
        ):
            with self.subTest(type=type(value).__name__):
                self.original["model"] = {"state": value}
                with self.assertRaises(ValueError):
                    save_checkpoint(self.path, self.original)
        self.original["model"] = {"nested": []}
        nested = self.original["model"]["nested"]
        nested.append(nested)
        with self.assertRaisesRegex(ValueError, "depth or node"):
            save_checkpoint(self.path, self.original)
        self.original = payload()
        with mock.patch.object(cp, "_MAX_BINARY_BYTES", 4):
            with self.assertRaisesRegex(ValueError, "byte budget"):
                save_checkpoint(self.path, self.original)

    def test_invalid_rng_states_fail_without_mutating_globals(self):
        cases = (
            ("python", (2, (), None)),
            ("numpy", ("MT19937", np.zeros(1, dtype=np.uint32), 0, 0, 0.0)),
            ("numpy", ("PCG64", np.zeros(624, dtype=np.uint32), 0, 0, 0.0)),
        )
        before_py, before_np = random.getstate(), np.random.get_state()
        for kind, value in cases:
            with self.subTest(kind=kind):
                candidate = copy.deepcopy(self.original)
                candidate["rng"][kind] = value
                with self.assertRaisesRegex(ValueError, "RNG state"):
                    save_checkpoint(self.path, candidate)
        assert_tree(self, random.getstate(), before_py)
        assert_tree(self, np.random.get_state(), before_np)


@unittest.skipUnless(
    importlib.util.find_spec("torch") is not None, "optional CPU Torch not installed"
)
class TorchCheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch

        cls.torch = torch
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        cls.torch.set_num_threads(cls.previous_threads)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="repixel-a027-torch-")
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "state.ckpt"
        self.rng_before = (random.getstate(), np.random.get_state(), self.torch.get_rng_state())
        self.addCleanup(self.restore_rng)

    def restore_rng(self):
        random.setstate(self.rng_before[0])
        np.random.set_state(self.rng_before[1])
        self.torch.set_rng_state(self.rng_before[2])

    def torch_payload(self):
        value = payload()
        value["rng"]["torch"] = self.torch.get_rng_state()
        return value

    def test_dense_cpu_dtypes_scalar_empty_and_noncontiguous_values_roundtrip(self):
        torch = self.torch
        value = self.torch_payload()
        value["model"] = OrderedDict()
        for dtype in cp._TORCH_SIZES:
            value["model"][dtype] = torch.arange(6).to(getattr(torch, dtype)).reshape(2, 3).T
        value["model"].update(scalar=torch.tensor(0.25), empty=torch.empty((0, 2)))
        value["model"]._metadata = OrderedDict({"": {"version": 1}})
        before = torch.get_rng_state().clone()
        save_checkpoint(self.path, value)
        restored = load(self.path, value)
        assert_tree(self, value, restored)
        self.assertTrue(torch.equal(before, torch.get_rng_state()))

    def test_unsupported_layout_devices_classes_and_missing_rng_reject(self):
        torch = self.torch
        for tensor in (
            torch.eye(2).to_sparse(),
            torch.empty(1, device="meta"),
            torch.nn.Parameter(torch.zeros(1)),
            torch.tensor(float("inf")),
        ):
            with self.subTest(tensor_type=type(tensor).__name__, device=tensor.device):
                value = self.torch_payload()
                value["model"] = {"bad": tensor}
                with self.assertRaises(ValueError):
                    save_checkpoint(self.path, value)
        value = payload()
        value["model"] = {"weight": torch.zeros(1)}
        with self.assertRaisesRegex(ValueError, "captured CPU Torch RNG"):
            save_checkpoint(self.path, value)
        value = self.torch_payload()
        value["rng"]["torch"] = torch.zeros(2, dtype=torch.uint8)
        with self.assertRaisesRegex(ValueError, "invalid CPU Torch RNG bytes"):
            save_checkpoint(self.path, value)

    def test_real_engine_sgd_scheduler_and_three_rngs_resume_exactly_mid_batch(self):
        from repixel.training.engine import train_steps

        torch = self.torch

        class OriginalScalar(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.weight = torch.nn.Parameter(torch.tensor(0.0))

            def forward(self, lr):
                enlarged = lr.repeat_interleave(2, -2).repeat_interleave(2, -1)
                perturbation = random.random() + np.random.random() + torch.rand_like(enlarged)
                return self.weight * (enlarged + 0.05 * perturbation)

        # Four original constant pairs; refs bind these exact in-memory arrays.
        batch = {"lr": torch.empty(4, 3, 1, 1), "hr": torch.empty(4, 3, 2, 2)}
        manifest = {"schema_version": 1, "schema_id": "SampleRecord-v1", "records": []}
        template = payload()["manifest"]["records"][0]
        for index in range(4):
            value = (index + 1) / 8
            batch["lr"][index].fill_(value)
            batch["hr"][index].fill_(value)
            record = copy.deepcopy(template)
            record.update(sample_id=f"a027-{index}", source_id=f"a027-source-{index}", seed=index)
            record["generator"].update(
                formula_id="a027_original_constant_rgb",
                parameters={"value": value},
                code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            )
            record["provenance"]["source_manifest_sha256"] = digest_json(record["generator"])
            record["degradation"].update(original_hr_size=[2, 2], retained_hr_size=[2, 2])
            for key in ("lr", "hr"):
                array = batch[key][index].numpy()
                record[key] = {
                    "path": f"a027/{index}-{key}.f32",
                    "dtype": "<f4",
                    "shape": list(array.shape),
                    "sha256": content_digest(
                        array.tobytes(), dtype="<f4", shape=tuple(array.shape)
                    ),
                }
            manifest["records"].append(record)

        def initialize():
            random.seed(73)
            np.random.seed(73)
            torch.manual_seed(73)
            model = OriginalScalar()
            optimizer = torch.optim.SGD(model.parameters(), lr=0.1, momentum=0.9)
            scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=1, gamma=0.8)
            return model, optimizer, scheduler

        def snapshot(objects, steps, cursor):
            model, optimizer, scheduler = objects
            value = self.torch_payload()
            value.update(
                model=copy.deepcopy(model.state_dict()),
                optimizer=copy.deepcopy(optimizer.state_dict()),
                scheduler=copy.deepcopy(scheduler.state_dict()),
                completed_steps=steps,
                data_cursor=cursor,
                manifest=manifest,
                manifest_hash=digest_json(manifest),
                source_hashes={
                    r["source_id"]: r["provenance"]["source_manifest_sha256"]
                    for r in manifest["records"]
                },
                rng={
                    "python": random.getstate(),
                    "numpy": np.random.get_state(),
                    "torch": torch.get_rng_state(),
                },
            )
            return value

        def run(objects, batches, start=0, stop_after=None):
            stopped = False

            def on_step(event):
                nonlocal stopped
                objects[2].step()
                stopped = event["completed_steps"] == stop_after

            return train_steps(
                objects[0],
                objects[1],
                batches,
                config=payload()["config"],
                start_step=start,
                stop_requested=lambda: stopped,
                on_step=on_step,
            )

        control = initialize()
        full_result = run(control, [batch])
        full = snapshot(control, 4, {"batch_index": 1, "sample_offset": 0})
        repeated = initialize()
        repeat_result = run(repeated, [batch])
        repeat = snapshot(repeated, 4, {"batch_index": 1, "sample_offset": 0})
        interrupted = initialize()
        partial_result = run(interrupted, [batch], stop_after=2)
        self.assertEqual(partial_result["completed_steps"], 2)
        self.assertEqual(partial_result["status"], "interrupted")
        partial = snapshot(interrupted, 2, {"batch_index": 0, "sample_offset": 2})
        parent_hash = save_checkpoint(self.path, partial)
        parent_bytes = self.path.read_bytes()

        # Constructors may consume RNG; restore only after state/iterator setup.
        resumed = initialize()
        restored = load(self.path, partial)
        for object_, key in zip(resumed, ("model", "optimizer", "scheduler"), strict=True):
            object_.load_state_dict(restored[key])
        cursor = restored["data_cursor"]
        self.assertEqual(cursor["batch_index"], 0)
        tail = {name: tensor[cursor["sample_offset"] :] for name, tensor in batch.items()}
        random.setstate(restored["rng"]["python"])
        np.random.set_state(restored["rng"]["numpy"])
        torch.set_rng_state(restored["rng"]["torch"])
        resume_result = run(resumed, [tail], start=restored["completed_steps"])
        final = snapshot(resumed, 4, {"batch_index": 1, "sample_offset": 0})
        final["lineage"] = {
            "run_id": "run-2",
            "parent_run_id": "run-1",
            "parent_checkpoint_hash": parent_hash,
        }
        save_checkpoint(self.path.with_name("resumed.ckpt"), final)
        self.assertEqual(self.path.read_bytes(), parent_bytes)
        self.assertEqual(
            [full_result["status"], repeat_result["status"], resume_result["status"]],
            ["completed"] * 3,
        )
        self.assertEqual(resume_result["steps_this_run"], 2)
        self.assertEqual(full_result["losses"], repeat_result["losses"])
        self.assertEqual(full_result["losses"], partial_result["losses"] + resume_result["losses"])
        for key in ("model", "optimizer", "scheduler", "rng", "data_cursor", "completed_steps"):
            with self.subTest(state=key):
                assert_tree(self, full[key], repeat[key])
                assert_tree(self, full[key], final[key])
        self.assertNotEqual(float(full["model"]["weight"]), 0.0)
        self.assertTrue(all(np.isfinite(full_result["losses"])))
        self.assertEqual(float((control[0].weight - resumed[0].weight).abs().detach()), 0.0)
        # Exactly 12 optimizer updates: uninterrupted4 + repeated4 + split2+2.
        self.assertEqual(
            sum(
                r["steps_this_run"]
                for r in (full_result, repeat_result, partial_result, resume_result)
            ),
            12,
        )


if __name__ == "__main__":
    unittest.main()
