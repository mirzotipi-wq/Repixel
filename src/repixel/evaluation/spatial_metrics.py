"""NumPy spatial measurements for the explicit linear SDR image contract.

These are per-image numerical measurements, not trained-model or perceptual
quality evidence. See ``evaluation/spatial_protocol.md`` for the fixed SSIM
definition, source references, JSON conventions and aggregation boundaries.
No input is decoded, rescaled, clipped, rounded or implicitly converted.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real

import numpy as np

PROTOCOL_ID = "ReplicateResidual-SDR-v1"
COLOR_PROFILE = "linear_srgb_d65_sdr_v1"
PSNR_PROTOCOL = "PSNR-PooledRGB-LinearSDR-v1"
SSIM_PROTOCOL = "SSIM-Gaussian11-LinearSDR-RGB-v1"


@dataclass(frozen=True)
class ImageContract:
    """Caller declaration of pixel meaning, checked on every measurement.

    ``data_range`` is the nominal reference interval and fixes metric peak 1.
    It does not prohibit prediction overshoot. Only the selected values below
    are supported. Invalid declarations may be constructed for validation, but
    cannot be used to measure an image. Arrays cannot prove their own encoding.
    """

    protocol_id: str = PROTOCOL_ID
    color_profile: str = COLOR_PROFILE
    layout: str = "CHW"
    channel_order: str = "RGB"
    data_range: tuple[float, float] = (0.0, 1.0)
    exposure: float = 1.0


SDR_CONTRACT = ImageContract()


def _contract_record(contract, name):
    if type(contract) is not ImageContract:
        raise TypeError(f"{name} must be an ImageContract")
    for field, expected in (
        ("protocol_id", PROTOCOL_ID),
        ("color_profile", COLOR_PROFILE),
        ("layout", "CHW"),
        ("channel_order", "RGB"),
    ):
        value = getattr(contract, field)
        if not isinstance(value, str) or value != expected:
            raise ValueError(f"{name}.{field} must be {expected!r}")
    if not isinstance(contract.data_range, tuple) or len(contract.data_range) != 2:
        raise TypeError(f"{name}.data_range must be a two-number tuple")
    for value in (*contract.data_range, contract.exposure):
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
            raise TypeError(f"{name} range and exposure must be real numbers, not bool")
        try:
            finite = math.isfinite(value)
        except OverflowError:
            finite = False
        if not finite:
            raise ValueError(f"{name} range and exposure must be finite")
    if contract.data_range != (0.0, 1.0):
        raise ValueError(f"{name}.data_range must declare the nominal interval (0, 1)")
    if contract.exposure != 1.0:
        raise ValueError(f"{name}.exposure must be 1")
    return {
        "protocol_id": contract.protocol_id,
        "color_profile": contract.color_profile,
        "layout": contract.layout,
        "channel_order": contract.channel_order,
        "data_range": [float(value) for value in contract.data_range],
        "exposure": float(contract.exposure),
    }


def _array(image, name):
    if type(image) is not np.ndarray:
        raise TypeError(f"{name} must be an ordinary NumPy ndarray")
    if image.dtype != np.dtype("<f4"):
        raise TypeError(f"{name} must have little-endian float32 dtype")
    if image.ndim != 3 or image.shape[0] != 3 or any(size == 0 for size in image.shape):
        raise ValueError(f"{name} must have nonempty CHW shape [3, H, W]")
    if not np.isfinite(image).all():
        raise ValueError(f"{name} must contain only finite values, including cropped borders")


def _observed(image):
    return {
        "minimum": float(image.min()),
        "maximum": float(image.max()),
        "below_range_count": int(np.count_nonzero(image < 0)),
        "above_range_count": int(np.count_nonzero(image > 1)),
        "element_count": int(image.size),
    }


def _prepare(reference, prediction, reference_contract, prediction_contract, crop_border):
    declared_reference = _contract_record(reference_contract, "reference_contract")
    declared_prediction = _contract_record(prediction_contract, "prediction_contract")
    _array(reference, "reference")
    _array(prediction, "prediction")
    if reference.shape != prediction.shape:
        raise ValueError("reference and prediction shapes must match exactly; no broadcasting")
    if np.any(reference < 0) or np.any(reference > 1):
        raise ValueError("reference values must be in [0, 1], including cropped borders")
    if isinstance(crop_border, (bool, np.bool_)) or not isinstance(crop_border, (int, np.integer)):
        raise TypeError("crop_border must be an integer, not bool")
    border = int(crop_border)
    height, width = reference.shape[1:]
    if border < 0 or height <= 2 * border or width <= 2 * border:
        raise ValueError("crop_border must be nonnegative and retain a nonempty image")
    region = (slice(None), slice(border, height - border), slice(border, width - border))
    cropped_reference, cropped_prediction = reference[region], prediction[region]
    record = {
        "schema_version": 1,
        "implementation": "repixel.numpy.spatial_metrics.v1",
        "numpy_version": np.__version__,
        "contracts": {"reference": declared_reference, "prediction": declared_prediction},
        "preprocessing": {
            "input_shape": list(reference.shape),
            "evaluated_shape": list(cropped_reference.shape),
            "input_dtype": "float32",
            "input_byte_order": "little",
            "accumulation_dtype": "float64",
            "crop_border": border,
            "crop_units": "pixels_on_each_spatial_side",
            "crop_edges": {"top": border, "bottom": border, "left": border, "right": border},
            "clipping": "none",
            "color_conversion": "none",
            "resampling": "none",
            "quantization": "none",
            "prediction_range_policy": "finite_unclipped",
            "validation_extent": "complete_input_before_crop",
        },
        "observed_values": {
            "reference": _observed(reference),
            "prediction": _observed(prediction),
            "evaluated_prediction": _observed(cropped_prediction),
        },
        "metrics": {},
    }
    # Cast before arithmetic: both cancellation and float32 overflow matter.
    return cropped_reference.astype(np.float64), cropped_prediction.astype(np.float64), record


def _psnr(reference, prediction):
    squared_error = np.square(prediction - reference)
    error_sum = float(squared_error.sum(dtype=np.float64))
    element_count = int(squared_error.size)
    mse = error_sum / element_count
    if not math.isfinite(mse):
        raise ArithmeticError("float64 MSE accumulation was not finite")
    exact = mse == 0.0
    return {
        "protocol": PSNR_PROTOCOL,
        "value": "infinity" if exact else -10.0 * math.log10(mse),
        "status": "infinite" if exact else "ok",
        "reason": "zero_mse" if exact else None,
        "unit": "dB",
        "peak": 1.0,
        "mse": mse,
        "squared_error_sum": error_sum,
        "element_count": element_count,
        "aggregation": "pooled_RGB_squared_error_then_log",
    }


def _gaussian_window():
    coordinates = np.arange(-5, 6, dtype=np.float64)
    squared_radius = coordinates[:, None] ** 2 + coordinates[None, :] ** 2
    weights = np.exp(-squared_radius / (2 * 1.5**2))
    return weights / weights.sum(dtype=np.float64)


def _centered_windows(windows, weights):
    # Offset by each window's central pixel first. This keeps constant extreme
    # float32 predictions exactly constant and avoids E[x*x] - E[x]**2 loss.
    anchor = windows[..., 5, 5]
    centered = windows - anchor[..., None, None]
    offset = np.sum(centered * weights, axis=(-2, -1), dtype=np.float64)
    centered -= offset[..., None, None]
    return anchor + offset, centered


def _ssim(reference, prediction):
    height, width = reference.shape[1:]
    rows, columns = max(0, height - 10), max(0, width - 10)
    record = {
        "protocol": SSIM_PROTOCOL,
        "value": None,
        "status": "unavailable",
        "reason": "retained_image_smaller_than_11x11",
        "unit": "index",
        "window": {"shape": [11, 11], "weighting": "normalized_gaussian", "sigma": 1.5},
        "k1": 0.01,
        "k2": 0.03,
        "data_range": 1.0,
        "covariance": "weighted_population_centered_float64",
        "border_handling": "valid_windows_no_padding",
        "automatic_downsampling": False,
        "aggregation": "arithmetic_mean_of_valid_centers_then_equal_RGB_mean",
        "map_shape_per_channel": [rows, columns],
        "windows_per_channel": rows * columns,
        "per_channel": None,
    }
    if height < 11 or width < 11:
        return record
    weights = _gaussian_window()
    reference_windows = np.lib.stride_tricks.sliding_window_view(reference, (11, 11), axis=(1, 2))
    prediction_windows = np.lib.stride_tricks.sliding_window_view(prediction, (11, 11), axis=(1, 2))
    row_sums = np.empty((3, rows), dtype=np.float64)
    c1, c2 = 0.01**2, 0.03**2
    for row in range(rows):
        # Materialize only one row of windows at a time, not H*W*121 values.
        mean_x, centered_x = _centered_windows(reference_windows[:, row], weights)
        mean_y, centered_y = _centered_windows(prediction_windows[:, row], weights)
        variance_x = np.sum(weights * centered_x**2, axis=(-2, -1), dtype=np.float64)
        variance_y = np.sum(weights * centered_y**2, axis=(-2, -1), dtype=np.float64)
        covariance = np.sum(weights * (centered_x * centered_y), axis=(-2, -1), dtype=np.float64)
        luminance = (2 * mean_x * mean_y + c1) / (mean_x**2 + mean_y**2 + c1)
        contrast_structure = (2 * covariance + c2) / (variance_x + variance_y + c2)
        row_sums[:, row] = np.sum(luminance * contrast_structure, axis=1, dtype=np.float64)
    per_channel = row_sums.sum(axis=1, dtype=np.float64) / (rows * columns)
    if not np.isfinite(per_channel).all():
        raise ArithmeticError("float64 SSIM accumulation was not finite")
    record.update(
        value=float(per_channel.mean(dtype=np.float64)),
        status="ok",
        reason=None,
        per_channel=per_channel.tolist(),
    )
    return record


def measure_psnr(reference, prediction, *, reference_contract, prediction_contract, crop_border=0):
    """Return a JSON-safe record with ``metrics.psnr`` and full preprocessing.

    Inputs are finite, equal-shaped, ordinary CHW float32 RGB arrays. Reference
    values are [0, 1]; predictions may overshoot. Both contracts are required.
    A nonnegative integer crop removes that many pixels on every side after
    validating all input pixels. Default zero is the selected full-frame PSNR
    definition. Pooled float64 RGB MSE with peak 1 produces dB; exact identity
    returns ``value='infinity', status='infinite', reason='zero_mse'``.
    """
    reference, prediction, record = _prepare(
        reference, prediction, reference_contract, prediction_contract, crop_border
    )
    record["metrics"]["psnr"] = _psnr(reference, prediction)
    return record


def measure_ssim(reference, prediction, *, reference_contract, prediction_contract, crop_border=0):
    """Return ``metrics.ssim`` using the fixed Gaussian11 linear RGB protocol.

    The image and crop contract matches ``measure_psnr``. SSIM uses normalized
    11x11 Gaussian weights, sigma 1.5, weighted population statistics, K1=.01,
    K2=.03 and peak 1. Only fully contained windows are averaged, independently
    by channel and then equally over RGB. There is no grayscale conversion or
    downsampling. Retained height or width below 11 returns an explicit
    unavailable result with null value; the window is never shrunk.
    """
    reference, prediction, record = _prepare(
        reference, prediction, reference_contract, prediction_contract, crop_border
    )
    record["metrics"]["ssim"] = _ssim(reference, prediction)
    return record


def evaluate_spatial(
    reference,
    prediction,
    *,
    reference_contract,
    prediction_contract,
    crop_border=0,
    include_ssim=True,
):
    """Return both metrics after one validation and preprocessing pass.

    ``include_ssim=False`` explicitly records SSIM as not requested, with null
    value and a reason. This function does not aggregate images, run training,
    select checkpoints or decide model promotion. All returned values serialize
    using ``json.dumps(record, allow_nan=False)``.
    """
    if type(include_ssim) is not bool:
        raise TypeError("include_ssim must be bool")
    reference, prediction, record = _prepare(
        reference, prediction, reference_contract, prediction_contract, crop_border
    )
    record["metrics"]["psnr"] = _psnr(reference, prediction)
    record["metrics"]["ssim"] = (
        _ssim(reference, prediction)
        if include_ssim
        else {
            "protocol": SSIM_PROTOCOL,
            "value": None,
            "status": "not_requested",
            "reason": "include_ssim_false",
        }
    )
    return record
