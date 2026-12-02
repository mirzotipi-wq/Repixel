"""Original fixed fixtures, rational Hermite oracle and optional Torch comparison.

Reference literals were derived independently using exact rational arithmetic
for triangle/cubic and a 90-digit Decimal sine series for Lanczos. They are not
snapshots of repixel.baselines, Pillow or Torch. See evaluation/baselines.md.
"""

from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

import numpy as np

from repixel import baselines
from repixel.baselines import MODES, protocol_metadata, upscale


STEP_REFERENCE = {
    ("bilinear", 2): [0, 0.25, 0.75, 1],
    ("bilinear", 4): [0, 0, 0.125, 0.375, 0.625, 0.875, 1, 1],
    ("bicubic", 2): [-0.0703125, 0.203125, 0.796875, 1.0703125],
    ("bicubic", 4): [
        -0.0732421875,
        -0.0478515625,
        0.083984375,
        0.345703125,
        0.654296875,
        0.916015625,
        1.0478515625,
        1.0732421875,
    ],
    ("lanczos3", 2): [
        -0.10316235017406385,
        0.21039157608873646,
        0.7896084239112635,
        1.103162350174064,
    ],
    ("lanczos3", 4): [
        -0.1175378594977297,
        -0.06453763608169008,
        0.09189103104407638,
        0.34953153994153374,
        0.6504684600584663,
        0.9081089689559236,
        1.06453763608169,
        1.1175378594977297,
    ],
}

# First half of the symmetric response to a center impulse, indexed by input length.
IMPULSE_HALF_REFERENCE = {
    ("bilinear", 2, 3): [0, 0.25, 0.75],
    ("bilinear", 4, 3): [0, 0, 0.125, 0.375, 0.625, 0.875],
    ("bicubic", 2, 3): [-0.0703125, 0.2265625, 0.8671875],
    ("bicubic", 4, 3): [
        -0.0732421875,
        -0.0478515625,
        0.0908203125,
        0.3896484375,
        0.7275390625,
        0.9638671875,
    ],
    ("lanczos3", 2, 3): [-0.1332746355359615, 0.2710105682570789, 0.8927707740853273],
    ("lanczos3", 4, 3): [
        -0.14799629334447773,
        -0.08499389530082126,
        0.12065018192507976,
        0.4398197847470417,
        0.7680063195561959,
        0.9726466050376137,
    ],
    ("bilinear", 2, 5): [0, 0, 0, 0.25, 0.75],
    ("bilinear", 4, 5): [0, 0, 0, 0, 0, 0, 0.125, 0.375, 0.625, 0.875],
    ("bicubic", 2, 5): [0, -0.0234375, -0.0703125, 0.2265625, 0.8671875],
    ("bicubic", 4, 5): [
        0,
        0,
        -0.0068359375,
        -0.0439453125,
        -0.0732421875,
        -0.0478515625,
        0.0908203125,
        0.3896484375,
        0.7275390625,
        0.9638671875,
    ],
    ("lanczos3", 2, 5): [
        0.03011228536189766,
        -0.06799726302855179,
        -0.1332746355359615,
        0.2710105682570789,
        0.8927707740853273,
    ],
    ("lanczos3", 4, 5): [
        0.03045843384674804,
        0.02045625921913117,
        -0.030597802308295653,
        -0.10596184316379767,
        -0.14799629334447773,
        -0.08499389530082126,
        0.12065018192507976,
        0.4398197847470417,
        0.7680063195561959,
        0.9726466050376137,
    ],
}

LANCZOS_RAMP_HALF_REFERENCE = {
    2: [
        -0.01826251620304155,
        0.03928771369515083,
        0.17913958977477434,
        0.3150783012386668,
        0.44429433781685995,
    ],
    4: [
        -0.021769856412745415,
        -0.01102034421563973,
        0.01624263289759132,
        0.06872922337357888,
        0.14084725860187114,
        0.21600689802334117,
        0.2823770419180138,
        0.3481136882480113,
        0.41341931980324814,
        0.473196685743592,
    ],
}


