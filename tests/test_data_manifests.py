"""Original, bounded positive and adversarial manifest fixtures; no network."""

import copy
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

from repixel.data.manifests import content_digest, validate_manifest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "datasets/manifests"


def manifest():
    return json.loads((FIXTURES / "original_synthetic_v1.json").read_text())


def temporal(record):
    """Attach explicit original first-frame geometry; no inferred valid motion."""
    record = copy.deepcopy(record)
    height, width = record["lr"]["shape"][1:]

    def ref(name, channels, dtype, value):
        shape = (channels, height, width)
        count = channels * height * width
        code = {"<f4": "f", "|b1": "?", "<i8": "q"}[dtype]
        payload = struct.pack("<" + code * count, *([value] * count))
        return {
            "path": f"temporal/{record['sample_id']}-{name}.bin",
            "dtype": dtype,
            "shape": list(shape),
            "sha256": content_digest(payload, dtype=dtype, shape=shape),
        }

    record.update(
        {
            "frame_schema_id": "FrameRecord-v1",
            "sequence_id": f"seq-{record['source_id']}",
            "frame_id": 0,
            "timestamp": 0.0,
            "render_extent": [width, height],
            "output_extent": record["hr"]["shape"][:0:-1],
            "viewport": {"origin": [0, 0], "size": record["hr"]["shape"][:0:-1]},
            "jitter_xy": [-0.5, 0.25],
            "backward_uv": ref("uv", 2, "<f4", 0),
            "geometry_valid": ref("geometry", 1, "|b1", True),
            "correspondence_valid": ref("correspondence", 1, "|b1", False),
            "photometric_compatible": ref("photometric", 1, "|b1", False),
            "reactive": ref("reactive", 1, "|b1", False),
            "z_current_m": ref("depth-current", 1, "<f4", 2),
            "z_pred_prev_m": ref("depth-previous", 1, "<f4", 2),
            "surface_id": ref("id", 1, "<i8", 1),
            "projection": {
                "type": "orthographic",
                "near_m": 0.1,
                "far_m": 100,
                "infinite_far": False,
                "meters_per_unit": 1,
                "forward_axis_sign": 1,
                "ndc_interval": "zero_to_one",
                "viewport_depth": [0.0, 1.0],
                "reversed": False,
            },
            "reset_reason": "first_frame",
        }
    )
    return record


class ContentDigestTests(unittest.TestCase):
    def test_exact_header_and_little_endian_payload_golden(self):
        payload = struct.pack("<fff", 0.0, 0.5, 1.0)
        expected = hashlib.sha256(b'{"dtype":"<f4","shape":[3,1,1]}\n' + payload).hexdigest()
        self.assertEqual(content_digest(payload, dtype="<f4", shape=(3, 1, 1)), expected)

    def test_shape_and_dtype_are_bound_even_with_identical_payload(self):
        payload = b"\0" * 8
        a = content_digest(payload, dtype="<f4", shape=(2, 1))
        b = content_digest(payload, dtype="<f4", shape=(1, 2))
        c = content_digest(payload, dtype="<i8", shape=(1,))
        self.assertEqual(len({a, b, c}), 3)

    def test_invalid_types_lengths_dimensions_and_byte_orders_reject(self):
        cases = [
            (bytearray(4), "<f4", (1,)),
            (b"", "<f4", (1,)),
            (b"\0" * 5, "<f4", (1,)),
            (b"\0" * 4, ">f4", (1,)),
            (b"\0" * 4, "float32", (1,)),
            (b"\0" * 4, "<f4", [1]),
            (b"\0" * 4, "<f4", (True,)),
            (b"", "<f4", (0,)),
            (b"", "<f4", (-1,)),
            (b"\0" * 4, "<f4", ()),
        ]
        for payload, dtype, shape in cases:
            with self.subTest(dtype=dtype, shape=shape, length=len(payload)):
                with self.assertRaises(ValueError):
                    content_digest(payload, dtype=dtype, shape=shape)

    def test_mask_bytes_and_integer_arrays_have_exact_representations(self):
        self.assertEqual(
            content_digest(b"\x00\x01", dtype="|b1", shape=(2,)),
            hashlib.sha256(b'{"dtype":"|b1","shape":[2]}\n\x00\x01').hexdigest(),
        )
        content_digest(struct.pack("<q", -1), dtype="<i8", shape=(1,))
        with self.assertRaisesRegex(ValueError, "boolean"):
            content_digest(b"\x02", dtype="|b1", shape=(1,))


