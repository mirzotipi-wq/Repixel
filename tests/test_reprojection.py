"""Original analytic CPU tests; no renderer, quality, or timing claims."""

from copy import deepcopy
import math
from types import SimpleNamespace
import unittest

import numpy as np

from repixel.baselines import upscale
from repixel.data.synthetic import generate_sequence
from repixel.temporal.reprojection import (
    MAX_PIXELS,
    MAX_SIDE,
    backward_pixel_motion_to_uv,
    current_coordinates,
    observed_backward_flow_to_uv,
    raw_previous_coordinates,
    reconstruct_current,
    reproject_history,
    select_current_auxiliary,
)


def history(width=8, height=4):
    x, y = np.meshgrid(np.arange(width), np.arange(height))
    return SimpleNamespace(
        color=np.stack((x + 10 * y, 2 * x - y, x + y)).astype(np.float32),
        valid=np.ones((1, height, width), dtype=bool),
        age=np.full((1, height, width), 4, dtype=np.uint8),
        depth=np.full((1, height, width), 2, dtype=np.float32),
        surface_id=np.zeros((1, height, width), dtype=np.int64),
        output_extent=(width, height),
    )


def motion(width=8, height=4, dx=0, dy=0, dtype=np.float32):
    value = np.empty((2, height, width), dtype=dtype)
    value[0], value[1] = dx, dy
    return value


def scalar_reference(old, flow):
    """Independent scalar bilinear oracle on equal output grids."""
    width, height = old.output_extent
    color = np.zeros_like(old.color)
    support = np.zeros_like(old.valid)
    age = np.zeros_like(old.age)
    for y in range(height):
        for x in range(width):
            qx, qy = x + width * float(flow[0, y, x]), y + height * float(flow[1, y, x])
            if not (math.isfinite(qx) and math.isfinite(qy)):
                continue
            if not (0 <= qx <= width - 1 and 0 <= qy <= height - 1):
                continue
            x0, y0 = math.floor(qx), math.floor(qy)
            tx, ty = qx - x0, qy - y0
            taps = []
            for j, wy in ((y0, 1 - ty), (y0 + 1, ty)):
                for i, wx in ((x0, 1 - tx), (x0 + 1, tx)):
                    if wx > 0 and wy > 0:
                        taps.append((i, j, wx * wy))
            if any(
                not old.valid[0, j, i]
                or not np.isfinite(old.color[:, j, i]).all()
                or not 1 <= old.age[0, j, i] <= 8
                for i, j, _ in taps
            ):
                continue
            support[0, y, x] = True
            age[0, y, x] = min(old.age[0, j, i] for i, j, _ in taps)
            for channel in range(3):
                color[channel, y, x] = sum(
                    float(old.color[channel, j, i]) * weight for i, j, weight in taps
                )
    return color, support, age


