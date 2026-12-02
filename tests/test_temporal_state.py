"""Independent small-array temporal state and accumulation contract checks."""

from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import unittest

import numpy as np

from repixel.data.synthetic import generate_sequence
from repixel.temporal.accumulation import accumulate
from repixel.temporal.state import (
    COLOR_PROFILE,
    HISTORY_FORMAT,
    HistoryState,
    commit_history,
    history_compatibility,
    validate_frame,
)


def frame(index=0, *, width=3, height=2, scale=2):
    """Hand-authored numerical frame, independent of the fixture generator."""
    return {
        "frame_schema_id": "FrameRecord-v1",
        "protocol_id": "SyntheticTemporal-LinearSDR-v1",
        "sequence_id": "state-test-sequence",
        "frame_id": index,
        "timestamp": index / 60,
        "color_profile": COLOR_PROFILE,
        "exposure": 1.0,
        "scale": scale,
        "render_extent": [width, height],
        "output_extent": [width * scale, height * scale],
        "viewport": {"origin": [11, 17], "size": [width * scale, height * scale]},
        "jitter_xy": [0.0, 0.0],
        "reset_reason": "first_frame" if index == 0 else None,
        "projection": {
            "type": "orthographic",
            "near_m": 0.01,
            "far_m": 1000.0,
            "infinite_far": False,
            "meters_per_unit": 1.0,
            "forward_axis_sign": 1,
            "ndc_interval": "zero_to_one",
            "viewport_depth": [0.0, 1.0],
            "reversed": False,
        },
        "lr": np.full((3, height, width), 0.25, np.float32),
        "backward_uv": np.zeros((2, height, width), np.float32),
        "geometry_valid": np.ones((1, height, width), bool),
        "correspondence_valid": np.ones((1, height, width), bool),
        "photometric_compatible": np.ones((1, height, width), bool),
        "reactive": np.zeros((1, height, width), bool),
        "z_current_m": np.full((1, height, width), 3.0, np.float32),
        "z_pred_prev_m": np.full((1, height, width), 3.0, np.float32),
        "surface_id": np.zeros((1, height, width), np.int64),
    }


def fields(record):
    width, height = record["output_extent"]
    shape = (1, height, width)
    return {
        "color": np.full((3, height, width), 1.5, np.float32),
        "valid": np.ones(shape, bool),
        "age": np.full(shape, 1, np.uint8),
        "depth": np.full(shape, 3.0, np.float32),
        "surface_id": np.zeros(shape, np.int64),
    }