class ManifestTests(unittest.TestCase):
    def test_valid_manifest_is_returned_without_mutation_and_is_order_independent(self):
        doc = manifest()
        before = copy.deepcopy(doc)
        self.assertIs(validate_manifest(doc), doc)
        self.assertEqual(doc, before)
        doc["records"].reverse()
        self.assertIs(validate_manifest(doc), doc)

    def test_checked_in_original_fixture_binds_every_file_generator_and_source(self):
        doc = validate_manifest(manifest())
        source_bytes = (FIXTURES / "original_synthetic_v1.source.json").read_bytes()
        source = json.loads(source_bytes)
        code_hash = hashlib.sha256(
            (FIXTURES / "build_original_fixture.py").read_bytes()
        ).hexdigest()
        self.assertEqual(source["generator"]["code_sha256"], code_hash)
        self.assertEqual({r["split"] for r in doc["records"]}, {"train", "validation", "test"})
        for record in doc["records"]:
            with self.subTest(sample=record["sample_id"]):
                self.assertEqual(record["generator"]["code_sha256"], code_hash)
                self.assertEqual(
                    record["provenance"]["source_manifest_sha256"],
                    hashlib.sha256(source_bytes).hexdigest(),
                )
                for name in ("lr", "hr"):
                    ref = record[name]
                    payload = (FIXTURES / ref["path"]).read_bytes()
                    self.assertEqual(
                        ref["sha256"],
                        content_digest(payload, dtype=ref["dtype"], shape=tuple(ref["shape"])),
                    )
                    values = struct.unpack("<" + "f" * (len(payload) // 4), payload)
                    self.assertTrue(all(0 <= value <= 1 for value in values))

    def test_every_required_field_is_enforced(self):
        for key in manifest()["records"][0]:
            with self.subTest(field=key):
                doc = manifest()
                del doc["records"][0][key]
                with self.assertRaises(ValueError):
                    validate_manifest(doc)

    def test_all_rights_fields_required_and_external_origins_reject(self):
        base = manifest()
        for key in base["records"][0]["provenance"]:
            with self.subTest(missing=key):
                doc = copy.deepcopy(base)
                del doc["records"][0]["provenance"][key]
                with self.assertRaises(ValueError):
                    validate_manifest(doc)
        for field, value in (
            ("origin", "downloaded"),
            ("license", "unknown"),
            ("attribution", " "),
            ("no_external_assets", False),
            ("no_external_assets", 1),
            ("source_manifest_sha256", "bad"),
        ):
            with self.subTest(field=field, value=value):
                doc = copy.deepcopy(base)
                doc["records"][0]["provenance"][field] = value
                with self.assertRaises(ValueError):
                    validate_manifest(doc)

    def test_unknown_schemas_protocols_profiles_and_nonfinite_metadata_reject(self):
        cases = [
            ("schema_version", 2),
            ("schema_version", True),
            ("schema_id", "SampleRecord-v2"),
            ("protocol_id", "unknown"),
            ("color_profile", "encoded_srgb"),
            ("exposure", True),
            ("exposure", 2),
            ("seed", True),
            ("split", "val"),
            ("scale", 3),
        ]
        for key, value in cases:
            with self.subTest(field=key, value=value):
                doc = manifest()
                doc["records"][0][key] = value
                with self.assertRaises(ValueError):
                    validate_manifest(doc)
        for value in (float("nan"), float("inf"), object()):
            with self.subTest(parameter=value):
                doc = manifest()
                doc["records"][0]["generator"]["parameters"]["bad"] = value
                with self.assertRaises(ValueError):
                    validate_manifest(doc)
        for doc in (
            {},
            {"schema_version": 2, "records": []},
            {"schema_version": True, "records": []},
            {"schema_version": 1, "records": []},
            {**manifest(), "schema_id": "Other-v1"},
        ):
            with self.assertRaises(ValueError):
                validate_manifest(doc)

    def test_array_hash_shape_dtype_and_path_are_required(self):
        for key in ("path", "dtype", "shape", "sha256"):
            with self.subTest(missing=key):
                doc = manifest()
                del doc["records"][0]["lr"][key]
                with self.assertRaises(ValueError):
                    validate_manifest(doc)
        cases = [
            ("shape", [1, 3, 1, 2]),
            ("shape", [3, True, 2]),
            ("shape", [3, 0, 2]),
            ("shape", [1, 1, 2]),
            ("dtype", ">f4"),
            ("sha256", "a" * 63),
            ("sha256", "A" * 64),
            ("path", "../outside"),
            ("path", "/absolute"),
            ("path", "https://example.invalid/x"),
            ("path", "a\\b"),
            ("path", "a//b"),
            ("path", "./a"),
            ("path", "a\0b"),
        ]
        for key, value in cases:
            with self.subTest(field=key, value=value):
                doc = manifest()
                doc["records"][0]["lr"][key] = value
                with self.assertRaises(ValueError):
                    validate_manifest(doc)
        doc = manifest()
        doc["records"][0]["hr"]["shape"] = [3, 2, 5]
        with self.assertRaisesRegex(ValueError, "shape"):
            validate_manifest(doc)

    def test_duplicate_content_across_splits_even_with_distinct_paths_and_sources_rejects(self):
        for first_role, second_role in (("lr", "lr"), ("hr", "hr"), ("lr", "hr")):
            with self.subTest(roles=(first_role, second_role)):
                doc = manifest()
                doc["records"][1][second_role]["sha256"] = doc["records"][0][first_role]["sha256"]
                for order in (doc["records"], list(reversed(doc["records"]))):
                    with self.assertRaisesRegex(
                        ValueError, "duplicate image content split leakage"
                    ):
                        validate_manifest({"schema_version": 1, "records": order})

    def test_same_split_duplicate_arrays_permitted_but_sample_ids_unique(self):
        doc = manifest()
        child = copy.deepcopy(doc["records"][0])
        child["sample_id"] = "train-derived"
        child["lineage"]["parent_ids"] = [doc["records"][0]["sample_id"]]
        doc["records"].append(child)
        validate_manifest(doc)
        child["sample_id"] = doc["records"][0]["sample_id"]
        child["lineage"]["parent_ids"] = []
        with self.assertRaisesRegex(ValueError, "duplicate sample_id"):
            validate_manifest(doc)

    def test_shared_original_source_and_unknown_parent_across_splits_reject(self):
        doc = manifest()
        doc["records"][1]["source_id"] = doc["records"][0]["source_id"]
        with self.assertRaisesRegex(ValueError, "source/parent split leakage"):
            validate_manifest(doc)
        doc = manifest()
        for record in doc["records"][:2]:
            record["lineage"]["parent_ids"] = ["same-pre-crop-scene"]
        with self.assertRaisesRegex(ValueError, "source/parent split leakage"):
            validate_manifest(doc)

    def test_named_parent_and_transitive_lineage_across_splits_reject(self):
        doc = manifest()
        original = doc["records"][0]
        child = copy.deepcopy(original)
        child["sample_id"] = "crop-of-train"
        child["lineage"]["parent_ids"] = [original["sample_id"]]
        doc["records"].append(child)
        doc["records"][2]["lineage"]["parent_ids"] = [child["sample_id"]]
        with self.assertRaisesRegex(ValueError, "source/parent split leakage"):
            validate_manifest(doc)

    def test_known_parent_cannot_change_original_source_identity(self):
        doc = manifest()
        child = copy.deepcopy(doc["records"][0])
        child["sample_id"], child["source_id"] = "derived", "renamed-scene"
        child["lineage"]["parent_ids"] = [doc["records"][0]["sample_id"]]
        doc["records"].append(child)
        with self.assertRaisesRegex(ValueError, "retain.*source_id"):
            validate_manifest(doc)

    def test_source_manifest_and_array_path_cannot_be_rebound(self):
        doc = manifest()
        child = copy.deepcopy(doc["records"][0])
        child["sample_id"] = "same-source-second-view"
        child["provenance"]["source_manifest_sha256"] = "a" * 64
        doc["records"].append(child)
        with self.assertRaisesRegex(ValueError, "immutable source"):
            validate_manifest(doc)
        doc = manifest()
        doc["records"][1]["lr"]["path"] = doc["records"][0]["lr"]["path"]
        with self.assertRaisesRegex(ValueError, "conflicting array descriptors"):
            validate_manifest(doc)

    def test_degradation_geometry_is_exact_and_divisible(self):
        doc = manifest()
        record = doc["records"][0]
        record["degradation"].update(
            original_hr_size=[3, 5], discarded_bottom=1, discarded_right=1, crop_origin=[2, 4]
        )
        validate_manifest(doc)
        for field, value in (
            ("method", "bicubic"),
            ("scale", 4),
            ("original_hr_size", [4, 5]),
            ("retained_hr_size", [1, 4]),
            ("discarded_bottom", 0),
            ("discarded_right", 2),
            ("crop_origin", [1, 0]),
            ("crop_origin", [-2, 0]),
        ):
            with self.subTest(field=field):
                bad = copy.deepcopy(doc)
                bad["records"][0]["degradation"][field] = value
                with self.assertRaises(ValueError):
                    validate_manifest(bad)

    def test_a023_full_metadata_is_compatible_and_checked(self):
        doc = manifest()
        record = doc["records"][0]
        record["degradation"].update(
            source_id=record["source_id"],
            seed=record["seed"],
            protocol_id=record["protocol_id"],
            lr_size=[1, 2],
            crop_origin_units="hr_pixels_yx",
            lr_crop_origin=[0, 0],
            color_profile=record["color_profile"],
            exposure=1.0,
            parameters={
                "kernel_size": [2, 2],
                "stride": [2, 2],
                "accumulation_dtype": "float64",
                "output_dtype": "float32",
                "blur": None,
                "noise": None,
            },
        )
        validate_manifest(doc)
        record["degradation"]["parameters"]["noise"] = 0.1
        with self.assertRaisesRegex(ValueError, "exact_box_mean"):
            validate_manifest(doc)

    def test_module_and_fixture_validation_work_without_site_packages(self):
        command = [
            sys.executable,
            "-S",
            "-c",
            "import json,sys; sys.path.insert(0,sys.argv[1]); "
            "from repixel.data.manifests import validate_manifest; "
            "validate_manifest(json.load(open(sys.argv[2]))); print('stdlib-only OK')",
            str(ROOT / "src"),
            str(FIXTURES / "original_synthetic_v1.json"),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=10, check=True)
        self.assertEqual(result.stdout.strip(), "stdlib-only OK")


class FrameManifestTests(unittest.TestCase):
    def test_optional_oracle_masks_are_typed_and_require_complete_frame(self):
        frame = temporal(manifest()["records"][0])
        frame["visible_previous"] = copy.deepcopy(frame["correspondence_valid"])
        frame["disocclusion"] = copy.deepcopy(frame["geometry_valid"])
        validate_manifest({"schema_version": 1, "records": [frame]})
        frame["disocclusion"]["dtype"] = "<f4"
        with self.assertRaisesRegex(ValueError, "dtype"):
            validate_manifest({"schema_version": 1, "records": [frame]})
        doc = manifest()
        doc["records"][0]["visible_previous"] = frame["visible_previous"]
        with self.assertRaisesRegex(ValueError, "missing fields"):
            validate_manifest(doc)

    def test_distinct_analytic_temporal_protocol_requires_matching_degradation(self):
        frame = temporal(manifest()["records"][0])
        frame["protocol_id"] = "SyntheticTemporal-LinearSDR-v1"
        frame["degradation"]["method"] = "analytic_point_sample_v1"
        frame["degradation"]["parameters"] = {
            "sampling": "analytic_point",
            "jitter_xy": [-0.5, 0.25],
        }
        doc = {"schema_version": 1, "records": [frame]}
        validate_manifest(doc)
        frame["degradation"]["parameters"]["jitter_xy"] = [0, 0]
        with self.assertRaisesRegex(ValueError, "jitter"):
            validate_manifest(doc)
        frame["degradation"]["parameters"]["jitter_xy"] = [-0.5, 0.25]
        frame["degradation"]["method"] = "exact_box_mean_v1"
        with self.assertRaisesRegex(ValueError, "analytic_point_sample_v1"):
            validate_manifest(doc)

    def test_complete_explicit_frames_validate_and_shared_auxiliary_masks_are_allowed(self):
        doc = manifest()
        doc["records"] = [temporal(r) for r in doc["records"]]
        validate_manifest(doc)

    def test_every_optional_frame_field_becomes_required_when_group_present(self):
        doc = manifest()
        frame = temporal(doc["records"][0])
        optional = set(frame) - set(doc["records"][0]) - {"frame_schema_id"}
        for key in optional:
            with self.subTest(missing=key):
                partial = copy.deepcopy(frame)
                del partial[key]
                with self.assertRaises(ValueError):
                    validate_manifest({"schema_version": 1, "records": [partial]})
        doc["records"][0]["sequence_id"] = "partial"
        with self.assertRaisesRegex(ValueError, "missing fields"):
            validate_manifest(doc)

    def test_temporal_shapes_dtypes_conventions_and_projection_reject(self):
        base = temporal(manifest()["records"][0])
        cases = [
            ("frame_schema_id", "FrameRecord-v2"),
            ("frame_id", True),
            ("timestamp", -1),
            ("render_extent", [2, 2]),
            ("output_extent", [2, 5]),
            ("jitter_xy", [0.5, 0]),
            ("jitter_xy", [float("inf"), 0]),
            ("projection", {**base["projection"], "type": "unknown"}),
            ("projection", {**base["projection"], "far_m": 0.05}),
            ("projection", {**base["projection"], "viewport_depth": [1, 1]}),
            ("projection", {**base["projection"], "infinite_far": True, "far_m": None}),
        ]
        for key, value in cases:
            with self.subTest(field=key, value=value):
                frame = copy.deepcopy(base)
                frame[key] = value
                with self.assertRaises(ValueError):
                    validate_manifest({"schema_version": 1, "records": [frame]})
        for key, field, value in (
            ("backward_uv", "shape", [1, 1, 2]),
            ("geometry_valid", "dtype", "<f4"),
            ("surface_id", "dtype", "<f4"),
        ):
            with self.subTest(array=key, field=field):
                frame = copy.deepcopy(base)
                frame[key][field] = value
                with self.assertRaises(ValueError):
                    validate_manifest({"schema_version": 1, "records": [frame]})

    def test_sequence_identity_cannot_cross_splits_even_after_source_renaming(self):
        doc = manifest()
        doc["records"] = [temporal(r) for r in doc["records"]]
        doc["records"][1]["sequence_id"] = doc["records"][0]["sequence_id"]
        with self.assertRaisesRegex(ValueError, "sequence split leakage"):
            validate_manifest(doc)


if __name__ == "__main__":
    unittest.main()