class CurrentSamplingTests(unittest.TestCase):
    def test_native_half_pixel_coordinates_and_baseline_parity(self):
        rng = np.random.default_rng(52)
        for width, height in ((5, 3), (1, 3), (5, 1), (1, 1)):
            source = rng.random((3, height, width), dtype=np.float32)
            for scale in (2, 4):
                with self.subTest(extent=(width, height), scale=scale):
                    coords = current_coordinates(
                        (width, height), (scale * width, scale * height), (0, 0)
                    )
                    np.testing.assert_array_equal(
                        coords[0, 0], (np.arange(scale * width) + 0.5) / scale - 0.5
                    )
                    result = reconstruct_current(source, coords)
                    expected = upscale(source, scale=scale, mode="bilinear")
                    np.testing.assert_allclose(result, expected, rtol=0, atol=1e-7)
                    self.assertEqual(result.dtype, np.float32)
                    self.assertFalse(np.shares_memory(result, source))

    def test_jitter_xy_sign_and_asymmetric_extents(self):
        coords = current_coordinates((3, 2), (6, 8), (0.25, -0.25))
        self.assertEqual(coords.shape, (2, 8, 6))
        self.assertEqual(coords.dtype, np.float64)
        np.testing.assert_array_equal(coords[:, 0, 0], [-0.5, -0.125])
        np.testing.assert_array_equal(coords[:, 7, 5], [2, 1.625])

    def test_current_borders_replicate_even_for_extreme_finite_coordinates(self):
        source = history(2, 2).color
        coords = np.array([[[-1e300, 1e300]], [[-1e300, 1e300]]])
        result = reconstruct_current(source, coords)
        np.testing.assert_array_equal(result[:, 0, 0], source[:, 0, 0])
        np.testing.assert_array_equal(result[:, 0, 1], source[:, 1, 1])
        self.assertGreater(float(result.max()), 1)  # No silent color clipping.

    def test_subpixel_current_reconstruction_uses_all_four_taps(self):
        source = history(2, 2).color
        coords = np.array([[[0.25]], [[0.75]]])
        expected = sum(
            source[:, y, x] * w
            for x, y, w in ((0, 0, 0.1875), (1, 0, 0.0625), (0, 1, 0.5625), (1, 1, 0.1875))
        )
        np.testing.assert_array_equal(reconstruct_current(source, coords)[:, 0, 0], expected)

    def test_auxiliary_owner_is_shared_nearest_and_ties_choose_larger(self):
        ids = np.array([[[0, 1, 2], [3, 4, 5]]], dtype=np.int64)
        frame = {
            "render_extent": (3, 2),
            "backward_uv": np.concatenate((ids, -ids), axis=0).astype(np.float32),
            "z_current_m": ids.astype(np.float32) + 1,
            "z_pred_prev_m": ids.astype(np.float32) + 10,
            "surface_id": ids,
            "geometry_valid": ids % 2 == 0,
            "correspondence_valid": ids % 3 == 0,
            "photometric_compatible": ids % 2 == 1,
            "reactive": ids >= 3,
        }
        coords = np.array([[[-5, 0.499, 0.5, 9]], [[-2, 0.499, 0.5, 9]]])
        selected = select_current_auxiliary(frame, coords)
        expected_ids = np.array([[[0, 0, 4, 5]]], dtype=np.int64)
        np.testing.assert_array_equal(selected["surface_id"], expected_ids)
        np.testing.assert_array_equal(selected["owner_xy"], [[[0, 0, 1, 2]], [[0, 0, 1, 1]]])
        for key, array in frame.items():
            if isinstance(array, np.ndarray):
                np.testing.assert_array_equal(
                    selected[key], array[:, selected["owner_xy"][1], selected["owner_xy"][0]]
                )
                self.assertFalse(np.shares_memory(selected[key], array))

    def test_absent_auxiliary_stays_absent_and_invalid_values_are_preserved(self):
        frame = {
            "render_extent": (1, 1),
            "backward_uv": motion(1, 1, np.nan, np.inf),
            "z_pred_prev_m": None,
        }
        selected = select_current_auxiliary(frame, current_coordinates((1, 1), (2, 2), (0, 0)))
        self.assertEqual(set(selected), {"owner_xy", "backward_uv", "z_pred_prev_m"})
        self.assertIsNone(selected["z_pred_prev_m"])
        self.assertTrue(np.isnan(selected["backward_uv"][0]).all())
        self.assertTrue(np.isinf(selected["backward_uv"][1]).all())

    def test_original_frame_record_auxiliary_alignment(self):
        frame = generate_sequence(
            {
                "render_extent": [4, 3],
                "scale": 2,
                "frames": 2,
                "seed": 52,
                "jitter_sequence": [[-0.25, 0.25], [0.25, -0.25]],
                "objects": [
                    {
                        "surface_id": 7,
                        "rect_xywh": [1, 1, 3, 3],
                        "velocity_xy": [1, 0],
                        "depth_m": 2,
                    }
                ],
            }
        )[1]
        coords = current_coordinates(
            frame["render_extent"], frame["output_extent"], frame["jitter_xy"]
        )
        selected = select_current_auxiliary(frame, coords)
        owners = selected["owner_xy"]
        for key in (
            "backward_uv",
            "z_current_m",
            "z_pred_prev_m",
            "surface_id",
            "correspondence_valid",
        ):
            np.testing.assert_array_equal(selected[key], frame[key][:, owners[1], owners[0]])
        result = reconstruct_current(frame["lr"], coords)
        self.assertEqual(result.shape, frame["hr"].shape)
        self.assertTrue(np.isfinite(result).all())