class FrameValidationTests(unittest.TestCase):
    def test_actual_generated_records_at_both_native_scales(self):
        for scale in (2, 4):
            records = generate_sequence(
                {
                    "render_extent": [3, 1],
                    "scale": scale,
                    "frames": 2,
                    "jitter_sequence": [[-0.5, 0.0], [0.25, -0.25]],
                    "viewport_origin": [7, 19],
                }
            )
            for record in records:
                with self.subTest(scale=scale, index=record["frame_id"]):
                    checked = validate_frame(record)
                    self.assertEqual(checked["render_extent"], (3, 1))
                    self.assertEqual(checked["output_extent"], (3 * scale, scale))
                    np.testing.assert_array_equal(checked["lr"], record["lr"])
                    self.assertFalse(checked["lr"].flags.writeable)

    def test_validation_owns_rgb_auxiliary_and_nested_metadata(self):
        record = frame()
        checked = validate_frame(record)
        record["lr"][:] = 0.9
        record["backward_uv"][:] = 1.0
        record["projection"]["viewport_depth"][0] = -1.0
        record["viewport"]["origin"][0] = 999
        np.testing.assert_array_equal(checked["lr"], np.full((3, 2, 3), 0.25, np.float32))
        np.testing.assert_array_equal(checked["backward_uv"], np.zeros((2, 2, 3), np.float32))
        self.assertEqual(checked["projection"]["viewport_depth"], (0.0, 1.0))
        self.assertEqual(checked["viewport"]["origin"], (11, 17))
        with self.assertRaises(TypeError):
            checked["exposure"] = 2.0
        with self.assertRaises(ValueError):
            checked["lr"].setflags(write=True)

    def test_missing_auxiliary_and_invalid_values_remain_explicit(self):
        record = frame()
        del record["z_pred_prev_m"]
        record["backward_uv"] = None
        record["z_current_m"][0, 0, 0] = np.nan
        checked = validate_frame(record)
        self.assertNotIn("z_pred_prev_m", checked)
        self.assertIsNone(checked["backward_uv"])
        self.assertTrue(np.isnan(checked["z_current_m"][0, 0, 0]))
        self.assertNotIn("hr", checked)  # inference needs no ground-truth image

    def test_rgb_rejects_nonfinite_out_of_sdr_wrong_dtype_and_shape(self):
        for bad in (np.nan, np.inf, -0.001, 1.001):
            with self.subTest(value=bad):
                record = frame()
                record["lr"][0, 0, 0] = bad
                with self.assertRaises(ValueError):
                    validate_frame(record)
        for value in (np.zeros((3, 2, 3), np.float64), np.zeros((2, 3, 3), np.float32), None):
            with self.subTest(value_type=type(value).__name__):
                record = frame()
                record["lr"] = value
                with self.assertRaises(ValueError):
                    validate_frame(record)

    def test_present_auxiliary_shapes_and_dtypes_are_strict(self):
        for key in ("geometry_valid", "reactive", "backward_uv", "z_pred_prev_m", "surface_id"):
            for failure in ("shape", "dtype"):
                with self.subTest(key=key, failure=failure):
                    record = frame()
                    value = record[key]
                    record[key] = (
                        value[:, :, :-1] if failure == "shape" else value.astype(np.float64)
                    )
                    with self.assertRaises(ValueError):
                        validate_frame(record)

    def test_metadata_failure_matrix(self):
        invalid = {
            "frame_schema_id": ["unknown"],
            "sequence_id": ["", " bad", "a\n"],
            "frame_id": [True, -1, 1.0],
            "timestamp": [-1.0, np.nan],
            "scale": [3, True],
            "exposure": [0.0, np.inf, 2.0],
            "protocol_id": ["spatial"],
            "color_profile": ["srgb"],
            "jitter_xy": [[0.5, 0.0], [-0.51, 0.0], [np.nan, 0.0], [0.0]],
            "render_extent": [[2, 3], [0, 2], [True, 2], [16385, 1], [1025, 1024]],
            "output_extent": [[7, 4]],
            "reset_reason": ["", False],
        }
        for key, values in invalid.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    record = frame()
                    record[key] = value
                    with self.assertRaises(ValueError):
                        validate_frame(record)
        for key in ("lr", "frame_id", "reset_reason", "projection"):
            record = frame()
            del record[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                validate_frame(record)

    def test_projection_and_viewport_conventions_are_checked(self):
        invalid = {
            "type": "unknown",
            "near_m": 0.0,
            "far_m": 0.001,
            "meters_per_unit": 0.0,
            "forward_axis_sign": 0,
            "ndc_interval": "unknown",
            "viewport_depth": [0.5, 0.5],
            "reversed": 1,
            "infinite_far": True,
            "fov_y_radians": float("nan"),
        }
        for key, value in invalid.items():
            record = frame()
            record["projection"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_frame(record)
        record = frame()
        record["viewport"]["size"] = [5, 4]
        with self.assertRaises(ValueError):
            validate_frame(record)
        record = frame()
        record["projection"].update(type="perspective", far_m=None, infinite_far=True)
        self.assertIsNone(validate_frame(record)["projection"]["far_m"])


class HistoryStateTests(unittest.TestCase):
    def test_initialization_and_confidence_age_contract(self):
        record = frame()
        state = commit_history(record, **fields(record))
        self.assertIsInstance(state, HistoryState)
        self.assertEqual(state.frame_id, 0)
        self.assertEqual(state.frame_index, 0)
        self.assertEqual(state.output_extent, (6, 4))
        self.assertEqual(state.history_format, HISTORY_FORMAT)
        self.assertEqual(state.age.dtype, np.uint8)
        self.assertEqual(history_compatibility(None, record), ["first_frame"])
        self.assertEqual(history_compatibility(state, frame(1)), [])
        np.testing.assert_array_equal(state.color, np.full((3, 4, 6), 1.5, np.float32))
        np.testing.assert_array_equal(state.surface_id, np.zeros((1, 4, 6), np.int64))

    def test_snapshot_ownership_is_bidirectional_and_per_sequence(self):
        record = frame()
        supplied = fields(record)
        state = commit_history(record, **supplied)
        other = commit_history(record, **supplied)
        for key, array in supplied.items():
            self.assertFalse(np.shares_memory(getattr(state, key), array))
            self.assertFalse(np.shares_memory(getattr(state, key), getattr(other, key)))
            with self.subTest(key=key), self.assertRaises(ValueError):
                getattr(state, key).setflags(write=True)
        supplied["color"][:] = -10.0
        supplied["valid"][:] = False
        record["projection"]["far_m"] = 2000.0
        np.testing.assert_array_equal(state.color, np.full((3, 4, 6), 1.5, np.float32))
        self.assertTrue(state.valid.all())
        self.assertEqual(state.projection["far_m"], 1000.0)
        with self.assertRaises(FrozenInstanceError):
            state.color = supplied["color"]
        with self.assertRaises(TypeError):
            state.metadata["exposure"] = 2.0

    def test_invalid_geometry_uses_finite_sentinels(self):
        record = frame()
        supplied = fields(record)
        supplied["valid"][0, 0, 0] = False
        supplied["age"][0, 0, 0] = 255
        supplied["depth"][0, 0, 0] = np.nan
        supplied["surface_id"][0, 0, 0] = -99
        state = commit_history(record, **supplied)
        self.assertEqual(state.age[0, 0, 0], 0)
        self.assertEqual(state.depth[0, 0, 0], 0)
        self.assertEqual(state.surface_id[0, 0, 0], -1)
        self.assertTrue(np.isfinite(state.depth).all())

    def test_invalid_commits_leave_previous_state_untouched(self):
        original = frame()
        state = commit_history(original, **fields(original))
        before = state
        expected_color = state.color.tobytes()
        bad = frame(1)
        bad["lr"][0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            state = commit_history(bad, **fields(bad))
        self.assertIs(state, before)
        self.assertEqual(state.color.tobytes(), expected_color)
        supplied = fields(frame(1))
        supplied["color"][0, 0, 0] = np.inf
        with self.assertRaises(ValueError):
            state = commit_history(frame(1), **supplied)
        self.assertIs(state, before)

    def test_history_arrays_reject_malformed_and_invalid_valid_geometry(self):
        for key, value in (
            ("color", np.nan),
            ("depth", 0),
            ("depth", np.inf),
            ("surface_id", -1),
            ("age", 0),
            ("age", 9),
        ):
            supplied = fields(frame())
            supplied[key][..., 0, 0] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                commit_history(frame(), **supplied)
        for key in ("color", "valid", "age", "depth", "surface_id"):
            supplied = fields(frame())
            supplied[key] = supplied[key].astype(np.float64)
            with self.subTest(dtype=key), self.assertRaises(ValueError):
                commit_history(frame(), **supplied)

    def test_cuts_gaps_sequence_and_timestamp_have_explicit_reasons(self):
        state = commit_history(frame(), **fields(frame()))
        mutations = (
            ("reset_reason", "camera_cut", "camera_cut"),
            ("reset_reason", "teleport", "teleport"),
            ("sequence_id", "other", "sequence_changed"),
            ("frame_id", 2, "frame_discontinuity"),
            ("frame_id", 0, "frame_discontinuity"),
            ("timestamp", 0.0, "timestamp_discontinuity"),
        )
        for key, value, reason in mutations:
            record = frame(1)
            record[key] = value
            with self.subTest(reason=reason):
                self.assertIn(reason, history_compatibility(state, record))
        self.assertEqual(history_compatibility(object(), frame(1)), ["invalid_history"])

    def test_resize_scale_viewport_and_projection_reset(self):
        state = commit_history(frame(), **fields(frame()))
        for record, expected in (
            (
                frame(1, width=4),
                {"render_extent_changed", "output_extent_changed", "viewport_changed"},
            ),
            (frame(1, scale=4), {"output_extent_changed", "viewport_changed", "scale_changed"}),
        ):
            self.assertEqual(set(history_compatibility(state, record)), expected)
        record = frame(1)
        record["viewport"]["origin"] = [12, 17]
        self.assertEqual(history_compatibility(state, record), ["viewport_changed"])
        record = frame(1)
        record["projection"]["near_m"] = 0.02
        self.assertEqual(history_compatibility(state, record), ["projection_changed"])
        record["projection"]["fov_y_radians"] = 1.2
        self.assertIn("projection_changed", history_compatibility(state, record))

    def test_return_to_previous_size_cannot_resurrect_old_state(self):
        original = frame()
        resized = frame(1, width=4)
        state = commit_history(original, **fields(original))
        self.assertIn("render_extent_changed", history_compatibility(state, resized))
        state = commit_history(resized, **fields(resized))
        self.assertIn("render_extent_changed", history_compatibility(state, frame(2)))
        self.assertIn(
            "frame_discontinuity",
            history_compatibility(commit_history(original, **fields(original)), frame(2)),
        )

    def test_nested_projection_identity_is_comparable_and_owned(self):
        original = frame()
        original["projection"]["calibration"] = {"matrix": [[1.0, 0.0], [0.0, 1.0]]}
        state = commit_history(original, **fields(original))
        following = frame(1)
        following["projection"]["calibration"] = deepcopy(original["projection"]["calibration"])
        self.assertEqual(history_compatibility(state, following), [])
        following["projection"]["calibration"]["matrix"][0][0] = 2.0
        self.assertEqual(history_compatibility(state, following), ["projection_changed"])
        self.assertEqual(state.projection["calibration"]["matrix"], ((1.0, 0.0), (0.0, 1.0)))
        for malformed in (np.eye(4), {"nested": [np.eye(2)]}, object(), {0: "value"}):
            following["projection"]["calibration"] = malformed
            with self.subTest(value_type=type(malformed).__name__), self.assertRaises(ValueError):
                history_compatibility(state, following)
            with self.assertRaises(ValueError):
                validate_frame(following)

    def test_jitter_change_and_ordinary_motion_do_not_reset(self):
        state = commit_history(frame(), **fields(frame()))
        record = frame(1)
        record["jitter_xy"] = [-0.5, 0.49]
        record["backward_uv"][:] = 0.125
        self.assertEqual(history_compatibility(state, record), [])

    def test_profile_exposure_protocol_and_format_are_not_silent(self):
        state = commit_history(frame(), **fields(frame()))
        for key, value, reason in (
            ("exposure", 2.0, "exposure_changed"),
            ("color_profile", "another_profile", "color_profile_changed"),
            ("protocol_id", "another_protocol", "protocol_changed"),
        ):
            record = frame(1)
            record[key] = value
            with self.subTest(key=key):
                self.assertEqual(history_compatibility(state, record), [reason])
                with self.assertRaises(ValueError):
                    commit_history(record, **fields(record))
                self.assertEqual(
                    history_compatibility(replace(state, **{key: value}), frame(1)), [reason]
                )
        self.assertEqual(
            history_compatibility(replace(state, history_format="old"), frame(1)),
            ["history_format_changed"],
        )


class AccumulationTests(unittest.TestCase):
    def test_independent_expected_blend_age_and_weight(self):
        current = np.array([[[2, -2, 5, 9]]] * 3, np.float32)
        previous = np.array([[[6, 6, -3, 100]]] * 3, np.float32)
        accepted = np.array([[[True, True, True, False]]])
        prior_age = np.array([[[1, 3, 8, 7]]], np.uint8)
        color, age, weight = accumulate(current, previous, accepted, prior_age)
        np.testing.assert_array_equal(color, np.array([[[4, 4, -2, 9]]] * 3, np.float32))
        np.testing.assert_array_equal(age, np.array([[[2, 4, 8, 1]]], np.uint8))
        np.testing.assert_array_equal(weight, np.array([[[0.5, 0.75, 0.875, 0]]], np.float32))
        self.assertEqual(color.dtype, np.float32)
        self.assertEqual(age.dtype, np.uint8)
        self.assertEqual(weight.dtype, np.float32)

    def test_invalid_history_and_bad_age_fall_back_without_nan_multiply(self):
        current = np.full((3, 1, 6), -2.0, np.float32)
        previous = np.full((3, 1, 6), 100.0, np.float32)
        previous[0, 0, :2] = [np.nan, np.inf]
        accepted = np.array([[[False, True, True, True, True, False]]])
        prior_age = np.array([[[1, 1, 0, -1, 9, 8]]], np.int64)
        with np.errstate(all="raise"):
            color, age, weight = accumulate(current, previous, accepted, prior_age)
        np.testing.assert_array_equal(color, current)
        np.testing.assert_array_equal(age, np.ones((1, 1, 6), np.uint8))
        np.testing.assert_array_equal(weight, np.zeros((1, 1, 6), np.float32))

    def test_repeated_accumulation_caps_age_and_records_reuse_weight(self):
        value = np.full((3, 1, 1), 0.75, np.float32)
        age = np.ones((1, 1, 1), np.uint8)
        for _ in range(20):
            value, age, weight = accumulate(value, value, np.ones((1, 1, 1), bool), age)
        np.testing.assert_array_equal(value, np.full((3, 1, 1), 0.75, np.float32))
        self.assertEqual(int(age.item()), 8)
        self.assertEqual(float(weight.item()), 0.875)

    def test_custom_max_age_and_uint64_age_do_not_overflow(self):
        current = np.full((3, 1, 2), 2.0, np.float32)
        previous = np.full((3, 1, 2), 10.0, np.float32)
        accepted = np.ones((1, 1, 2), bool)
        prior = np.array([[[8, 2**64 - 1]]], np.uint64)
        color, age, weight = accumulate(current, previous, accepted, prior, max_age=4)
        np.testing.assert_array_equal(color, np.array([[[8, 2]]] * 3, np.float32))
        np.testing.assert_array_equal(age, np.array([[[4, 1]]], np.uint8))
        np.testing.assert_array_equal(weight, np.array([[[0.75, 0]]], np.float32))
        color, age, weight = accumulate(current, previous, accepted, prior, max_age=1)
        np.testing.assert_array_equal(color, current)
        self.assertTrue((age == 1).all())
        self.assertTrue((weight == 0).all())

    def test_extreme_finite_predictions_remain_finite_and_unclipped(self):
        maximum = np.finfo(np.float32).max
        current = np.full((3, 1, 1), maximum, np.float32)
        previous = np.full((3, 1, 1), -maximum, np.float32)
        with np.errstate(all="raise"):
            color, _, _ = accumulate(
                current, previous, np.ones((1, 1, 1), bool), np.ones((1, 1, 1), np.uint8)
            )
        np.testing.assert_array_equal(color, np.zeros((3, 1, 1), np.float32))
        color, _, _ = accumulate(
            current, current, np.ones((1, 1, 1), bool), np.full((1, 1, 1), 8, np.uint8)
        )
        np.testing.assert_array_equal(color, current)

    def test_accumulation_is_pure_with_noncontiguous_inputs(self):
        current = np.arange(36, dtype=np.float32).reshape(3, 2, 6)[:, :, ::2]
        previous = current[:, :, ::-1]
        accepted = np.ones((1, 2, 3), bool)
        age = np.ones((1, 2, 3), np.uint8)
        inputs = (current, previous, accepted, age)
        snapshots = [array.copy() for array in inputs]
        outputs = accumulate(*inputs)
        for array, expected in zip(inputs, snapshots, strict=True):
            np.testing.assert_array_equal(array, expected)
        for output in outputs:
            for array in inputs:
                self.assertFalse(np.shares_memory(output, array))
        np.testing.assert_array_equal(
            outputs[0],
            np.array(
                [
                    [[2, 2, 2], [8, 8, 8]],
                    [[14, 14, 14], [20, 20, 20]],
                    [[26, 26, 26], [32, 32, 32]],
                ],
                np.float32,
            ),
        )

    def test_accumulation_rejects_malformed_current_and_arrays(self):
        good = (
            np.zeros((3, 1, 2), np.float32),
            np.ones((3, 1, 2), np.float32),
            np.ones((1, 1, 2), bool),
            np.ones((1, 1, 2), np.uint8),
        )
        for index in range(4):
            for bad in (good[index].astype(np.float64), good[index][..., :1]):
                args = list(good)
                args[index] = bad
                with self.subTest(index=index), self.assertRaises(ValueError):
                    accumulate(*args)
        for bad in (np.nan, np.inf):
            args = deepcopy(good)
            args[0][0, 0, 0] = bad
            with self.assertRaises(ValueError):
                accumulate(*args)
        for maximum in (0, 9, True, 1.5):
            with self.subTest(maximum=maximum), self.assertRaises(ValueError):
                accumulate(*good, max_age=maximum)


if __name__ == "__main__":
    unittest.main()
