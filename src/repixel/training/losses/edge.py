"""Original signed spatial-gradient objective for linear SDR RGB tensors.

This diagnostic loss does not change the accepted MSE training engine. The
normalized 3x3 derivative has unit response to an interior unit-slope ramp:
dx = ((right-left)[top] + 2*(right-left)[center] + (right-left)[bottom])/8.
dy is its transpose. Replication padding keeps constants zero, including at
borders; a ramp's normal derivative is halved at its outermost border.

The loss is the arithmetic mean of squared *signed* component errors over
N*3*2*H*W, including borders. It preserves polarity as well as magnitude and is
smooth at flat/zero edges. It has no imagewise edge-energy normalization, so a
flat target neither divides by zero nor suppresses false predicted edges.
"""

from __future__ import annotations

try:
    import torch
    from torch import nn
    from torch.nn import functional as F
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise ImportError("Edge losses require optional PyTorch; install repixel[train]") from exc


PROTOCOL = "RePixel-SignedSobelMSE-LinearSDR-v1"


def _validate(image, name):
    if not isinstance(image, torch.Tensor):
        raise TypeError(f"{name} must be a torch.Tensor")
    if image.layout != torch.strided or image.dtype not in (torch.float32, torch.float64):
        raise TypeError(f"{name} must be a dense float32 or float64 tensor")
    if image.device.type != "cpu":
        raise ValueError(f"{name} must be on CPU; other devices are unvalidated")
    if image.ndim != 4 or image.shape[1] != 3 or any(size == 0 for size in image.shape):
        raise ValueError(f"{name} must have nonempty NCHW shape [N, 3, H, W]")
    if not bool(torch.isfinite(image).all()):
        raise ValueError(f"{name} must contain only finite values")


def _gradients(image):
    # Promote before arithmetic, including subtraction, so every finite FP32
    # prediction is supported without clipping or overflow in its squared loss.
    padded = F.pad(image.to(torch.float64), (1, 1, 1, 1), mode="replicate")
    dx = (
        (padded[..., :-2, 2:] - padded[..., :-2, :-2])
        + 2 * (padded[..., 1:-1, 2:] - padded[..., 1:-1, :-2])
        + (padded[..., 2:, 2:] - padded[..., 2:, :-2])
    ) / 8
    dy = (
        (padded[..., 2:, :-2] - padded[..., :-2, :-2])
        + 2 * (padded[..., 2:, 1:-1] - padded[..., :-2, 1:-1])
        + (padded[..., 2:, 2:] - padded[..., :-2, 2:])
    ) / 8
    if not bool(torch.isfinite(dx).all() and torch.isfinite(dy).all()):
        raise ArithmeticError("float64 spatial-gradient arithmetic overflowed")
    return dx, dy


def sobel_gradients(image):
    """Return differentiable (dx, dy), each NCHW float64, with replicated edges.

    Input: finite CPU float32/float64, exactly NCHW RGB; singleton H/W and
    noncontiguous tensors are supported. No value clipping or color conversion
    occurs. Float64 is provided for numerical checking; extreme float64 values
    that overflow the explicitly checked arithmetic fail, rather than emit NaN.
    """
    _validate(image, "image")
    return _gradients(image)


def edge_loss(prediction, reference):
    """Mean signed-component squared error; finite scalar float64, no clipping.

    Both inputs must have identical shape/dtype/device. Reference values are
    linear SDR RGB in [0, 1]; predictions may overshoot that nominal range.
    This function is differentiable with respect to both inputs. The caller
    supplies the declared pixel meaning; tensors cannot prove their encoding.
    """
    _validate(prediction, "prediction")
    _validate(reference, "reference")
    if prediction.shape != reference.shape:
        raise ValueError("prediction and reference shapes must match; no broadcasting")
    if prediction.dtype != reference.dtype or prediction.device != reference.device:
        raise TypeError("prediction and reference must have the same dtype and device")
    if bool((reference < 0).any() or (reference > 1).any()):
        raise ValueError("reference values must be in [0, 1]")
    px, py = _gradients(prediction)
    rx, ry = _gradients(reference)
    value = ((px - rx).square() + (py - ry).square()).mean() / 2
    if not bool(torch.isfinite(value)):
        raise ArithmeticError("float64 edge-loss accumulation overflowed")
    return value


class EdgeLoss(nn.Module):
    """Stateless module wrapper; normalization and border policy are fixed."""

    def forward(self, prediction, reference):
        return edge_loss(prediction, reference)
