"""Shared native 2x/4x operators for the ReplicateResidual-SDR-v1 contract.

Model inputs are nonempty NCHW FP32 linear-SDR RGB tensors in [0, 1]. Data
samples remain CHW until batching; these operators never add a batch silently.
Feature tensors may contain any finite FP32 values. Predictions are unclipped.
Color metadata belongs to the caller: tensor values alone cannot prove a color
space. Only the CPU execution path is verified by this implementation's tests.

Constructors allocate FP32 parameters on CPU even if Torch's global defaults
have changed. Moving a module explicitly is a separate caller action. Eager
validation reads tensor values and raises Python exceptions; tracing/export of
these checks is not established by the CPU tests.
"""

from __future__ import annotations

import math

try:
    import torch
    from torch import Tensor, nn
    from torch.nn import functional as F
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise ImportError(
        "RePixel spatial upsampling requires optional PyTorch; install repixel[train]."
    ) from exc


PROTOCOL_ID = "ReplicateResidual-SDR-v1"

__all__ = [
    "PROTOCOL_ID",
    "ResidualReconstructionHead",
    "bilinear_baseline",
    "make_conv3x3",
    "pixel_shuffle",
    "validate_scale",
]


def validate_scale(scale: int) -> int:
    """Return the native integer scale (2 or 4); bool and coercions reject."""
    if isinstance(scale, bool) or not isinstance(scale, int):
        raise TypeError("scale must be an integer, not bool")
    if scale not in (2, 4):
        raise ValueError("native scale must be 2 or 4")
    return scale


def _channels(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a positive integer, not bool")
    if value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _check_tensor(value: Tensor, name: str) -> None:
    if not isinstance(value, Tensor):
        raise TypeError(f"{name} must be a PyTorch tensor")
    if value.layout != torch.strided or value.device.type == "meta":
        raise ValueError(f"{name} must be a materialized strided tensor")
    if value.ndim != 4 or any(dimension <= 0 for dimension in value.shape):
        raise ValueError(f"{name} must have nonempty NCHW shape")
    if value.dtype != torch.float32:
        raise ValueError(f"{name} must already have FP32 dtype; no implicit conversion")
    if not bool(torch.isfinite(value).all()):
        raise ValueError(f"{name} must contain only finite values")


def bilinear_baseline(rgb: Tensor, scale: int) -> Tensor:
    """Enlarge NCHW FP32 RGB with half-pixel coordinates and edge clamping.

    Output index j samples source coordinate ``(j + 0.5) / scale - 0.5``.
    Each tap clamps independently to the nearest input edge. Singleton and odd
    sizes are valid; output is exactly N,3,scale*H,scale*W with no antialiasing,
    alignment-to-corners, color conversion, implicit cast, or output clamp.
    """
    scale = validate_scale(scale)
    _check_tensor(rgb, "rgb")
    if rgb.shape[1] != 3:
        raise ValueError("rgb must have exactly three channels in RGB order")
    if bool(((rgb < 0) | (rgb > 1)).any()):
        raise ValueError("rgb must be linear-SDR source values in [0, 1]")
    height, width = rgb.shape[-2:]
    return F.interpolate(
        rgb,
        size=(scale * height, scale * width),
        mode="bilinear",
        align_corners=False,
        antialias=False,
    )


def make_conv3x3(in_channels: int, out_channels: int, *, zero_init: bool = False) -> nn.Conv2d:
    """Construct the selected replication-padded FP32 CPU convolution.

    Torch's ``padding_mode='replicate'`` performs replication padding by one
    before a padding-zero convolution. Stride, dilation and groups are one,
    and bias is present. Non-head weights use Normal(0,sqrt(2/(9*Cin))); all
    biases are zero. ``zero_init=True`` zeros weights as well for a final
    residual head. There is no nonzero ICNR mode in this selected contract.
    Initialization consumes the caller's CPU Torch RNG without reseeding it.
    """
    in_channels = _channels(in_channels, "in_channels")
    out_channels = _channels(out_channels, "out_channels")
    if not isinstance(zero_init, bool):
        raise TypeError("zero_init must be bool")
    convolution = nn.Conv2d(
        in_channels,
        out_channels,
        kernel_size=3,
        stride=1,
        padding=1,
        dilation=1,
        groups=1,
        bias=True,
        padding_mode="replicate",
        device="cpu",
        dtype=torch.float32,
    )
    if zero_init:
        nn.init.zeros_(convolution.weight)
    else:
        nn.init.normal_(convolution.weight, mean=0.0, std=math.sqrt(2.0 / (9 * in_channels)))
    nn.init.zeros_(convolution.bias)
    return convolution


def pixel_shuffle(features: Tensor, scale: int) -> Tensor:
    """Place phase channels without interpolation using the selected ordering.

    ``Y[n,c,s*y+a,s*x+b] = features[n,c*s*s+a*s+b,y,x]`` for ``0 <= a,b < s``.
    Features are finite FP32 NCHW with positive dimensions and a channel count
    divisible by scale squared. Channels represent arbitrary signed features,
    not an SDR source range. One native 4x shuffle is used for scale 4.
    """
    scale = validate_scale(scale)
    _check_tensor(features, "features")
    if features.shape[1] % (scale * scale):
        raise ValueError("feature channels must be divisible by scale squared")
    return F.pixel_shuffle(features, scale)


class ResidualReconstructionHead(nn.Module):
    """Zero-initialized RGB residual reconstruction added to a shared baseline.

    ``conv`` is the public final convolution, with ``3 * scale**2`` outputs.
    Forward accepts aligned features and RGB from the same N,H,W grid/device.
    Initial predictions equal ``bilinear_baseline(rgb, scale)`` exactly. The
    first backward pass has zero feature/trunk gradients through the zero
    head, while head gradients can update it. Later predictions are unclipped.
    """

    def __init__(self, in_channels: int, scale: int):
        super().__init__()
        self.in_channels = _channels(in_channels, "in_channels")
        self.scale = validate_scale(scale)
        self.conv = make_conv3x3(self.in_channels, 3 * self.scale**2, zero_init=True)

    def forward(self, features: Tensor, rgb: Tensor) -> Tensor:
        baseline = bilinear_baseline(rgb, self.scale)
        _check_tensor(features, "features")
        if features.shape[1] != self.in_channels:
            raise ValueError("feature channels must match the reconstruction head")
        if features.shape[0] != rgb.shape[0] or features.shape[-2:] != rgb.shape[-2:]:
            raise ValueError("features and rgb must have identical N,H,W dimensions")
        if features.device != rgb.device:
            raise ValueError("features and rgb must be on the same device")
        if self.conv.weight.device != features.device:
            raise ValueError("head parameters and features must be on the same device")
        if self.conv.weight.dtype != torch.float32 or self.conv.bias.dtype != torch.float32:
            raise ValueError("head parameters must retain FP32 dtype")
        return baseline + pixel_shuffle(self.conv(features), self.scale)
