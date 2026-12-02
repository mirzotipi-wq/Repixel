"""Original analytic controls for the optional motion adapter."""

import unittest
from unittest.mock import patch

import numpy as np

from repixel.temporal.optical_flow import (
    FlowConfig,
    estimate_translation_flow,
    resolve_motion,
)


def sample_translation(previous, dx, dy):
    """Independent scalar bilinear fixture, observed backward raw displacement."""
    _, height, width = previous.shape
    current = np.empty_like(previous)
    for y in range(height):
        for x in range(width):
            px, py = np.clip(x + dx, 0, width - 1), np.clip(y + dy, 0, height - 1)
            ix, iy = int(np.floor(px)), int(np.floor(py))
            fx, fy = px - ix, py - iy
            current[:, y, x] = (
                previous[:, iy, ix] * (1 - fx) * (1 - fy)
                + previous[:, iy, min(ix + 1, width - 1)] * fx * (1 - fy)
                + previous[:, min(iy + 1, height - 1), ix] * (1 - fx) * fy
                + previous[:, min(iy + 1, height - 1), min(ix + 1, width - 1)] * fx * fy
            )
    return current


class OpticalFlowTests(unittest.TestCase):
    def setUp(self):
        self.previous = np.random.default_rng(53).uniform(0.1, 0.9, (3, 18, 22)).astype(np.float32)

    def test_integer_translations_direction_units_and_borders(self):
        for dx, dy in [(-2, 0), (1, -1), (0, 2), (0, 0)]:
            with self.subTest(dx=dx, dy=dy):
                current = sample_translation(self.previous, dx, dy)
                result = estimate_translation_flow(
                    current, self.previous, config=FlowConfig(step=1)
                )
                self.assertEqual(result.status, "available")
                self.assertEqual(result.diagnostics["observed_backward_pixels"], [dx, dy])
                self.assertGreater(result.valid.sum(), 200)
                expected = np.array([dx / 22, dy / 18])
                error = (result.backward_uv[:, result.valid[0]].T - expected) * [22, 18]
                self.assertLess(float(np.linalg.norm(error, axis=1).max()), 1e-6)
                yy, xx = np.mgrid[:18, :22]
                outside = (xx + dx < 0) | (xx + dx > 21) | (yy + dy < 0) | (yy + dy > 17)
                self.assertFalse(result.valid[0, outside].any())
                self.assertTrue((result.confidence[~result.valid] == 0).all())
                self.assertTrue((result.backward_uv[:, ~result.valid[0]] == 0).all())

    def test_subpixel_translation_error_is_measured(self):
        # Analytic smooth, textured signal keeps both resampling directions observable.
        yy, xx = np.mgrid[:18, :22]
        previous = np.stack(
            [
                0.5 + 0.22 * np.sin(xx * 0.63 + yy * 0.37),
                0.5 + 0.2 * np.sin(xx * 0.41 - yy * 0.73),
                0.5 + 0.18 * np.cos(xx * 0.79 + yy * 0.51),
            ]
        ).astype(np.float32)
        current = sample_translation(previous, -1.5, 0.5)
        result = estimate_translation_flow(current, previous)
        self.assertGreater(int(result.valid.sum()), 100)
        observed = np.array(result.diagnostics["observed_backward_pixels"])
        self.assertLessEqual(float(np.linalg.norm(observed - [-1.5, 0.5])), 0.5)
        self.assertLessEqual(result.diagnostics["bidirectional_residual_pixels"], 0.5)

    def test_jitter_is_removed_once(self):
        current = sample_translation(self.previous, -1, 0)
        result = estimate_translation_flow(
            current,
            self.previous,
            current_jitter=(0.25, -0.25),
            previous_jitter=(-0.25, 0.25),
            config=FlowConfig(step=1),
        )
        expected = np.array([-1.5 / 22, 0.5 / 18], np.float32)
        np.testing.assert_array_equal(result.backward_uv[:, result.valid[0]][:, 0], expected)

    def test_uniform_and_periodic_ambiguity_are_rejected(self):
        uniform = np.full((3, 18, 22), 0.4, np.float32)
        checker = np.broadcast_to((np.indices((18, 22)).sum(0) % 2)[None], uniform.shape).astype(
            np.float32
        )
        for image in (uniform, checker):
            result = estimate_translation_flow(image, image, config=FlowConfig(step=1))
            self.assertFalse(result.valid.any())
            self.assertEqual(result.diagnostics["ambiguity_score"], 0)

    def test_large_brightness_error_and_unrelated_images_reject(self):
        for current in (
            self.previous * 0.1,
            np.random.default_rng(54).uniform(0.1, 0.9, self.previous.shape).astype(np.float32),
        ):
            result = estimate_translation_flow(current, self.previous, config=FlowConfig(step=1))
            self.assertFalse(result.valid.any())

    def test_disabled_and_missing_previous_are_explicitly_unavailable(self):
        for kwargs in ({}, {"previous": self.previous}, {"allow_estimation": True}):
            result = resolve_motion(self.previous, **kwargs)
            self.assertEqual(result.status, "unavailable")
            self.assertFalse(result.valid.any())
            self.assertFalse(result.confidence.any())

    def test_estimation_opt_in_no_network_no_weights(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")):
            result = resolve_motion(self.previous, self.previous, allow_estimation=True)
        self.assertEqual(result.backend, "translation_search")
        self.assertTrue(result.valid.any())
        self.assertFalse(result.diagnostics["weights_downloaded"])
        self.assertIn("Apache-2.0", result.license)

    def test_engine_vectors_have_precedence_and_owned_outputs(self):
        vectors = np.ones((2, 18, 22), np.float32) * 0.125
        with patch(
            "repixel.temporal.optical_flow.estimate_translation_flow",
            side_effect=AssertionError("must use engine"),
        ):
            result = resolve_motion(self.previous, backward_uv=vectors, allow_estimation=True)
        vectors[:] = 0
        self.assertTrue((result.backward_uv == 0.125).all())
        self.assertEqual(result.backend, "engine")
        self.assertTrue(result.valid.all())

    def test_invalid_engine_pixels_and_low_confidence_are_rejected(self):
        vectors = np.zeros((2, 18, 22), np.float32)
        vectors[0, 0, 0], vectors[1, 0, 1] = np.nan, np.inf
        confidence = np.ones((1, 18, 22), np.float32)
        confidence[0, 0, 2:6] = [np.nan, -1, 1.1, 0.1]
        valid = np.ones((1, 18, 22), bool)
        valid[0, 0, 6] = False
        result = resolve_motion(
            self.previous, backward_uv=vectors, engine_confidence=confidence, engine_valid=valid
        )
        self.assertFalse(result.valid[0, 0, :7].any())
        self.assertTrue(result.valid[0, 1:].all())
        self.assertTrue(np.isfinite(result.backward_uv).all())
        self.assertTrue(np.isfinite(result.confidence).all())

    def test_bounds_and_work_budget_return_unavailable(self):
        tiny = self.previous[:, :3, :3].copy()
        self.assertEqual(estimate_translation_flow(tiny, tiny).status, "unavailable")
        result = estimate_translation_flow(
            self.previous, self.previous, config=FlowConfig(max_pixel_candidates=1)
        )
        self.assertEqual(result.status, "unavailable")
        self.assertIn("budget", result.reason)

    def test_invalid_config_and_images_fail(self):
        for kwargs in (
            {"max_displacement": 0},
            {"max_displacement": True},
            {"step": 0.3},
            {"step": True},
            {"step": 0.5 + 0j},
            {"step": np.array(0.5)},
            {"step": np.array([0.5])},
            {"step": "0.5"},
            {"min_confidence": np.nan},
            {"max_mse": 0},
            {"min_texture_variance": -1},
            {"max_pixel_candidates": 16_000_001},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                FlowConfig(**kwargs)
        for image in (
            self.previous.astype(np.float64),
            self.previous[0],
            self.previous * 2,
            np.full_like(self.previous, np.nan),
            np.empty((3, 0, 5), np.float32),
        ):
            with self.assertRaises(ValueError):
                estimate_translation_flow(image, self.previous)
        with self.assertRaises(ValueError):
            estimate_translation_flow(self.previous, self.previous[:, :, :-1])
        for jitter in ([True, 0], [0.5, 0], [np.nan, 0], [0]):
            with self.assertRaises(ValueError):
                estimate_translation_flow(self.previous, self.previous, current_jitter=jitter)

    def test_malformed_engine_inputs_fail_without_estimation(self):
        for kwargs in (
            {"engine_valid": np.ones((1, 18, 22), bool)},
            {"allow_estimation": "yes"},
            {"backward_uv": np.zeros((2, 18, 22), np.float64)},
            {
                "backward_uv": np.zeros((2, 18, 22), np.float32),
                "engine_valid": np.ones((18, 22), bool),
            },
            {
                "backward_uv": np.zeros((2, 18, 22), np.float32),
                "engine_confidence": np.ones((1, 18, 22), np.float64),
            },
        ):
            with self.subTest(kwargs=list(kwargs)), self.assertRaises(ValueError):
                resolve_motion(self.previous, **kwargs)


if __name__ == "__main__":
    unittest.main()
