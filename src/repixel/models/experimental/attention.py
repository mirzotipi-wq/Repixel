"""Bounded original channel-attention candidate, separate from selected models.

Attn16x3-SE-R adds three 16->4->16 channel gates to a 16-channel, three-block
residual trunk. Attn16x3-None-R replaces only those gates with identity. Each
gate uses an unpadded spatial mean and 2*sigmoid, with a zero final projection
so it starts as identity. Common layers are allocated before gates; resetting
the caller's RNG to the same state produces identical common initial weights.
The shared zero RGB head initially gives exactly the accepted bilinear result.

Only eager CPU FP32 is verified. Inputs are nonempty NCHW linear-SDR RGB in
[0,1], outputs unclipped. Color/exposure metadata remains the caller's duty.
Pixel limits reject oversized input before feature allocation; they are not a
peak RSS or training-memory guarantee. Global channel means make independent
tiles differ from full-image inference once gates learn. No selected factory,
checkpoint dispatcher, training CLI or inference CLI is widened by this module.
"""

from __future__ import annotations

import math

try:
    import torch
    from torch import Tensor, nn
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise ImportError(
        "RePixel attention model requires optional PyTorch; install repixel[train]."
    ) from exc

from repixel.models.spatial.upsampling import (
    PROTOCOL_ID,
    ResidualReconstructionHead,
    make_conv3x3,
    validate_scale,
)


__all__ = ["LightweightAttentionSR", "build_model", "default_config", "estimate_cost"]

_CHANNELS = 16
_HIDDEN = 4
_BLOCKS = 3
_MAX_BATCH_PIXELS = 262_144
_MAX_OUTPUT_PIXELS = 1_048_576


def default_config(scale: int, *, attention: bool = True) -> dict[str, object]:
    """Return the complete fixed recipe for one explicitly identified variant."""
    if type(scale) is not int:
        raise TypeError("scale must be a JSON integer, not bool or a coercion")
    scale = validate_scale(scale)
    if type(attention) is not bool:
        raise TypeError("attention must be a JSON boolean")
    return {
        "schema_version": 1,
        "architecture": "Attn16x3-SE-R" if attention else "Attn16x3-None-R",
        "protocol": PROTOCOL_ID,
        "scale": scale,
        "attention": attention,
        "parameter_count": 14_368 + 435 * scale**2 + (444 if attention else 0),
        "settings": {
            "input_channels": 3,
            "output_channels": 3,
            "feature_channels": 16,
            "stem_activation": None,
            "block_count": 3,
            "residual_scaling": 0.1,
            "block": {
                "convolutions": 2,
                "activation": "relu",
                "activation_after_convolution": 1,
                "post_add_activation": None,
                "shared_weights": False,
            },
            "convolution": {
                "kernel_size": 3,
                "stride": 1,
                "padding": 1,
                "padding_mode": "replicate",
                "dilation": 1,
                "groups": 1,
                "bias": True,
            },
            "gate": {
                "kind": "channel_mean_mlp" if attention else "identity",
                "position": "after_each_residual_block",
                "pool": "mean_unpadded_height_width" if attention else None,
                "hidden_channels": 4 if attention else 0,
                "activation": "relu" if attention else None,
                "output": "2*sigmoid" if attention else None,
                "bias": attention,
                "shared_weights": False,
            },
            "initialization": {
                "trunk_weights": "normal(0,sqrt(2/(9*Cin)))",
                "gate_reduce_weights": "normal(0,sqrt(2/Cin))" if attention else None,
                "gate_expand_weights": 0.0 if attention else None,
                "biases": 0.0,
                "head_weights": 0.0,
            },
            "reconstruction": {
                "head_channels": 3 * scale**2,
                "pixel_shuffle_scale": scale,
                "pixel_shuffle_stages": 1,
                "baseline": "bilinear_half_pixel_edge_clamp",
                "align_corners": False,
                "antialias": False,
                "baseline_additions": 1,
            },
            "input": {
                "layout": "NCHW",
                "dtype": "float32",
                "color_profile": "linear_srgb_d65_sdr_v1",
                "range": [0.0, 1.0],
                "exposure": 1.0,
            },
            "limits": {
                "max_batch_lr_pixels": _MAX_BATCH_PIXELS,
                "max_batch_output_pixels": _MAX_OUTPUT_PIXELS,
            },
            "output_clamp": False,
            "normalization": None,
            "dropout": False,
        },
    }