def hermite_reference(samples, coordinate):
    """Exact central-difference Hermite construction, independent of kernel taps."""
    i = coordinate.numerator // coordinate.denominator
    t = coordinate - i

    def get(k):
        return samples[min(max(k, 0), len(samples) - 1)]

    left, right = get(i), get(i + 1)
    left_slope = (get(i + 1) - get(i - 1)) / 2
    right_slope = (get(i + 2) - get(i)) / 2
    return (
        (2 * t**3 - 3 * t**2 + 1) * left
        + (t**3 - 2 * t**2 + t) * left_slope
        + (-2 * t**3 + 3 * t**2) * right
        + (t**3 - t**2) * right_slope
    )


class BaselineNumericsTests(unittest.TestCase):
    def test_fixed_step_references_include_both_borders_and_unclipped_overshoot(self):
        source = np.broadcast_to(np.array([0, 1], dtype=np.float32), (3, 1, 2))
        for (mode, scale), values in STEP_REFERENCE.items():
            with self.subTest(mode=mode, scale=scale):
                actual = upscale(source, scale=scale, mode=mode)
                expected = np.broadcast_to(np.array(values, dtype=np.float32), actual.shape)
                np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-7)
                if mode != "bilinear":
                    self.assertLess(float(actual.min()), 0)
                    self.assertGreater(float(actual.max()), 1)

    def test_fixed_odd_2d_impulse_references_preserve_channels_and_separability(self):
        source = np.zeros((3, 3, 5), dtype=np.float32)
        source[1, 1, 2] = 1
        for mode in MODES:
            for scale in (2, 4):
                with self.subTest(mode=mode, scale=scale):
                    y = IMPULSE_HALF_REFERENCE[mode, scale, 3]
                    x = IMPULSE_HALF_REFERENCE[mode, scale, 5]
                    plane = np.outer(y + y[::-1], x + x[::-1]).astype(np.float32)
                    expected = np.zeros((3, 3 * scale, 5 * scale), dtype=np.float32)
                    expected[1] = plane
                    actual = upscale(source, scale=scale, mode=mode)
                    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-7)
                    np.testing.assert_array_equal(actual[[0, 2]], 0)

    def test_constants_odd_singleton_and_tiny_dimensions_at_both_scales(self):
        for mode in MODES:
            for scale in (2, 4):
                for height, width in ((1, 1), (1, 7), (3, 1), (5, 7)):
                    with self.subTest(mode=mode, scale=scale, shape=(height, width)):
                        colors = np.array([0, 0.375, 1], dtype=np.float32)[:, None, None]
                        source = np.broadcast_to(colors, (3, height, width))
                        actual = upscale(source, scale=scale, mode=mode)
                        expected = np.broadcast_to(colors, (3, height * scale, width * scale))
                        np.testing.assert_array_equal(actual, expected)

    def test_bilinear_ramp_uses_half_pixel_centers_with_edge_values(self):
        source = np.broadcast_to(np.arange(5, dtype=np.float32) / 4, (3, 3, 5))
        for scale in (2, 4):
            with self.subTest(scale=scale):
                coordinates = (np.arange(5 * scale) + 0.5) / scale - 0.5
                expected = np.clip(coordinates, 0, 4).astype(np.float32) / 4
                actual = upscale(source, scale=scale, mode="bilinear")
                np.testing.assert_array_equal(actual, np.broadcast_to(expected, actual.shape))

    def test_bicubic_matches_exact_hermite_oracle_at_asymmetric_interior_and_edges(self):
        values = np.random.default_rng(34).integers(0, 65, size=(3, 3, 5))
        source = values.astype(np.float32) / 64
        for scale in (2, 4):
            actual = upscale(source, scale=scale, mode="bicubic")
            for y, x in (
                (0, 0),
                (scale, 2 * scale),
                (2 * scale, scale),
                (3 * scale - 1, 5 * scale - 1),
            ):
                uy, ux = [Fraction(2 * v + 1, 2 * scale) - Fraction(1, 2) for v in (y, x)]
                for c in range(3):
                    with self.subTest(scale=scale, channel=c, position=(y, x)):
                        horizontal = [
                            hermite_reference([Fraction(int(v), 64) for v in row], ux)
                            for row in values[c]
                        ]
                        expected = np.float32(float(hermite_reference(horizontal, uy)))
                        self.assertEqual(actual[c, y, x], expected)

    def test_lanczos_fixed_ramp_exposes_normalization_and_boundary_convention(self):
        source = np.broadcast_to(np.arange(5, dtype=np.float32) / 4, (3, 1, 5))
        for scale in (2, 4):
            with self.subTest(scale=scale):
                left = LANCZOS_RAMP_HALF_REFERENCE[scale]
                expected = np.array(left + [1 - v for v in left[::-1]], dtype=np.float32)
                actual = upscale(source, scale=scale, mode="lanczos3")
                np.testing.assert_allclose(
                    actual, np.broadcast_to(expected, actual.shape), rtol=0, atol=1e-7
                )

    def test_native_four_is_not_two_successive_bilinear_twos(self):
        source = np.broadcast_to(np.array([0, 1], dtype=np.float32), (3, 1, 2))
        direct = upscale(source, scale=4, mode="bilinear")
        cascaded = upscale(upscale(source, scale=2, mode="bilinear"), scale=2, mode="bilinear")
        self.assertNotEqual(float(direct[0, 0, 1]), float(cascaded[0, 0, 1]))
        self.assertEqual(float(direct[0, 0, 1]), 0)
        self.assertEqual(float(cascaded[0, 0, 1]), 0.0625)

    def test_float64_intermediate_avoids_early_rounding(self):
        tiny = 3 * 2**-25
        source = np.full((3, 2, 2), tiny, dtype=np.float32)
        source[:, 0, 0] = 1
        actual = upscale(source, scale=2, mode="bilinear")
        expected = np.float32(float(Fraction(9, 16) + Fraction(7, 16) * Fraction(tiny)))
        self.assertEqual(actual[0, 1, 1], expected)
        rounded_horizontal = np.float32(0.75 + 0.25 * tiny)
        early = np.float32(float(rounded_horizontal) * 0.75 + tiny * 0.25)
        self.assertNotEqual(expected, early)

    def test_mirror_transpose_and_channel_permutation(self):
        source = np.random.default_rng(43).random((3, 5, 7), dtype=np.float32)
        for mode in MODES:
            for scale in (2, 4):
                with self.subTest(mode=mode, scale=scale):
                    actual = upscale(source, scale=scale, mode=mode)
                    mirrored = upscale(source[:, ::-1, ::-1], scale=scale, mode=mode)
                    transposed = upscale(source.transpose(0, 2, 1), scale=scale, mode=mode)
                    np.testing.assert_allclose(mirrored, actual[:, ::-1, ::-1], rtol=0, atol=1e-7)
                    np.testing.assert_allclose(
                        transposed, actual.transpose(0, 2, 1), rtol=0, atol=1e-7
                    )
                    permuted = upscale(source[[2, 0, 1]], scale=scale, mode=mode)
                    np.testing.assert_array_equal(permuted, actual[[2, 0, 1]])

    def test_row_chunk_boundaries_leave_exact_output_unchanged(self):
        source = np.random.default_rng(53).random((3, 5, 7), dtype=np.float32)
        for mode in MODES:
            for scale in (2, 4):
                with self.subTest(mode=mode, scale=scale):
                    expected = upscale(source, scale=scale, mode=mode)
                    with patch.object(baselines, "_CHUNK_PIXELS", 56):
                        actual = upscale(source, scale=scale, mode=mode)
                    np.testing.assert_array_equal(actual, expected)


