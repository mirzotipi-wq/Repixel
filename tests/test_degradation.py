"""Independent geometry, precision, provenance and input rejection checks."""

import inspect
import json
from pathlib import Path
import random
import unittest

import numpy as np

from repixel.data.degradation import COLOR_PROFILE, METHOD, PROTOCOL_ID, make_pair


class DegradationTests(unittest.TestCase):
    def pair(self, hr, scale=2, **kwargs):
        return make_pair(hr, scale=scale, source_id="original:fixture:17", seed=17, **kwargs)

    def test_frozen_public_signature(self):
        self.assertEqual(
            str(inspect.signature(make_pair)),
            "(hr, *, scale, source_id, seed, crop_origin=(0, 0))",
        )

    def test_constants_at_both_scales_and_singleton_lr_dimensions(self):
        for scale in (2, 4):
            for height, width in ((1, 1), (1, 7), (3, 1), (7, 5)):
                with self.subTest(scale=scale, lr_size=(height, width)):
                    hr = np.empty((3, scale * height, scale * width), dtype=np.float32)
                    hr[:] = np.array([0, 0.375, 1], dtype=np.float32)[:, None, None]
                    lr, target, _ = self.pair(hr, scale)
                    self.assertEqual(lr.shape, (3, height, width))
                    np.testing.assert_array_equal(lr, hr[:, ::scale, ::scale])
                    np.testing.assert_array_equal(target, hr)

    def test_odd_sizes_trim_bottom_and_right_only(self):
        hr = np.arange(3 * 5 * 7, dtype=np.float32).reshape(3, 5, 7) / np.float32(105)
        for scale, retained, lr_size, discard in (
            (2, [4, 6], [2, 3], (1, 1)),
            (4, [4, 4], [1, 1], (1, 3)),
        ):
            with self.subTest(scale=scale):
                lr, target, metadata = self.pair(hr, scale)
                self.assertEqual(metadata["original_hr_size"], [5, 7])
                self.assertEqual(metadata["retained_hr_size"], retained)
                self.assertEqual(metadata["lr_size"], lr_size)
                self.assertEqual(metadata["discarded_bottom"], discard[0])
                self.assertEqual(metadata["discarded_right"], discard[1])
                np.testing.assert_array_equal(target, hr[:, : retained[0], : retained[1]])
                # Scalar loop oracle does not share the implementation's reshape/reduction.
                expected = np.empty_like(lr)
                for c in range(3):
                    for y in range(lr_size[0]):
                        for x in range(lr_size[1]):
                            block = hr[c, y * scale : (y + 1) * scale, x * scale : (x + 1) * scale]
                            expected[c, y, x] = sum(float(v) for v in block.flat) / scale**2
                np.testing.assert_array_equal(lr, expected)

    def test_every_impulse_phase_and_channel_is_aligned(self):
        for scale in (2, 4):
            for y in range(scale):
                for x in range(scale):
                    for channel in range(3):
                        with self.subTest(scale=scale, phase=(y, x), channel=channel):
                            hr = np.zeros((3, scale * 3, scale * 4), dtype=np.float32)
                            hr[channel, scale + y, 2 * scale + x] = 1
                            lr, _, _ = self.pair(hr, scale)
                            expected = np.zeros((3, 3, 4), dtype=np.float32)
                            expected[channel, 1, 2] = 1 / scale**2
                            np.testing.assert_array_equal(lr, expected)

    def test_checkerboard_has_exact_half_means(self):
        for scale in (2, 4):
            y, x = np.indices((scale * 5 + 1, scale * 3 + 1))
            pattern = ((y + x) % 2).astype(np.float32)
            hr = np.stack([pattern, 1 - pattern, pattern])
            lr, _, _ = self.pair(hr, scale)
            np.testing.assert_array_equal(lr, np.full((3, 5, 3), 0.5, dtype=np.float32))

    def test_float64_accumulation_before_float32_narrowing(self):
        for scale in (2, 4):
            hr = np.full((3, scale, scale), np.float32(2**-25), dtype=np.float32)
            hr[:, 0, 0] = 1
            lr, target, _ = self.pair(hr, scale)
            exact = np.float32((1 + (scale * scale - 1) * 2**-25) / scale**2)
            np.testing.assert_array_equal(lr, np.full((3, 1, 1), exact, dtype=np.float32))
            # In particular, the 2x result differs from summing these values in float32.
            if scale == 2:
                self.assertNotEqual(lr[0, 0, 0], np.mean(target[0], dtype=np.float32))

    def test_supplied_patch_origin_preserves_global_block_phase(self):
        for scale in (2, 4):
            rng = np.random.default_rng(52)
            source = rng.random((3, scale * 5, scale * 7), dtype=np.float32)
            full_lr, _, _ = self.pair(source, scale)
            patch = source[:, scale : scale * 4, scale * 2 : scale * 6]
            patch_lr, target, metadata = self.pair(patch, scale, crop_origin=(scale, scale * 2))
            np.testing.assert_array_equal(patch_lr, full_lr[:, 1:4, 2:6])
            np.testing.assert_array_equal(target, patch)
            self.assertEqual(metadata["crop_origin"], [scale, 2 * scale])
            self.assertEqual(metadata["lr_crop_origin"], [1, 2])
            self.assertEqual(metadata["crop_origin_units"], "hr_pixels_yx")
            self.assertEqual(metadata["source_id"], "original:fixture:17")

    def test_determinism_provenance_and_rng_state_are_preserved(self):
        hr = np.random.default_rng(14).random((3, 9, 13), dtype=np.float32)
        numpy_state, python_state = np.random.get_state(), random.getstate()
        first = self.pair(hr, 4)
        second = self.pair(hr, 4)
        np.testing.assert_array_equal(first[0], second[0])
        np.testing.assert_array_equal(first[1], second[1])
        self.assertEqual(first[2], second[2])
        self.assertEqual(first[2], json.loads(json.dumps(first[2], allow_nan=False)))
        other = make_pair(hr, scale=4, source_id="original:fixture:17", seed=-19)
        np.testing.assert_array_equal(first[0], other[0])
        self.assertEqual(other[2]["seed"], -19)
        new_numpy_state = np.random.get_state()
        for before, after in zip(numpy_state, new_numpy_state):
            np.testing.assert_equal(before, after)
        self.assertEqual(python_state, random.getstate())
        self.assertEqual(first[2]["protocol_id"], PROTOCOL_ID)
        self.assertEqual(first[2]["color_profile"], COLOR_PROFILE)
        self.assertEqual(first[2]["exposure"], 1.0)
        self.assertEqual(first[2]["method"], METHOD)
        first[2]["parameters"]["kernel_size"][0] = 100
        self.assertEqual(second[2]["parameters"]["kernel_size"], [4, 4])

    def test_noncontiguous_readonly_input_and_independent_output_storage(self):
        source = np.linspace(0, 1, 3 * 9 * 13, dtype=np.float32).reshape(3, 9, 13)
        source.setflags(write=False)
        hr = source[:, ::-1, ::-1]
        before = hr.copy()
        lr, target, _ = self.pair(hr, 4)
        for array in (lr, target):
            self.assertTrue(array.flags.c_contiguous)
            self.assertEqual(array.dtype.str, "<f4")
            self.assertFalse(np.shares_memory(array, hr))
        self.assertFalse(np.shares_memory(lr, target))
        target[:] = 0
        lr[:] = 1
        np.testing.assert_array_equal(hr, before)

    def test_reject_invalid_dtype_layout_and_too_small_geometry(self):
        bad = [
            [[[0.0] * 4] * 4] * 3,
            np.zeros((3, 4, 4), dtype=np.float64),
            np.zeros((3, 4, 4), dtype=np.uint8),
            np.zeros((3, 4, 4), dtype=">f4"),
            np.zeros((4, 4), dtype=np.float32),
            np.zeros((4, 6, 3), dtype=np.float32),
            np.zeros((1, 3, 4, 4), dtype=np.float32),
            np.zeros((1, 4, 4), dtype=np.float32),
            np.zeros((3, 0, 4), dtype=np.float32),
            np.zeros((3, 4, 1), dtype=np.float32),
            np.zeros((3, 1, 1), dtype=np.float32),
            np.ma.zeros((3, 4, 4), dtype=np.float32),
        ]
        for hr in bad:
            with self.subTest(shape=getattr(hr, "shape", None), dtype=getattr(hr, "dtype", None)):
                with self.assertRaises((ValueError, TypeError)):
                    self.pair(hr)
        with self.assertRaises(ValueError):
            self.pair(np.zeros((3, 3, 8), dtype=np.float32), 4)

    def test_reject_nonfinite_and_out_of_range_even_in_discarded_border(self):
        for value in (np.nan, np.inf, -np.inf, -0.001, 1.001):
            for location in ((0, 0), (4, 4)):
                with self.subTest(value=value, location=location):
                    hr = np.zeros((3, 5, 5), dtype=np.float32)
                    hr[0, location[0], location[1]] = value
                    with self.assertRaises(ValueError):
                        self.pair(hr)

    def test_reject_invalid_parameters_and_misaligned_origins(self):
        hr = np.zeros((3, 8, 8), dtype=np.float32)
        invalid = (
            ("scale", (0, 1, 3, -2, 2.0, "2", True, np.bool_(True))),
            ("seed", (None, 0.5, "7", True, np.bool_(False))),
            ("source_id", (None, 12, "", " \n ")),
            (
                "crop_origin",
                (None, "00", (0,), (0, 0, 0), (-2, 0), (1, 0), (0, 3), (0.0, 0), (False, 0)),
            ),
        )
        for key, values in invalid:
            for value in values:
                with self.subTest(key=key, value=value):
                    args = dict(scale=2, source_id="source", seed=3)
                    args[key] = value
                    with self.assertRaises((TypeError, ValueError)):
                        make_pair(hr, **args)
        with self.assertRaises(ValueError):
            self.pair(hr, 4, crop_origin=(2, 0))

    def test_numpy_integer_metadata_is_json_serializable(self):
        _, _, metadata = make_pair(
            np.zeros((3, 8, 8), dtype=np.float32),
            scale=np.int64(4),
            source_id="source",
            seed=np.int32(6),
            crop_origin=[np.int64(4), np.int32(8)],
        )
        self.assertEqual(metadata, json.loads(json.dumps(metadata, allow_nan=False)))

    def test_configuration_freezes_selected_protocol_without_noise_or_blur(self):
        config = json.loads(
            (Path(__file__).resolve().parents[1] / "configs/data/degradation.json").read_text()
        )
        _, _, metadata = self.pair(np.zeros((3, 4, 4), dtype=np.float32))
        for key in ("protocol_id", "method", "color_profile", "exposure"):
            self.assertEqual(config[key], metadata[key])
        self.assertEqual(config["scales"], [2, 4])
        self.assertEqual(config["selected_stages"], ["P0", "S1"])
        self.assertEqual(config["additional_profiles"], [])
        for key in ("blur", "noise"):
            self.assertIsNone(config["parameters"][key])
            self.assertIsNone(metadata["parameters"][key])
            with self.assertRaises(TypeError):
                self.pair(np.zeros((3, 4, 4), dtype=np.float32), **{key: 0.1})
        for key in ("kernel", "accumulation_dtype", "output_dtype"):
            self.assertEqual(config["parameters"][key], metadata["parameters"][key])


if __name__ == "__main__":
    unittest.main()