class HistorySamplingTests(unittest.TestCase):
    def test_zero_motion_exact_identity_including_odd_and_singleton_extents(self):
        for width, height in ((8, 4), (7, 5), (1, 4), (5, 1), (1, 1)):
            with self.subTest(extent=(width, height)):
                old = history(width, height)
                result = reproject_history(old, motion(width, height), (width, height))
                np.testing.assert_array_equal(result.color, old.color)
                self.assertTrue(result.support_valid.all())
                np.testing.assert_array_equal(result.min_age, old.age)
                np.testing.assert_array_equal(result.tap_active.sum(axis=0), 1)
                self.assertFalse(any(mask.any() for mask in result.reason_masks.values()))

    def test_integer_translation_and_wrong_sign_are_distinguishable(self):
        old = history()
        backward = reproject_history(old, motion(dx=-1 / 8), (8, 4))
        wrong_sign = reproject_history(old, motion(dx=1 / 8), (8, 4))
        np.testing.assert_array_equal(backward.color[:, :, 1:], old.color[:, :, :-1])
        np.testing.assert_array_equal(wrong_sign.color[:, :, :-1], old.color[:, :, 1:])
        np.testing.assert_array_equal(backward.color[:, :, 3], old.color[:, :, 2])
        np.testing.assert_array_equal(wrong_sign.color[:, :, 3], old.color[:, :, 4])
        self.assertFalse(backward.support_valid[:, :, 0].any())
        self.assertFalse(wrong_sign.support_valid[:, :, -1].any())

    def test_y_only_and_diagonal_integer_translation(self):
        old = history()
        vertical = reproject_history(old, motion(dy=-1 / 4), (8, 4))
        diagonal = reproject_history(old, motion(dx=-1 / 8, dy=-1 / 4), (8, 4))
        np.testing.assert_array_equal(vertical.color[:, 1:], old.color[:, :-1])
        np.testing.assert_array_equal(diagonal.color[:, 1:, 1:], old.color[:, :-1, :-1])
        self.assertFalse(diagonal.support_valid[:, 0].any())
        self.assertFalse(diagonal.support_valid[:, :, 0].any())

    def test_half_pixel_translation_matches_analytic_average(self):
        old = history()
        result = reproject_history(old, motion(dx=-0.5 / 8), (8, 4))
        np.testing.assert_array_equal(
            result.color[:, :, 1:], (old.color[:, :, :-1] + old.color[:, :, 1:]) / 2
        )
        self.assertFalse(result.support_valid[:, :, 0].any())
        self.assertTrue(result.support_valid[:, :, 1:].all())

    def test_four_tap_depth_identity_age_are_preserved_before_rejection(self):
        old = history(2, 2)
        old.age[0] = [[7, 2], [5, 3]]
        old.depth[0] = [[1, 3], [1, 3]]
        old.surface_id[0] = [[0, 9], [0, 9]]
        result = reproject_history(old, motion(2, 2, 0.25, 0.25), (2, 2))
        self.assertTrue(result.support_valid[0, 0, 0])
        np.testing.assert_array_equal(result.tap_weights[:, 0, 0, 0], [0.25] * 4)
        np.testing.assert_array_equal(result.tap_depth[:, 0, 0, 0], [1, 3, 1, 3])
        np.testing.assert_array_equal(result.tap_surface_id[:, 0, 0, 0], [0, 9, 0, 9])
        np.testing.assert_array_equal(result.tap_age[:, 0, 0, 0], [7, 2, 5, 3])
        self.assertEqual(result.min_age[0, 0, 0], 2)
        self.assertTrue(result.tap_depth_valid[:, 0, 0, 0].all())

    def test_no_clamp_wrap_or_partial_footprint_renormalization(self):
        old = history()
        old.color[:] = 7
        for dx, dy in ((-0.25 / 8, 0), (0.25 / 8, 0), (0, -0.25 / 4), (0, 0.25 / 4)):
            with self.subTest(displacement=(dx, dy)):
                result = reproject_history(old, motion(dx=dx, dy=dy), (8, 4))
                mask = result.reason_masks["out_of_bounds"]
                self.assertTrue(mask.any())
                np.testing.assert_array_equal(result.color[:, mask[0]], 0)
                np.testing.assert_array_equal(result.min_age[mask], 0)
                np.testing.assert_array_equal(result.color[:, result.support_valid[0]], 7)

    def test_subnormal_outside_hull_rejects_without_coordinate_epsilon(self):
        old = history(1, 1)
        for dx in (np.nextafter(0.0, -1.0), np.nextafter(0.0, 1.0), -1e-15, 1e-15):
            with self.subTest(dx=dx):
                result = reproject_history(old, motion(1, 1, dx, dtype=np.float64), (1, 1))
                self.assertFalse(result.support_valid.any())
                self.assertTrue(result.reason_masks["out_of_bounds"].all())

    def test_positive_factor_footprint_survives_weight_product_underflow(self):
        old = history(2, 2)
        old.valid[0, 1, 1] = False
        result = reproject_history(old, motion(2, 2, 1e-200, 1e-200, dtype=np.float64), (2, 2))
        self.assertEqual(result.tap_weights[3, 0, 0, 0], 0)
        self.assertTrue(result.tap_active[3, 0, 0, 0])
        self.assertFalse(result.support_valid[0, 0, 0])
        self.assertTrue(result.reason_masks["invalid_history"][0, 0, 0])

    def test_quantized_nonzero_motion_is_not_snapped_to_border(self):
        old = history(3, 1)
        result = reproject_history(old, motion(3, 1, -1 / 3), (3, 1))
        # The stored float32 -1/3 maps p=1 slightly left of the first center.
        self.assertLess(1 + 3 * float(np.float32(-1 / 3)), 0)
        self.assertFalse(result.support_valid[0, 0, 1])
        self.assertTrue(result.reason_masks["out_of_bounds"][0, 0, 1])

    def test_singleton_axis_accepts_only_its_exact_center(self):
        for width, height in ((1, 4), (4, 1)):
            flow = motion(width, height)
            flow[0 if width == 1 else 1] = 0.001
            result = reproject_history(history(width, height), flow, (width, height))
            self.assertFalse(result.support_valid.any())
            self.assertTrue(result.reason_masks["out_of_bounds"].all())

    def test_zero_weight_neighbor_with_nan_depth_color_and_bad_age_is_ignored(self):
        old = history(2, 2)
        old.color[:, 0, 1] = np.nan
        old.depth[0, 0, 1] = np.nan
        old.valid[0, 0, 1] = False
        old.age[0, 0, 1] = 0
        with np.errstate(invalid="raise", over="raise"):
            exact = reproject_history(old, motion(2, 2), (2, 2))
            between = reproject_history(old, motion(2, 2, 0.25), (2, 2))
        self.assertTrue(exact.support_valid[0, 0, 0])
        np.testing.assert_array_equal(exact.color[:, 0, 0], old.color[:, 0, 0])
        self.assertFalse(between.support_valid[0, 0, 0])
        self.assertTrue(np.isfinite(between.color).all())
        np.testing.assert_array_equal(exact.tap_active[:, 0, 0, 0], [True, False, False, False])

    def test_each_contributing_invalid_record_rejects_whole_footprint(self):
        for field, bad, reason in (
            ("valid", False, "invalid_history"),
            ("age", 0, "invalid_history_age"),
            ("age", 9, "invalid_history_age"),
            ("color", np.inf, "nonfinite_history_color"),
        ):
            for y, x in ((0, 0), (0, 1), (1, 0), (1, 1)):
                with self.subTest(field=field, bad=bad, tap=(x, y)):
                    old = history(2, 2)
                    getattr(old, field)[..., y, x] = bad
                    result = reproject_history(old, motion(2, 2, 0.25, 0.25), (2, 2))
                    self.assertFalse(result.support_valid[0, 0, 0])
                    self.assertTrue(result.reason_masks[reason][0, 0, 0])
                    np.testing.assert_array_equal(result.color[:, 0, 0], 0)
                    self.assertEqual(result.min_age[0, 0, 0], 0)

    def test_bad_depth_has_explicit_finite_sentinel_for_downstream_rejection(self):
        for bad in (np.nan, np.inf, -1, 0):
            old = history(2, 2)
            old.depth[0, 0, 0] = bad
            result = reproject_history(old, motion(2, 2), (2, 2))
            self.assertTrue(result.support_valid[0, 0, 0])
            self.assertFalse(result.tap_depth_valid[0, 0, 0, 0])
            self.assertEqual(result.tap_depth[0, 0, 0, 0], 0)
            self.assertTrue(np.isfinite(result.tap_depth).all())

    def test_nonfinite_and_huge_vectors_do_not_cast_or_gather_out_of_bounds(self):
        for dx, reason in (
            (np.nan, "nonfinite_motion"),
            (np.inf, "nonfinite_motion"),
            (-np.inf, "nonfinite_motion"),
            (1e300, "out_of_bounds"),
            (-1e300, "out_of_bounds"),
            (np.finfo(np.float64).max, "nonfinite_coordinates"),
        ):
            with self.subTest(dx=dx):
                with np.errstate(invalid="raise", over="raise"):
                    result = reproject_history(history(), motion(dx=dx, dtype=np.float64), (8, 4))
                self.assertFalse(result.support_valid.any())
                self.assertTrue(result.reason_masks[reason].all())
                self.assertTrue(np.isfinite(result.color).all())
                self.assertFalse(result.tap_in_bounds.any())

    def test_random_field_matches_independent_scalar_reference(self):
        rng = np.random.default_rng(520)
        old = history()
        old.color = rng.normal(size=old.color.shape).astype(np.float32)
        old.age = rng.integers(1, 9, old.age.shape, dtype=np.uint8)
        old.valid = rng.random(old.valid.shape) > 0.2
        old.color[:, 2, 2] = np.nan
        old.age[:, 1, 1] = 0
        for _ in range(8):
            flow = (
                rng.integers(-12, 13, (2, 4, 8)).astype(np.float64)
                / np.array([32, 16])[:, None, None]
            )
            result = reproject_history(old, flow, (8, 4))
            expected, support, age = scalar_reference(old, flow)
            np.testing.assert_array_equal(result.support_valid, support)
            np.testing.assert_array_equal(result.min_age, age)
            np.testing.assert_allclose(result.color, expected, rtol=0, atol=1e-7)

    def test_previous_output_extent_is_used_without_resizing_history(self):
        old = history(4, 2)
        result = reproject_history(old, motion(2, 1), (2, 1))
        self.assertTrue(result.support_valid.all())
        expected = np.stack(
            (old.color[:, :, :2].mean(axis=(1, 2)), old.color[:, :, 2:].mean(axis=(1, 2))), axis=1
        )[:, None]
        np.testing.assert_array_equal(result.color, expected)

    def test_results_do_not_alias_or_mutate_history(self):
        old = history()
        original = deepcopy(old)
        result = reproject_history(old, motion(), (8, 4))
        for key in ("color", "valid", "age", "depth", "surface_id"):
            np.testing.assert_array_equal(getattr(old, key), getattr(original, key))
            for returned in (result.color, result.tap_depth, result.tap_surface_id, result.tap_age):
                self.assertFalse(np.shares_memory(returned, getattr(old, key)))