class BaselineContractTests(unittest.TestCase):
    def test_readonly_strided_storage_is_accepted_without_aliasing_or_mutation(self):
        source = np.linspace(0, 1, 3 * 5 * 7, dtype=np.float32).reshape(3, 5, 7)
        source.setflags(write=False)
        source = source[:, ::-1, ::-1]
        before = source.copy()
        for mode in MODES:
            for scale in (2, 4):
                with self.subTest(mode=mode, scale=scale):
                    actual = upscale(source, scale=scale, mode=mode)
                    self.assertEqual(actual.dtype.str, "<f4")
                    self.assertEqual(actual.shape, (3, 5 * scale, 7 * scale))
                    self.assertTrue(actual.flags.c_contiguous)
                    self.assertFalse(np.shares_memory(actual, source))
                    actual[:] = 0
                    np.testing.assert_array_equal(source, before)

    def test_repeats_default_mode_and_rng_are_stable(self):
        source = np.random.default_rng(71).random((3, 3, 5), dtype=np.float32)
        numpy_state, python_state = np.random.get_state(), random.getstate()
        for mode in MODES:
            for scale in (2, 4):
                with self.subTest(mode=mode, scale=scale):
                    first = upscale(source, scale=scale, mode=mode)
                    second = upscale(source, scale=scale, mode=mode)
                    np.testing.assert_array_equal(first, second)
        np.testing.assert_array_equal(
            upscale(source, scale=2), upscale(source, scale=2, mode="bicubic")
        )
        for before, after in zip(numpy_state, np.random.get_state()):
            np.testing.assert_equal(before, after)
        self.assertEqual(python_state, random.getstate())

    def test_invalid_scales_modes_types_layouts_and_empty_extents(self):
        valid = np.zeros((3, 2, 2), dtype=np.float32)
        for scale in (0, 1, 3, -2, 2.0, "2", True, np.bool_(False), None, (2, 2)):
            with self.subTest(scale=scale), self.assertRaises((TypeError, ValueError)):
                upscale(valid, scale=scale)
            with self.assertRaises((TypeError, ValueError)):
                protocol_metadata(scale=scale)
        for mode in ("nearest", "lanczos", "BICUBIC", "", 2, None, ["bicubic"]):
            with self.subTest(mode=mode), self.assertRaises((TypeError, ValueError)):
                upscale(valid, scale=2, mode=mode)
            with self.assertRaises((TypeError, ValueError)):
                protocol_metadata(scale=2, mode=mode)
        invalid = [
            valid.tolist(),
            np.ma.zeros((3, 2, 2), dtype=np.float32),
            valid.astype(np.float64),
            valid.astype(np.float16),
            valid.astype(np.uint8),
            valid.astype(">f4"),
            valid.astype(object),
            valid.astype(np.complex64),
            np.zeros((2, 2), dtype=np.float32),
            np.zeros((5, 7, 3), dtype=np.float32),
            np.zeros((1, 3, 2, 2), dtype=np.float32),
            np.zeros((4, 2, 2), dtype=np.float32),
            np.zeros((3, 0, 2), dtype=np.float32),
            np.zeros((3, 2, 0), dtype=np.float32),
        ]
        for source in invalid:
            with self.subTest(shape=getattr(source, "shape", None)):
                with self.assertRaises((TypeError, ValueError)):
                    upscale(source, scale=2)

    def test_nonfinite_and_out_of_range_samples_are_rejected_at_every_border(self):
        for value in (
            np.nan,
            np.inf,
            -np.inf,
            -np.finfo(np.float32).eps,
            1 + np.finfo(np.float32).eps,
        ):
            for location in ((0, 0), (2, 4)):
                for mode in MODES:
                    for scale in (2, 4):
                        with self.subTest(value=value, location=location, mode=mode, scale=scale):
                            source = np.zeros((3, 3, 5), dtype=np.float32)
                            source[2, location[0], location[1]] = value
                            with self.assertRaises(ValueError):
                                upscale(source, scale=scale, mode=mode)

    def test_size_limits_reject_before_pixel_scan_or_work_allocation(self):
        for scale in (2, 4):
            for shape in ((3, 1, 16_384 // scale + 1), (3, 8192 // scale, 8192 // scale)):
                with self.subTest(scale=scale, shape=shape):
                    source = np.broadcast_to(np.float32(np.nan), shape)
                    with patch.object(np, "isfinite", side_effect=AssertionError("scanned input")):
                        with self.assertRaisesRegex(ValueError, "size limit"):
                            upscale(source, scale=scale)

    def test_metadata_is_complete_json_safe_fresh_and_matches_requested_settings(self):
        for mode, radius in zip(MODES, (1, 2, 3)):
            for scale in (2, 4):
                with self.subTest(mode=mode, scale=scale):
                    value = protocol_metadata(scale=np.int64(scale), mode=mode)
                    self.assertEqual(value, json.loads(json.dumps(value, allow_nan=False)))
                    self.assertEqual(value["mode"], mode)
                    self.assertEqual(value["scale"], scale)
                    self.assertEqual(value["protocol_id"], "ReplicateResidual-SDR-v1")
                    self.assertEqual(value["color_profile"], "linear_srgb_d65_sdr_v1")
                    self.assertEqual(value["output_range"], "unclipped")
                    self.assertEqual(value["precision"]["intermediate"], "float64")
                    self.assertEqual(value["versions"]["numpy"], np.__version__)
                    self.assertEqual(value["versions"]["python"], sys.version.split()[0])
                    self.assertEqual(value["kernel"]["radius"], radius)
                    self.assertEqual(value["kernel"]["taps_per_axis"], 2 * radius)
                    coefficient = -0.5 if mode == "bicubic" else None
                    self.assertEqual(value["kernel"]["cubic_coefficient"], coefficient)
                    self.assertEqual(
                        value["preprocessing"]["transfer_function"], "identity_linear_light"
                    )
                    self.assertEqual(value["preprocessing"]["clipping"], "none")
                    value["channels"][0] = "mutated"
                    value["kernel"]["radius"] = 99
                    fresh = protocol_metadata(scale=scale, mode=mode)
                    self.assertEqual(fresh["channels"], ["R", "G", "B"])
                    self.assertEqual(fresh["kernel"]["radius"], radius)

    def test_numpy_only_execution_does_not_import_torch_or_pillow(self):
        source_dir = str(Path(__file__).resolve().parents[1] / "src")
        code = """
import builtins, sys
sys.path.insert(0, sys.argv[1])
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name.split('.')[0] in {'torch', 'PIL'}:
        raise AssertionError('unexpected optional import: ' + name)
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
import numpy as np
from repixel.baselines import MODES, protocol_metadata, upscale
for mode in MODES:
    image = upscale(np.zeros((3, 1, 1), dtype=np.float32), scale=4, mode=mode)
    assert image.shape == (3, 4, 4)
    assert protocol_metadata(scale=4, mode=mode)['backend'] == 'numpy_cpu'
"""
        result = subprocess.run(
            [sys.executable, "-c", code, source_dir], capture_output=True, text=True, timeout=15
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


@unittest.skipUnless(importlib.util.find_spec("torch"), "optional CPU Torch comparison unavailable")
class TorchBilinearComparisonTests(unittest.TestCase):
    def test_cpu_fp32_bilinear_half_pixel_geometry_with_declared_tolerance(self):
        import torch

        for height, width in ((1, 1), (1, 5), (3, 1), (5, 7), (17, 19)):
            source = np.random.default_rng(34).random((3, height, width), dtype=np.float32)
            tensor = torch.from_numpy(source[None])
            for scale in (2, 4):
                with self.subTest(shape=source.shape, scale=scale):
                    expected = torch.nn.functional.interpolate(
                        tensor,
                        scale_factor=scale,
                        mode="bilinear",
                        align_corners=False,
                        recompute_scale_factor=False,
                        antialias=False,
                    ).numpy()[0]
                    actual = upscale(source, scale=scale, mode="bilinear")
                    np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-7)


if __name__ == "__main__":
    unittest.main()
