"""Optional, bounded motion estimation without assets or implicit downloads.

The original Apache-2.0 estimator fits ONE global translation to small equal-size
linear-SDR images. It is a diagnostic fallback, not general scene optical flow.
Engine vectors take precedence. Estimated displacements between raw sample grids
are converted to backward jitter-free UV as (observed - J_current + J_previous)/R.
Confidence is an ambiguity/photometric/texture heuristic, not a probability.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math

import numpy as np


@dataclass(frozen=True)
class FlowConfig:
    max_displacement: int = 2
    step: float = 0.5
    min_confidence: float = 0.2
    max_mse: float = 0.01
    min_texture_variance: float = 1e-5
    max_pixel_candidates: int = 16_000_000

    def __post_init__(self):
        if type(self.max_displacement) is not int or not 1 <= self.max_displacement <= 8:
            raise ValueError("max_displacement must be an integer in [1,8]")
        if (
            isinstance(self.step, (bool, np.bool_))
            or not isinstance(self.step, (int, float, np.integer, np.floating))
            or self.step not in (0.25, 0.5, 1.0)
        ):
            raise ValueError("step must be 0.25, 0.5 or 1 raw pixel")
        for name, lo, hi in (
            ("min_confidence", 0, 1),
            ("max_mse", 0, 1),
            ("min_texture_variance", 0, 1),
        ):
            value = getattr(self, name)
            if (
                isinstance(value, (bool, np.bool_))
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not lo < value <= hi
            ):
                raise ValueError(f"{name} must be finite in ({lo},{hi}]")
        if (
            type(self.max_pixel_candidates) is not int
            or not 1 <= self.max_pixel_candidates <= 16_000_000
        ):
            raise ValueError("max_pixel_candidates must be an integer in [1,16000000]")


@dataclass(frozen=True)
class FlowEstimate:
    backward_uv: np.ndarray
    confidence: np.ndarray
    valid: np.ndarray
    backend: str
    status: str
    reason: str
    diagnostics: dict = field(default_factory=dict)
    license: str = "Apache-2.0 (original RePixel implementation; no model weights)"


def _image(value, name):
    if (
        not isinstance(value, np.ndarray)
        or value.dtype != np.float32
        or value.ndim != 3
        or value.shape[0] != 3
        or min(value.shape[1:]) < 1
        or value.shape[1] * value.shape[2] > 1_048_576
        or not np.isfinite(value).all()
        or np.any(value < 0)
        or np.any(value > 1)
    ):
        raise ValueError(f"{name} must be finite FP32 CHW linear-SDR RGB in [0,1]")
    return value


def _jitter(value, name):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{name} must be a two-element xy list or tuple")
    if any(
        isinstance(v, (bool, np.bool_))
        or not isinstance(v, (int, float, np.integer, np.floating))
        or not math.isfinite(float(v))
        or not -0.5 <= v < 0.5
        for v in value
    ):
        raise ValueError(f"{name} must be finite and lie in [-0.5,0.5)")
    return np.asarray(value, dtype=np.float64)


def _empty(height, width, reason, backend="unavailable"):
    return FlowEstimate(
        np.zeros((2, height, width), np.float32),
        np.zeros((1, height, width), np.float32),
        np.zeros((1, height, width), bool),
        backend,
        "unavailable",
        reason,
    )


def _sample(image, dx, dy):
    """Sample observed raw displacement with explicit complete-support bounds."""
    _, height, width = image.shape
    x, y = np.meshgrid(np.arange(width, dtype=np.float64), np.arange(height, dtype=np.float64))
    x, y = x + dx, y + dy
    valid = (x >= 0) & (x <= width - 1) & (y >= 0) & (y <= height - 1)
    # Clipping here only makes safe indices; invalid samples are never accepted.
    x, y = np.clip(x, 0, width - 1), np.clip(y, 0, height - 1)
    x0, y0 = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    x1, y1 = np.minimum(x0 + 1, width - 1), np.minimum(y0 + 1, height - 1)
    fx, fy = x - x0, y - y0
    result = (
        image[:, y0, x0] * (1 - fx) * (1 - fy)
        + image[:, y0, x1] * fx * (1 - fy)
        + image[:, y1, x0] * (1 - fx) * fy
        + image[:, y1, x1] * fx * fy
    )
    return result, valid


def _search(current, previous, config):
    margin = config.max_displacement
    grid = np.arange(-margin, margin + config.step / 2, config.step, dtype=np.float64)
    interior = current[:, margin:-margin, margin:-margin].astype(np.float64)
    scores = []
    # Identical evaluation pixels for every candidate avoid overlap-selection bias.
    for dy in grid:
        for dx in grid:
            warped, _ = _sample(previous, dx, dy)
            error = float(np.mean((interior - warped[:, margin:-margin, margin:-margin]) ** 2))
            scores.append((error, float(dx), float(dy)))
    scores.sort()
    best, second = scores[:2]
    ambiguity = max(0.0, (second[0] - best[0]) / max(second[0], 1e-12))
    return best, ambiguity, second[0]


def _texture(image):
    padded = np.pad(image.astype(np.float64), ((0, 0), (1, 1), (1, 1)), mode="edge")
    height, width = image.shape[1:]
    patches = np.stack(
        [padded[:, y : y + height, x : x + width] for y in range(3) for x in range(3)]
    )
    return np.mean(np.var(patches, axis=0), axis=0)


def estimate_translation_flow(
    current, previous, *, config=None, current_jitter=(0, 0), previous_jitter=(0, 0)
):
    """Fit bidirectional global translations and reject unreliable pixels.

    A fixed search grid is intentionally bounded to small diagnostic inputs.
    Out-of-range motion, uniform/repeated texture, brightness changes, independent
    objects and nonrigid motion can be rejected or misestimated. Depth/visibility
    rejection remains required downstream even for accepted estimates.
    """
    current, previous = _image(current, "current"), _image(previous, "previous")
    if current.shape != previous.shape:
        raise ValueError("translation estimator requires equal current/previous dimensions")
    config = FlowConfig() if config is None else config
    if not isinstance(config, FlowConfig):
        raise ValueError("config must be FlowConfig")
    jc, jp = _jitter(current_jitter, "current_jitter"), _jitter(previous_jitter, "previous_jitter")
    height, width = current.shape[1:]
    margin = config.max_displacement
    if min(height, width) <= 2 * margin:
        return _empty(height, width, "insufficient common search support", "translation_search")
    candidates = (round(2 * margin / config.step) + 1) ** 2
    # Two searches, each sampling all RGB pixels; bound both directions explicitly.
    if 2 * height * width * candidates > config.max_pixel_candidates:
        return _empty(
            height, width, "configured pixel-candidate budget exceeded", "translation_search"
        )
    best, ambiguity, second_mse = _search(current, previous, config)
    reverse, reverse_ambiguity, _ = _search(previous, current, config)
    error, dx, dy = best
    consistency = math.hypot(dx + reverse[1], dy + reverse[2])
    warped, support = _sample(previous, dx, dy)
    residual = np.mean((current.astype(np.float64) - warped) ** 2, axis=0)
    texture = _texture(current)
    confidence = (
        min(ambiguity, reverse_ambiguity)
        * np.maximum(0, 1 - residual / config.max_mse)
        * np.minimum(1, texture / config.min_texture_variance)
    )
    fit_ok = error <= config.max_mse and consistency <= config.step + 1e-12
    valid = support & (confidence >= config.min_confidence) & fit_ok
    confidence = np.where(valid, confidence, 0).astype(np.float32)[None]
    uv = ((np.array([dx, dy]) - jc + jp) / np.array([width, height])).astype(np.float32)
    backward = np.broadcast_to(uv[:, None, None], (2, height, width)).copy()
    backward[:, ~valid] = 0
    return FlowEstimate(
        backward,
        confidence,
        valid[None].copy(),
        "translation_search",
        "available",
        "estimated" if valid.any() else "all estimates rejected by confidence or consistency",
        {
            "observed_backward_pixels": [dx, dy],
            "observed_forward_pixels": [reverse[1], reverse[2]],
            "backward_jitter_free_uv": uv.tolist(),
            "interior_mse": error,
            "runner_up_mse": second_mse,
            "ambiguity_score": ambiguity,
            "reverse_ambiguity_score": reverse_ambiguity,
            "bidirectional_residual_pixels": consistency,
            "evaluated_pixels_per_candidate": (height - 2 * margin) * (width - 2 * margin),
            "candidates_per_direction": candidates,
            "accepted_pixels": int(np.count_nonzero(valid)),
            "total_pixels": height * width,
            "direction": "current_to_previous",
            "units": "normalized_jitter_free_uv",
            "weights_downloaded": False,
        },
    )


def resolve_motion(
    current,
    previous=None,
    *,
    backward_uv=None,
    engine_valid=None,
    engine_confidence=None,
    allow_estimation=False,
    config=None,
    current_jitter=(0, 0),
    previous_jitter=(0, 0),
):
    """Prefer supplied canonical engine vectors; estimation requires explicit opt-in.

    Invalid supplied engine pixels are rejected, never silently replaced with
    estimated vectors. Missing previous images and disabled estimation return
    explicit unavailable results with zero confidence and false validity.
    """
    current = _image(current, "current")
    height, width = current.shape[1:]
    if type(allow_estimation) is not bool:
        raise ValueError("allow_estimation must be bool")
    if backward_uv is not None:
        if (
            not isinstance(backward_uv, np.ndarray)
            or backward_uv.dtype != np.float32
            or backward_uv.shape != (2, height, width)
        ):
            raise ValueError("engine backward_uv must be FP32 [2,H,W]")
        if engine_valid is None:
            engine_valid = np.ones((1, height, width), bool)
        if (
            not isinstance(engine_valid, np.ndarray)
            or engine_valid.dtype != bool
            or engine_valid.shape != (1, height, width)
        ):
            raise ValueError("engine_valid must be bool [1,H,W]")
        if engine_confidence is None:
            engine_confidence = np.ones((1, height, width), np.float32)
        if (
            not isinstance(engine_confidence, np.ndarray)
            or engine_confidence.dtype != np.float32
            or engine_confidence.shape != (1, height, width)
        ):
            raise ValueError("engine_confidence must be FP32 [1,H,W]")
        cfg = FlowConfig() if config is None else config
        if not isinstance(cfg, FlowConfig):
            raise ValueError("config must be FlowConfig")
        valid = engine_valid & np.isfinite(backward_uv).all(axis=0, keepdims=True)
        valid &= (
            np.isfinite(engine_confidence)
            & (engine_confidence >= cfg.min_confidence)
            & (engine_confidence <= 1)
        )
        return FlowEstimate(
            np.where(valid, backward_uv, 0).astype(np.float32),
            np.where(valid, engine_confidence, 0).astype(np.float32),
            valid.copy(),
            "engine",
            "available",
            "caller-supplied backward jitter-free normalized UV; bounds checked by reprojection",
            {"accepted_pixels": int(np.count_nonzero(valid)), "weights_downloaded": False},
            "caller-owned engine-vector provenance; no weights acquired",
        )
    if engine_valid is not None or engine_confidence is not None:
        raise ValueError("engine masks/confidence require engine backward_uv")
    if not allow_estimation:
        return _empty(height, width, "no engine vectors and optional estimator disabled")
    if previous is None:
        return _empty(height, width, "no previous image for optional estimation")
    return estimate_translation_flow(
        current,
        previous,
        config=config,
        current_jitter=current_jitter,
        previous_jitter=previous_jitter,
    )