class MotionAdapterTests(unittest.TestCase):
    def test_pixel_units_follow_declared_producer_extent_not_storage(self):
        pixels = motion(2, 1, -2, 1)
        result = backward_pixel_motion_to_uv(pixels, (8, 4))
        np.testing.assert_array_equal(result, motion(2, 1, -0.25, 0.25, dtype=np.float64))

    def test_static_observed_raw_flow_removes_both_jitters(self):
        observed = motion(4, 2, 0.5, -0.5)
        result = observed_backward_flow_to_uv(observed, (4, 2), (0.25, -0.25), (-0.25, 0.25))
        np.testing.assert_array_equal(result, 0)

    def test_moving_observed_flow_adapter_matches_raw_coordinate_displacement(self):
        desired = motion(4, 2, -0.125, 0.25, dtype=np.float64)
        observed = desired * np.array([4, 2])[:, None, None] + np.array([0.5, -0.5])[:, None, None]
        result = observed_backward_flow_to_uv(observed, (4, 2), (0.25, -0.25), (-0.25, 0.25))
        np.testing.assert_array_equal(result, desired)
        coords = raw_previous_coordinates(result, (4, 2), (4, 2), (0.25, -0.25), (-0.25, 0.25))
        grid = current_coordinates((4, 2), (4, 2), (0, 0))
        np.testing.assert_array_equal(coords, grid + observed)

    def test_raw_jitter_adjustment_never_belongs_to_unjittered_history(self):
        flow = motion(4, 2)
        raw = raw_previous_coordinates(flow, (4, 2), (4, 2), (0.25, -0.25), (-0.25, 0.25))
        grid = current_coordinates((4, 2), (4, 2), (0, 0))
        np.testing.assert_array_equal(raw, grid + np.array([0.5, -0.5])[:, None, None])
        warped = reproject_history(history(4, 2), flow, (4, 2))
        np.testing.assert_array_equal(warped.color, history(4, 2).color)

    def test_raw_differing_extents_normalize_endpoints_independently(self):
        flow = motion(4, 2, 0.125, -0.25, dtype=np.float64)
        coords = raw_previous_coordinates(flow, (4, 2), (8, 6), (0.25, -0.25), (-0.25, 0.25))
        np.testing.assert_array_equal(coords[:, 0, 0], [2.25, -1.5])
        np.testing.assert_array_equal(coords[:, 1, 3], [8.25, 1.5])

    def test_adapter_nonfinite_inputs_remain_invalid(self):
        flow = motion(2, 1, np.nan, np.inf)
        normalized = backward_pixel_motion_to_uv(flow, (2, 1))
        raw = raw_previous_coordinates(flow, (2, 1), (2, 1), (0, 0), (0, 0))
        self.assertTrue(np.isnan(normalized[0]).all())
        self.assertTrue(np.isinf(raw[1]).all())


