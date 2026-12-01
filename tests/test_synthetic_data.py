"""Original analytic correctness checks; not a graphics-quality benchmark."""

from copy import deepcopy
import hashlib
import json
import unittest

import numpy as np

from repixel.data.manifests import content_digest, validate_manifest
from repixel.data.synthetic import generate_sequence, generate_spatial


def digest(array):
    header = json.dumps(
        {"dtype": array.dtype.str, "shape": list(array.shape)},
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(header + b"\n" + array.tobytes()).hexdigest()


def scene(**overrides):
    return {
        "render_extent": [6, 4],
        "scale": 2,
        "frames": 3,
        "seed": 11,
        "objects": [
            {
                "surface_id": 7,
                "rect_xywh": [2, 2, 4, 4],
                "velocity_xy": [2, 0],
                "depth_m": 2,
                "color": [0.8, 0.4, 0.1],
            }
        ],
        **overrides,
    }


def serialize_frames(frames):
    """Compose JSON records with explicit canonical refs, without writing data."""
    records = []
    for frame in frames:
        record = {}
        diagnostics = {}
        for name, value in frame.items():
            if isinstance(value, np.ndarray):
                record[name] = {
                    "path": f"frames/{frame['frame_id']}/{name}.bin",
                    "dtype": value.dtype.str,
                    "shape": list(value.shape),
                    "sha256": content_digest(
                        value.tobytes(), dtype=value.dtype.str, shape=value.shape
                    ),
                }
            elif name in ("source_manifest", "content_sha256"):
                diagnostics[name] = deepcopy(value)
            else:
                record[name] = deepcopy(value)
        record["metadata"] = diagnostics
        records.append(record)
    return json.loads(json.dumps({"schema_version": 1, "records": records}, allow_nan=False))


class SpatialTests(unittest.TestCase):
    def test_all_families_are_reproducible_chw_sdr(self):
        for family in (
            "constant",
            "ramp",
            "edge",
            "impulse",
            "sinusoid",
            "geometric",
            "checkerboard",
            "texture",
        ):
            with self.subTest(family=family):
                spec = {"family": family, "height": 7, "width": 9, "seed": 23}
                image, metadata = generate_spatial(spec)
                repeated, other = generate_spatial(spec)
                np.testing.assert_array_equal(image, repeated)
                self.assertEqual(metadata, other)
                self.assertEqual(image.shape, (3, 7, 9))
                self.assertEqual(image.dtype.str, "<f4")
                self.assertTrue(image.flags.c_contiguous)
                self.assertTrue(np.isfinite(image).all())
                self.assertTrue(((image >= 0) & (image <= 1)).all())
                self.assertEqual(metadata["content_sha256"]["hr"], digest(image))

    def test_seed_controls_content_without_global_rng_mutation(self):
        before = np.random.get_state()
        a, _ = generate_spatial({"family": "texture", "seed": 11})
        b, _ = generate_spatial({"family": "texture", "seed": 47})
        after = np.random.get_state()
        self.assertFalse(np.array_equal(a, b))
        self.assertEqual(before[0], after[0])
        np.testing.assert_array_equal(before[1], after[1])
        self.assertEqual(before[2:], after[2:])

    def test_constants_and_singleton_extent(self):
        image, _ = generate_spatial(
            {
                "family": "constant",
                "height": 1,
                "width": 3,
                "parameters": {"color": [0.25, 0.5, 0.75]},
            }
        )
        np.testing.assert_array_equal(
            image, np.broadcast_to(np.array([0.25, 0.5, 0.75])[:, None, None], (3, 1, 3))
        )

    def test_ramp_uses_half_pixel_centers(self):
        image, _ = generate_spatial(
            {
                "family": "ramp",
                "height": 1,
                "width": 4,
                "parameters": {"axis": "x", "low": 0, "high": 1},
            }
        )
        np.testing.assert_array_equal(image[0, 0], [0.125, 0.375, 0.625, 0.875])

    def test_edge_and_impulse_locations(self):
        edge, _ = generate_spatial(
            {
                "family": "edge",
                "height": 3,
                "width": 4,
                "parameters": {"orientation": "vertical", "position": 0.5, "low": 0, "high": 1},
            }
        )
        np.testing.assert_array_equal(edge[0], np.tile([0, 0, 1, 1], (3, 1)))
        impulse, _ = generate_spatial(
            {"family": "impulse", "height": 3, "width": 5, "parameters": {"position_xy": [4, 1]}}
        )
        self.assertEqual(int(np.count_nonzero(impulse)), 3)
        np.testing.assert_array_equal(impulse[:, 1, 4], [1, 1, 1])

    def test_checkerboard_backgrounds_support_original_p0(self):
        image, metadata = generate_spatial(
            {
                "family": "checkerboard",
                "height": 4,
                "width": 4,
                "parameters": {"background": 0.125, "amplitude": 0.5},
            }
        )
        expected = np.array([[0.125, 0.625, 0.125, 0.625], [0.625, 0.125, 0.625, 0.125]] * 2)
        np.testing.assert_array_equal(image[0], expected)
        self.assertEqual(metadata["protocol_id"], "ReplicateResidual-SDR-v1")

    def test_sinusoid_and_geometric_half_open_rectangle(self):
        wave, _ = generate_spatial(
            {
                "family": "sinusoid",
                "height": 1,
                "width": 4,
                "parameters": {"cycles_xy": [1, 0], "phase": 0, "offset": 0.5, "amplitude": 0.25},
            }
        )
        np.testing.assert_allclose(
            wave[0, 0], 0.5 + 0.25 * np.sin(2 * np.pi * (np.arange(4) + 0.5) / 4), rtol=0, atol=3e-8
        )
        geom, _ = generate_spatial(
            {
                "family": "geometric",
                "height": 3,
                "width": 4,
                "parameters": {"rect_xywh": [0.5, 0.5, 2, 1], "background": 0, "color": 1},
            }
        )
        expected = np.zeros((3, 4))
        expected[0, :2] = 1
        np.testing.assert_array_equal(geom[0], expected)

    def test_original_provenance_and_split_independent_source(self):
        image, metadata = generate_spatial({"seed": 47, "split": "train"})
        _, other = generate_spatial({"seed": 47, "split": "test"})
        self.assertEqual(metadata["source_id"], other["source_id"])
        self.assertEqual(metadata["provenance"], other["provenance"])
        self.assertEqual(metadata["provenance"]["origin"], "original_generated")
        self.assertEqual(metadata["provenance"]["license"], "Apache-2.0")
        self.assertTrue(metadata["provenance"]["no_external_assets"])
        self.assertEqual(len(metadata["generator"]["code_sha256"]), 64)
        raw = json.dumps(
            metadata["source_manifest"], sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
        self.assertEqual(
            metadata["provenance"]["source_manifest_sha256"], hashlib.sha256(raw).hexdigest()
        )
        self.assertNotEqual(digest(image), digest(image.reshape(3, 16, 64)))

    def test_spatial_rejects_unbounded_invalid_or_unknown_specs(self):
        invalid = [
            {"height": 0},
            {"width": True},
            {"seed": -1},
            {"seed": True},
            {"height": 2048, "width": 2048},
            {"family": "photo"},
            {"url": "external"},
            {"split": "holdout"},
            {"exposure": 2},
            {"exposure": float("nan")},
            {"family": "constant", "parameters": {"color": [1, 0, float("inf")]}},
            {"family": "checkerboard", "parameters": {"background": 0.8, "amplitude": 0.5}},
            {"family": "sinusoid", "parameters": {"offset": 0.2, "amplitude": 0.5}},
            {"family": "impulse", "parameters": {"position_xy": [32, 0]}},
        ]
        for spec in invalid:
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                generate_spatial(spec)


class SequenceTests(unittest.TestCase):
    def test_combined_sequence_composes_with_real_manifest_contract(self):
        frames = generate_sequence(
            scene(
                frames=4,
                reset_frames={2: "explicit"},
                jitter_sequence=[[0, 0], [-0.25, 0.25], [0.25, -0.25], [0, 0]],
            )
        )
        document = serialize_frames(frames)
        self.assertIs(validate_manifest(document), document)
        self.assertEqual(len({f["provenance"]["source_manifest_sha256"] for f in frames}), 1)
        self.assertEqual(frames[0]["source_manifest"], frames[-1]["source_manifest"])
        self.assertEqual(
            [f["frame_id"] for f in frames[0]["source_manifest"]["frames"]], [0, 1, 2, 3]
        )
        for frame, record in zip(frames, document["records"]):
            for key, expected in frame["content_sha256"].items():
                self.assertEqual(record[key]["sha256"], expected)
        raw = json.dumps(
            frames[0]["source_manifest"], sort_keys=True, separators=(",", ":")
        ).encode()
        self.assertEqual(
            hashlib.sha256(raw).hexdigest(), frames[0]["provenance"]["source_manifest_sha256"]
        )

    def test_manifest_detects_conflicting_scene_hash_and_split_relabel(self):
        document = serialize_frames(generate_sequence(scene()))
        document["records"][1]["provenance"]["source_manifest_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "conflicting immutable source"):
            validate_manifest(document)
        document = serialize_frames(generate_sequence(scene()))
        document["records"][1]["split"] = "test"
        with self.assertRaisesRegex(ValueError, "split leakage"):
            validate_manifest(document)

    def test_order_shapes_dtypes_metadata_and_reproducibility(self):
        first, second = generate_sequence(scene()), generate_sequence(scene())
        self.assertEqual([frame["frame_id"] for frame in first], [0, 1, 2])
        self.assertEqual([frame["timestamp"] for frame in first], [0, 1 / 60, 2 / 60])
        self.assertEqual(len({frame["source_id"] for frame in first}), 1)
        self.assertEqual(len({frame["sample_id"] for frame in first}), 3)
        for a, b in zip(first, second):
            self.assertEqual(a["render_extent"], [6, 4])
            self.assertEqual(a["output_extent"], [12, 8])
            self.assertEqual(a["lr"].shape, (3, 4, 6))
            self.assertEqual(a["hr"].shape, (3, 8, 12))
            self.assertEqual(a["protocol_id"], "SyntheticTemporal-LinearSDR-v1")
            self.assertEqual(a["degradation"]["method"], "analytic_point_sample_v1")
            for name in a:
                if isinstance(a[name], np.ndarray):
                    np.testing.assert_array_equal(a[name], b[name])
                    self.assertTrue(a[name].flags.c_contiguous, name)
                    self.assertEqual(a["content_sha256"][name], digest(a[name]))
                else:
                    self.assertEqual(a[name], b[name], name)
            for key in (
                "geometry_valid",
                "correspondence_valid",
                "photometric_compatible",
                "reactive",
                "visible_previous",
                "disocclusion",
            ):
                self.assertEqual(a[key].dtype.str, "|b1")
                self.assertEqual(a[key].shape, (1, 4, 6))
            self.assertEqual(a["surface_id"].dtype.str, "<i8")
            self.assertEqual(a["backward_uv"].shape, (2, 4, 6))

    def test_exact_backward_translation_and_exposed_background(self):
        previous, current = generate_sequence(scene(frames=2))
        moving = current["surface_id"][0] == 7
        np.testing.assert_array_equal(current["backward_uv"][0, moving], np.float32(-2 / 12))
        np.testing.assert_array_equal(current["backward_uv"][1], 0)
        np.testing.assert_array_equal(current["backward_uv"][:, ~moving], 0)
        # Raw centers x=3 move to x=5. The old x=3 foreground exposes background.
        self.assertEqual(previous["surface_id"][0, 1, 1], 7)
        self.assertEqual(current["surface_id"][0, 1, 1], 0)
        self.assertTrue(current["disocclusion"][0, 1, 1])
        self.assertFalse(current["correspondence_valid"][0, 1, 1])
        self.assertTrue(current["geometry_valid"][0, 1, 1])
        self.assertTrue(current["visible_previous"][0, 1, 2])

    def test_diagonal_y_and_subpixel_motion_use_output_units_at_both_scales(self):
        for scale in (2, 4):
            for velocity in ([0, 2], [-0.5, 0.25], [2, -1]):
                with self.subTest(scale=scale, velocity=velocity):
                    frames = generate_sequence(
                        scene(
                            scale=scale,
                            objects=[
                                {"rect_xywh": [2, 2, 8, 6], "velocity_xy": velocity, "depth_m": 2}
                            ],
                        )
                    )
                    current = frames[1]
                    moving = current["surface_id"][0] == 1
                    self.assertTrue(moving.any())
                    np.testing.assert_allclose(
                        current["backward_uv"][0, moving],
                        -velocity[0] / (6 * scale),
                        rtol=0,
                        atol=1e-8,
                    )
                    np.testing.assert_allclose(
                        current["backward_uv"][1, moving],
                        -velocity[1] / (4 * scale),
                        rtol=0,
                        atol=1e-8,
                    )

    def test_visibility_distinguishes_hidden_material_at_previous_endpoint(self):
        objects = [
            {"surface_id": 1, "rect_xywh": [2, 2, 4, 4], "velocity_xy": [2, 0], "depth_m": 2},
            {"surface_id": 2, "rect_xywh": [0, 0, 12, 8], "velocity_xy": [0, 0], "depth_m": 4},
        ]
        before, after = generate_sequence(scene(frames=2, objects=objects))
        self.assertEqual(before["surface_id"][0, 1, 1], 1)
        self.assertEqual(after["surface_id"][0, 1, 1], 2)
        self.assertEqual(after["z_pred_prev_m"][0, 1, 1], 4)
        self.assertTrue(after["disocclusion"][0, 1, 1])
        self.assertFalse(after["visible_previous"][0, 1, 1])

    def test_current_depth_is_not_predicted_previous_depth(self):
        frame = generate_sequence(
            scene(
                objects=[
                    {
                        "rect_xywh": [0, 0, 12, 8],
                        "velocity_xy": [0, 0],
                        "depth_m": 4,
                        "depth_velocity_m": -1,
                    }
                ]
            )
        )[1]
        np.testing.assert_array_equal(frame["z_current_m"], 3)
        np.testing.assert_array_equal(frame["z_pred_prev_m"], 4)
        self.assertTrue(frame["correspondence_valid"].all())
        self.assertEqual(frame["projection"]["meters_per_unit"], 1)
        self.assertEqual(frame["projection"]["type"], "orthographic")

    def test_jitter_changes_raw_samples_not_jitter_free_vectors_or_hr(self):
        frames = generate_sequence(
            scene(
                frames=2,
                jitter_sequence=[[-0.25, 0], [0.25, 0]],
                objects=[{"rect_xywh": [3, 0, 3, 8], "depth_m": 2}],
            )
        )
        self.assertEqual(frames[0]["surface_id"][0, 0, 1], 0)
        self.assertEqual(frames[1]["surface_id"][0, 0, 1], 1)
        np.testing.assert_array_equal(frames[0]["hr"], frames[1]["hr"])
        np.testing.assert_array_equal(frames[1]["backward_uv"], 0)
        # q_raw = p + R*d + J_current - J_previous = p + 0.5 here.
        q_raw = 1 + 6 * frames[1]["backward_uv"][0, 0, 1] + 0.25 - (-0.25)
        self.assertEqual(q_raw, 1.5)
        self.assertTrue(frames[1]["visible_previous"][0, 0, 1])

    def test_first_frame_and_explicit_reset_invalidate_history(self):
        frames = generate_sequence(scene(frames=4, reset_frames={2: "explicit"}))
        self.assertEqual(
            [f["reset_reason"] for f in frames], ["first_frame", None, "explicit", None]
        )
        for frame in (frames[0], frames[2]):
            for key in (
                "geometry_valid",
                "correspondence_valid",
                "photometric_compatible",
                "visible_previous",
                "disocclusion",
            ):
                self.assertFalse(frame[key].any())
            self.assertTrue((frame["z_pred_prev_m"] > 0).all())
        self.assertTrue(frames[3]["correspondence_valid"].any())

    def test_entering_object_has_exact_vector_but_no_visible_previous_sample(self):
        frame = generate_sequence(
            scene(
                frames=2,
                objects=[{"rect_xywh": [-4, 0, 4, 8], "velocity_xy": [4, 0], "depth_m": 2}],
            )
        )[1]
        self.assertEqual(frame["surface_id"][0, 0, 0], 1)
        self.assertEqual(frame["backward_uv"][0, 0, 0], np.float32(-4 / 12))
        self.assertFalse(frame["geometry_valid"][0, 0, 0])
        self.assertFalse(frame["correspondence_valid"][0, 0, 0])
        self.assertTrue(frame["disocclusion"][0, 0, 0])

    def test_odd_singleton_extents_and_nonzero_viewport_origin(self):
        for scale in (2, 4):
            frames = generate_sequence(
                scene(render_extent=[1, 3], scale=scale, objects=[], viewport_origin=[13, 9])
            )
            self.assertEqual(frames[1]["lr"].shape, (3, 3, 1))
            self.assertEqual(frames[1]["hr"].shape, (3, 3 * scale, scale))
            self.assertEqual(frames[1]["viewport"], {"origin": [13, 9], "size": [scale, 3 * scale]})
            self.assertTrue(frames[1]["geometry_valid"].all())
            self.assertTrue(frames[1]["visible_previous"].all())

    def test_input_and_output_mutation_do_not_alias_other_frames(self):
        spec = scene()
        original = deepcopy(spec)
        frames = generate_sequence(spec)
        self.assertEqual(spec, original)
        frames[0]["generator"]["parameters"]["objects"][0]["color"][0] = 0.01
        self.assertEqual(frames[1]["generator"]["parameters"]["objects"][0]["color"][0], 0.8)
        frames[0]["lr"][:] = 0
        self.assertGreater(float(frames[1]["lr"].sum()), 0)

    def test_selected_sdr_exposure_is_explicit_and_nonunit_is_rejected(self):
        frames = generate_sequence(scene(exposure=1.0))
        self.assertTrue(all(frame["exposure"] == 1 for frame in frames))
        self.assertTrue(all(frame["color_profile"] == "linear_srgb_d65_sdr_v1" for frame in frames))
        for exposure in (0, 2, -1, float("nan"), float("inf")):
            with self.subTest(exposure=exposure), self.assertRaises(ValueError):
                generate_sequence(scene(exposure=exposure))

    def test_sequence_rejects_invalid_unbounded_and_missing_contract_values(self):
        invalid = [
            dict(frames=257),
            dict(frames=0),
            dict(scale=3),
            dict(seed=True),
            dict(render_extent=[1024, 1024]),
            dict(render_extent=[0, 2]),
            dict(jitter_xy=[0.5, 0]),
            dict(jitter_sequence=[[0, 0]]),
            dict(jitter_xy=[0, 0], jitter_sequence=[[0, 0]] * 3),
            dict(reset_frames={3: "explicit"}),
            dict(fps=0),
            dict(unknown=True),
            dict(objects=[{"depth_m": 0}]),
            dict(objects=[{"depth_m": 7, "depth_velocity_m": 1}]),
            dict(objects=[{"surface_id": 1}, {"surface_id": 1}]),
            dict(objects=[{"rect_xywh": [0, 0, 0, 2]}]),
            dict(objects=[{"velocity_xy": [float("nan"), 0]}]),
        ]
        for override in invalid:
            with self.subTest(spec=override), self.assertRaises(ValueError):
                generate_sequence(scene(**override))


if __name__ == "__main__":
    unittest.main()