def _check_config(actual: object, expected: object, path: str = "config") -> None:
    if type(actual) is not type(expected):
        raise TypeError(f"{path} must have JSON type {type(expected).__name__}")
    if isinstance(expected, dict):
        if actual.keys() != expected.keys():
            raise ValueError(f"{path} must have exactly these keys: {', '.join(expected)}")
        for key, value in expected.items():
            _check_config(actual[key], value, f"{path}.{key}")
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f"{path} must contain {len(expected)} entries")
        for index, value in enumerate(expected):
            _check_config(actual[index], value, f"{path}[{index}]")
    elif actual != expected:
        raise ValueError(f"{path} must equal {expected!r} for the selected attention variant")


def _validated_config(config: dict[str, object]) -> dict[str, object]:
    if type(config) is not dict:
        raise TypeError("config must be a JSON object")
    if "scale" not in config or "attention" not in config:
        raise ValueError("config.scale and config.attention are required")
    expected = default_config(config["scale"], attention=config["attention"])
    _check_config(config, expected)
    return expected


def build_model(config: dict[str, object]) -> LightweightAttentionSR:
    """Reject incomplete, changed or unknown config before consuming the RNG."""
    selected = _validated_config(config)
    return LightweightAttentionSR(selected["scale"], attention=selected["attention"])


def _check_size(batch: int, height: int, width: int, scale: int) -> None:
    for name, value in (("batch", batch), ("height", height), ("width", width)):
        if type(value) is not int:
            raise TypeError(f"{name} must be a JSON integer")
        if value < 1:
            raise ValueError(f"{name} must be positive")
    pixels = batch * height * width
    if pixels > _MAX_BATCH_PIXELS or pixels * scale**2 > _MAX_OUTPUT_PIXELS:
        raise ValueError("input exceeds the fixed batch LR/output pixel limits")


def estimate_cost(
    config: dict[str, object], *, batch: int, height: int, width: int
) -> dict[str, object]:
    """Return arithmetic estimates, never measured latency or peak memory.

    MAC means one multiply-accumulate; bias, ReLU, sigmoid, validation, padding,
    bilinear reconstruction, residual additions and gate arithmetic are not
    included in MAC. Gate arithmetic is separately counted. Tensor byte counts
    describe individual FP32 allocations, not concurrent peak/live storage;
    workspace, allocator, autograd, gradients and optimizer state are excluded.
    """
    selected = _validated_config(config)
    scale, enabled = selected["scale"], selected["attention"]
    _check_size(batch, height, width, scale)
    pixels, gates = batch * height * width, _BLOCKS if enabled else 0
    spatial_pixels = height * width
    convolution_macs = pixels * (3 * 16 * 9 + 6 * 16 * 16 * 9 + 16 * 3 * scale**2 * 9)
    gate_macs = gates * batch * 2 * _CHANNELS * _HIDDEN
    return {
        "kind": "theoretical_arithmetic_not_runtime_measurement",
        "parameter_count": selected["parameter_count"],
        "parameter_bytes_fp32": 4 * selected["parameter_count"],
        "convolution_macs": convolution_macs,
        "gate_dense_macs": gate_macs,
        "total_counted_macs": convolution_macs + gate_macs,
        "gate_pool_additions": gates * batch * _CHANNELS * (spatial_pixels - 1),
        "gate_pool_divisions": gates * batch * _CHANNELS,
        "gate_feature_multiplications": gates * pixels * _CHANNELS,
        "gate_scale_multiplications": gates * batch * _CHANNELS,
        "gate_sigmoid_elements": gates * batch * _CHANNELS,
        "one_lr_feature_tensor_bytes_fp32": 4 * pixels * _CHANNELS,
        "one_rgb_output_tensor_bytes_fp32": 4 * pixels * 3 * scale**2,
        "one_gate_descriptor_bytes_fp32": 4 * batch * _CHANNELS if enabled else 0,
        "one_gate_hidden_bytes_fp32": 4 * batch * _HIDDEN if enabled else 0,
        "one_gate_weight_tensor_bytes_fp32": 4 * batch * _CHANNELS if enabled else 0,
        "one_gate_feature_output_bytes_fp32": 4 * pixels * _CHANNELS if enabled else 0,
        "exclusions": [
            "MAC excludes bias, nonlinearities, pooling, gate multiplies, residual sums, "
            "validation, padding and bilinear reconstruction",
            "bytes are individual logical allocations, not measured peak RSS or peak liveness",
            "kernel workspace, allocator overhead, autograd, gradients and optimizer state",
        ],
    }