class MalformedInputTests(unittest.TestCase):
    def test_extent_and_jitter_validation(self):
        for bad in (
            None,
            3,
            [],
            [1],
            [1, 2, 3],
            [True, 2],
            [1.0, 2],
            [0, 2],
            [-1, 2],
            [MAX_SIDE + 1, 1],
            [1025, 1025],
            np.array(1),
        ):
            with self.subTest(extent=repr(bad)), self.assertRaises(ValueError):
                current_coordinates(bad, (2, 2), (0, 0))
        self.assertLess(MAX_PIXELS, 1025**2)
        for bad in (
            None,
            3,
            [],
            [0],
            [False, 0],
            [0.5, 0],
            [-0.501, 0],
            [np.nan, 0],
            [np.inf, 0],
            [10**400, 0],
            np.array(0),
        ):
            with self.subTest(jitter=repr(bad)), self.assertRaises(ValueError):
                current_coordinates((2, 2), (4, 4), bad)

    def test_current_rgb_and_coordinates_validation(self):
        source = history(2, 2).color
        coords = current_coordinates((2, 2), (4, 4), (0, 0))
        for bad in (
            source.tolist(),
            source[None],
            source[:2],
            source.astype(np.float64),
            np.full_like(source, np.nan),
        ):
            with self.subTest(shape=getattr(bad, "shape", None)), self.assertRaises(ValueError):
                reconstruct_current(bad, coords)
        for bad in (
            coords.tolist(),
            coords[None],
            coords[:1],
            coords.astype(np.int64),
            np.full_like(coords, np.inf),
        ):
            with self.subTest(shape=getattr(bad, "shape", None)), self.assertRaises(ValueError):
                reconstruct_current(source, bad)

    def test_auxiliary_shape_dtype_and_declared_output_validation(self):
        coords = current_coordinates((2, 2), (4, 4), (0, 0))
        for frame in (
            None,
            {},
            {"render_extent": (2, 2), "backward_uv": []},
            {"render_extent": (2, 2), "backward_uv": motion(4, 4)},
            {"render_extent": (2, 2), "surface_id": np.zeros((1, 2, 2), dtype=np.float32)},
            {"render_extent": (2, 2), "output_extent": (2, 2)},
        ):
            with self.subTest(frame=repr(frame)), self.assertRaises(ValueError):
                select_current_auxiliary(frame, coords)

    def test_history_and_motion_structure_validation(self):
        for bad in (None, {}, SimpleNamespace()):
            with self.subTest(history=bad), self.assertRaises(ValueError):
                reproject_history(bad, motion(), (8, 4))
        for key, bad in (
            ("output_extent", (4, 4)),
            ("color", np.zeros((1, 4, 8), dtype=np.float32)),
            ("valid", np.ones((1, 4, 8), dtype=np.uint8)),
            ("age", np.ones((1, 4, 8), dtype=np.float32)),
            ("depth", np.ones((1, 4, 8), dtype=np.float64)),
            ("surface_id", np.zeros((1, 4, 8), dtype=np.int32)),
        ):
            old = history()
            setattr(old, key, bad)
            with self.subTest(field=key), self.assertRaises(ValueError):
                reproject_history(old, motion(), (8, 4))
        for bad in (motion()[None], motion(4, 8), motion(dtype=np.int64), motion().tolist()):
            with (
                self.subTest(motion_shape=getattr(bad, "shape", None)),
                self.assertRaises(ValueError),
            ):
                reproject_history(history(), bad, (8, 4))

    def test_equal_extent_raw_adapter_rejects_mismatched_grid(self):
        with self.assertRaises(ValueError):
            observed_backward_flow_to_uv(motion(4, 2), (2, 4), (0, 0), (0, 0))
        with self.assertRaises(ValueError):
            raw_previous_coordinates(motion(4, 2), (2, 4), (4, 2), (0, 0), (0, 0))


if __name__ == "__main__":
    unittest.main()
