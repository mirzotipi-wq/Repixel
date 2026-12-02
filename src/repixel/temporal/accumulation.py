"""Pure bounded CPU history accumulation; no sampling or persistent state."""

import numpy as np

from repixel.temporal.state import MAX_HISTORY_AGE, MAX_PIXELS, MAX_SIDE


def accumulate(current_chw, warped_history_chw, accepted_1hw, previous_min_age_1hw, *, max_age=8):
    """Return owned ``(color float32, age uint8, weight float32)`` arrays.

    Accepted, finite history takes n=min(previous_min_age+1,max_age), weight
    (n-1)/n, and a convex blend. Invalid/rejected history returns current exactly,
    with age1 and weight0. Confidence is this explicit reuse weight, not a
    calibrated probability. Inputs are unchanged. Predictions are finite but
    unbounded, with no clipping; float64 scratch prevents avoidable float32
    overflow between finite extremes. ``max_age`` is an integer in [1,8].
    """
    if isinstance(max_age, (bool, np.bool_)) or not isinstance(max_age, (int, np.integer)):
        raise ValueError("max_age must be an integer in [1, 8]")
    if not 1 <= max_age <= MAX_HISTORY_AGE:
        raise ValueError("max_age must be an integer in [1, 8]")
    if (
        not isinstance(current_chw, np.ndarray)
        or current_chw.dtype != np.float32
        or current_chw.ndim != 3
        or current_chw.shape[0] != 3
    ):
        raise ValueError("current_chw must be float32 [3, H, W]")
    _, height, width = current_chw.shape
    if not 1 <= height <= MAX_SIDE or not 1 <= width <= MAX_SIDE or height * width > MAX_PIXELS:
        raise ValueError("current_chw exceeds the bounded CPU plane dimensions")
    if not np.isfinite(current_chw).all():
        raise ValueError("current_chw must be finite")
    if (
        not isinstance(warped_history_chw, np.ndarray)
        or warped_history_chw.dtype != np.float32
        or warped_history_chw.shape != current_chw.shape
    ):
        raise ValueError("warped_history_chw must be float32 with the current shape")
    shape = (1, height, width)
    if (
        not isinstance(accepted_1hw, np.ndarray)
        or accepted_1hw.dtype != np.bool_
        or accepted_1hw.shape != shape
    ):
        raise ValueError("accepted_1hw must be bool [1, H, W]")
    if (
        not isinstance(previous_min_age_1hw, np.ndarray)
        or previous_min_age_1hw.dtype.kind not in "iu"
        or previous_min_age_1hw.shape != shape
    ):
        raise ValueError("previous_min_age_1hw must be integer [1, H, W]")
    usable = (
        accepted_1hw
        & np.isfinite(warped_history_chw).all(axis=0, keepdims=True)
        & (previous_min_age_1hw >= 1)
        & (previous_min_age_1hw <= MAX_HISTORY_AGE)
    )
    age = np.ones(shape, dtype=np.uint8)
    age[usable] = np.minimum(previous_min_age_1hw[usable].astype(np.int16) + 1, max_age)
    weight = np.zeros(shape, dtype=np.float32)
    fractions = (age[usable].astype(np.float64) - 1) / age[usable]
    weight[usable] = fractions
    color = current_chw.copy()
    # Index before multiplying: NaN * 0 must never contaminate a fallback pixel.
    mask = usable[0]
    color[:, mask] = (1 - fractions) * current_chw[:, mask].astype(
        np.float64
    ) + fractions * warped_history_chw[:, mask].astype(np.float64)
    return color, age, weight