class _ResidualBlock(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv1 = make_conv3x3(16, 16)
        self.conv2 = make_conv3x3(16, 16)

    def forward(self, features: Tensor) -> Tensor:
        return features + 0.1 * self.conv2(torch.relu(self.conv1(features)))


class _ChannelGate(nn.Module):
    def __init__(self):
        super().__init__()
        self.reduce = nn.Linear(16, 4, bias=True, device="cpu", dtype=torch.float32)
        self.expand = nn.Linear(4, 16, bias=True, device="cpu", dtype=torch.float32)
        nn.init.normal_(self.reduce.weight, mean=0.0, std=math.sqrt(2.0 / 16))
        nn.init.zeros_(self.reduce.bias)
        nn.init.zeros_(self.expand.weight)
        nn.init.zeros_(self.expand.bias)

    def forward(self, features: Tensor) -> Tensor:
        descriptor = features.mean(dim=(-2, -1))
        weights = 2 * torch.sigmoid(self.expand(torch.relu(self.reduce(descriptor))))
        return features * weights[:, :, None, None]


class LightweightAttentionSR(nn.Module):
    """Fixed tiny residual model with identity-initialized channel attention."""

    def __init__(self, scale: int, *, attention: bool = True):
        super().__init__()
        selected = default_config(scale, attention=attention)
        self.scale, self.attention = selected["scale"], selected["attention"]
        self.stem = make_conv3x3(3, 16)
        self.blocks = nn.ModuleList(_ResidualBlock() for _ in range(3))
        self.head = ResidualReconstructionHead(16, self.scale)
        # Gate RNG consumption cannot alter common trunk/head initialization.
        self.gates = nn.ModuleList(_ChannelGate() if attention else nn.Identity() for _ in range(3))

    def to_config(self) -> dict[str, object]:
        return default_config(self.scale, attention=self.attention)

    def forward(self, rgb: Tensor) -> Tensor:
        if not isinstance(rgb, Tensor):
            raise TypeError("rgb must be a PyTorch tensor")
        if rgb.layout != torch.strided or rgb.device.type == "meta":
            raise ValueError("rgb must be a materialized strided tensor")
        if rgb.ndim != 4 or any(dimension <= 0 for dimension in rgb.shape):
            raise ValueError("rgb must have nonempty NCHW shape")
        if rgb.shape[1] != 3:
            raise ValueError("rgb must have exactly three channels in RGB order")
        if rgb.dtype != torch.float32:
            raise ValueError("rgb must already have FP32 dtype; no implicit conversion")
        _check_size(rgb.shape[0], rgb.shape[2], rgb.shape[3], self.scale)
        if not bool(torch.isfinite(rgb).all()) or bool(((rgb < 0) | (rgb > 1)).any()):
            raise ValueError("rgb must contain finite linear-SDR source values in [0, 1]")
        for parameter in self.parameters():
            if parameter.dtype != torch.float32 or parameter.device != rgb.device:
                raise ValueError("parameters must be FP32 and on the same device as rgb")
        features = self.stem(rgb)
        for block, gate in zip(self.blocks, self.gates, strict=True):
            features = gate(block(features))
        return self.head(features, rgb)
