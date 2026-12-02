"""Fixed, bounded Window16x2-W4-R candidate; CPU FP32 execution is verified.

Two unshifted 4x4 transformer blocks use two heads and a 2x GELU MLP. Bottom
and right replication padding is only for window partitioning: padded keys
are excluded with -inf logits and padded query outputs are zero. There is no
cyclic shift or wraparound. The stem and fusion convolutions connect adjacent
windows; attention itself never does. Padding is removed before reconstruction.

The accepted ReplicateResidual-SDR-v1 head adds one bilinear baseline and one
native 2x/4x pixel shuffle, with an initially zero residual. Inputs must already
be finite NCHW FP32 linear-SDR RGB in [0,1]; outputs are unclipped. Color and
exposure metadata remain caller obligations. Construction uses CPU FP32 and
the caller's RNG, without reseeding. No tracing/export or tiled equivalence is
claimed: window alignment is anchored to the full image's top-left corner.

Allocation checks precede value scans and feature creation. Limits bound input,
padded tokens, output elements and each explicit attention score tensor. The
score-byte accounting is NOT a process-RSS or autograd/backend-workspace bound.
No training or quality promotion is performed by this module.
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
        "RePixel window transformer requires optional PyTorch; install repixel[train]."
    ) from exc

from repixel.models.spatial.upsampling import (
    PROTOCOL_ID,
    ResidualReconstructionHead,
    make_conv3x3,
    validate_scale,
)

__all__ = ["Window16x2W4R", "allocation_plan", "build_model", "default_config"]

_WIDTH = 16
_WINDOW = 4
_HEADS = 2
_BLOCKS = 2


def _limits() -> dict[str, int]:
    return {
        "max_batch": 4,
        "max_input_side": 256,
        "max_input_pixels": 16384,
        "max_padded_pixels": 16384,
        "max_score_elements_per_block": 524288,
        "max_score_bytes_per_tensor": 2097152,
        "max_output_elements": 786432,
    }


def allocation_plan(batch: int, height: int, width: int, scale: int) -> dict[str, int]:
    """Validate shape without allocating tensors; return exact named sizes.

    Pixel counts include the batch. Each block's logits, masked logits and
    probabilities have the reported score size; the two blocks have separate
    activations during training. Sizes exclude allocator overhead, gradients,
    optimizer state and backend workspace. They are not measured peak memory.
    """
    if type(scale) is not int:
        raise TypeError("scale must be a JSON integer")
    validate_scale(scale)
    for name, value in (("batch", batch), ("height", height), ("width", width)):
        if type(value) is not int:
            raise TypeError(f"{name} must be a JSON integer")
        if value <= 0:
            raise ValueError(f"{name} must be positive")
    limits = _limits()
    if batch > limits["max_batch"]:
        raise ValueError("batch exceeds hard input limit")
    if max(height, width) > limits["max_input_side"]:
        raise ValueError("input side exceeds hard input limit")
    pixels = batch * height * width
    if pixels > limits["max_input_pixels"]:
        raise ValueError("input pixels exceed hard input limit")
    padded_height = (height + _WINDOW - 1) // _WINDOW * _WINDOW
    padded_width = (width + _WINDOW - 1) // _WINDOW * _WINDOW
    padded_pixels = batch * padded_height * padded_width
    if padded_pixels > limits["max_padded_pixels"]:
        raise ValueError("padded pixels exceed hard memory limit")
    scores = padded_pixels * _HEADS * _WINDOW**2
    if scores > limits["max_score_elements_per_block"]:
        raise ValueError("attention scores exceed hard memory limit")
    if 4 * scores > limits["max_score_bytes_per_tensor"]:
        raise ValueError("attention score bytes exceed hard memory limit")
    output_elements = 3 * pixels * scale**2
    if output_elements > limits["max_output_elements"]:
        raise ValueError("output elements exceed hard memory limit")
    return {
        "input_pixels": pixels,
        "padded_height": padded_height,
        "padded_width": padded_width,
        "padded_pixels": padded_pixels,
        "windows": padded_pixels // _WINDOW**2,
        "score_elements_per_block": scores,
        "score_bytes_per_tensor": 4 * scores,
        "output_elements": output_elements,
    }


def default_config(scale: int) -> dict[str, object]:
    """Return the complete immutable-recipe identity as fresh JSON containers."""
    if type(scale) is not int:
        raise TypeError("scale must be a JSON integer, not bool or a coercion")
    scale = validate_scale(scale)
    return {
        "schema_version": 1,
        "architecture": "Window16x2-W4-R",
        "protocol": PROTOCOL_ID,
        "scale": scale,
        "parameter_count": 7412 + 435 * scale**2,
        "settings": {
            "feature_channels": _WIDTH,
            "block_count": _BLOCKS,
            "window_size": _WINDOW,
            "attention_heads": _HEADS,
            "head_channels": 8,
            "qkv_bias": True,
            "attention_scale": "1/sqrt(8)",
            "relative_position_bias": {"entries_per_head": 49, "initial_value": 0.0},
            "window_shift": 0,
            "window_anchor": "full_image_top_left",
            "window_padding": "replicate_bottom_right_to_multiple_of_4",
            "mask": {
                "true_means": "original_unpadded_token",
                "invalid_key_logits": "negative_infinity",
                "invalid_query_output": 0.0,
                "all_invalid_window": "reject",
            },
            "normalization": "pre_layer_norm_per_token",
            "layer_norm_eps": 1e-5,
            "mlp_expansion": 2,
            "activation": "gelu_exact",
            "residual_scaling": 0.1,
            "dropout": False,
            "convolution": {
                "stem": [3, 16],
                "fusion": [16, 16],
                "kernel_size": 3,
                "stride": 1,
                "padding": 1,
                "padding_mode": "replicate",
                "dilation": 1,
                "groups": 1,
                "bias": True,
            },
            "initialization": {
                "non_head_convolutions": "normal(0,sqrt(2/(9*Cin)))",
                "linear_weights": "normal(0,1/sqrt(Cin))",
                "bias": 0.0,
                "layer_norm_weight": 1.0,
                "head_weights": 0.0,
                "head_bias": 0.0,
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
            "output_clamp": False,
            "limits": _limits(),
            "memory_accounting": "named_tensor_bounds_exclude_autograd_workspace_and_process_rss",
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
        raise ValueError(f"{path} must equal {expected!r} for Window16x2-W4-R")


def build_model(config: dict[str, object]) -> Window16x2W4R:
    """Reject incomplete, altered or unknown settings before consuming RNG."""
    if type(config) is not dict:
        raise TypeError("config must be a JSON object")
    if "scale" not in config:
        raise ValueError("config.scale is required")
    expected = default_config(config["scale"])
    _check_config(config, expected)
    return Window16x2W4R(expected["scale"])


def _linear(in_features: int, out_features: int) -> nn.Linear:
    layer = nn.Linear(in_features, out_features, device="cpu", dtype=torch.float32)
    nn.init.normal_(layer.weight, mean=0.0, std=1 / math.sqrt(in_features))
    nn.init.zeros_(layer.bias)
    return layer


def _partition(features: Tensor) -> Tensor:
    batch, channels, height, width = features.shape
    return (
        features.reshape(batch, channels, height // 4, 4, width // 4, 4)
        .permute(0, 2, 4, 3, 5, 1)
        .reshape(-1, 16, channels)
    )


class _WindowAttention(nn.Module):
    def __init__(self):
        super().__init__()
        self.qkv = _linear(16, 48)
        self.projection = _linear(16, 16)
        self.relative_bias = nn.Parameter(torch.zeros(49, 2, device="cpu", dtype=torch.float32))
        axis = torch.arange(4, device="cpu")
        coordinates = torch.stack(torch.meshgrid(axis, axis, indexing="ij")).flatten(1)
        relative = coordinates[:, :, None] - coordinates[:, None, :]
        index = (relative[0] + 3) * 7 + relative[1] + 3
        self.register_buffer("relative_index", index, persistent=False)

    def forward(self, tokens: Tensor, valid: Tensor) -> Tensor:
        # This private operator receives bounded partitioned features from the model.
        if valid.dtype != torch.bool or valid.shape != tokens.shape[:2]:
            raise ValueError("valid must be a boolean mask matching window/token axes")
        if not bool(valid.any(dim=1).all()):
            raise ValueError("all-invalid attention windows are forbidden")
        windows = tokens.shape[0]
        qkv = self.qkv(tokens).reshape(windows, 16, 3, 2, 8).permute(2, 0, 3, 1, 4)
        query, key, value = qkv.unbind(0)
        scores = (query @ key.transpose(-2, -1)) * (1 / math.sqrt(8))
        bias = self.relative_bias[self.relative_index].permute(2, 0, 1)
        scores = scores + bias.unsqueeze(0)
        scores = scores.masked_fill(~valid[:, None, None, :], float("-inf"))
        probabilities = scores.softmax(dim=-1)
        attended = (probabilities @ value).transpose(1, 2).reshape(windows, 16, 16)
        return self.projection(attended).masked_fill(~valid[:, :, None], 0.0)


class _WindowBlock(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm1 = nn.LayerNorm(16, eps=1e-5, device="cpu", dtype=torch.float32)
        self.attention = _WindowAttention()
        self.norm2 = nn.LayerNorm(16, eps=1e-5, device="cpu", dtype=torch.float32)
        self.mlp = nn.Sequential(_linear(16, 32), nn.GELU(), _linear(32, 16))

    def forward(self, tokens: Tensor, valid: Tensor) -> Tensor:
        tokens = tokens + 0.1 * self.attention(self.norm1(tokens), valid)
        tokens = tokens + 0.1 * self.mlp(self.norm2(tokens))
        return tokens.masked_fill(~valid[:, :, None], 0.0)


class Window16x2W4R(nn.Module):
    """A fixed candidate with inspectable stem, blocks, fusion and head."""

    def __init__(self, scale: int):
        super().__init__()
        if type(scale) is not int:
            raise TypeError("scale must be a JSON integer, not bool or a coercion")
        self.scale = validate_scale(scale)
        self.stem = make_conv3x3(3, 16)
        self.blocks = nn.ModuleList(_WindowBlock() for _ in range(2))
        self.fusion = make_conv3x3(16, 16)
        self.head = ResidualReconstructionHead(16, self.scale)

    def to_config(self) -> dict[str, object]:
        return default_config(self.scale)

    def forward(self, rgb: Tensor) -> Tensor:
        if not isinstance(rgb, Tensor):
            raise TypeError("rgb must be a PyTorch tensor")
        if rgb.layout != torch.strided or rgb.device.type == "meta":
            raise ValueError("rgb must be a materialized strided tensor")
        if rgb.ndim != 4 or any(dimension <= 0 for dimension in rgb.shape):
            raise ValueError("rgb must have nonempty NCHW shape")
        if rgb.shape[1] != 3 or rgb.dtype != torch.float32:
            raise ValueError("rgb must have three RGB channels and FP32 dtype")
        batch, _, height, width = rgb.shape
        plan = allocation_plan(batch, height, width, self.scale)
        for parameter in self.parameters():
            if parameter.dtype != torch.float32 or parameter.device != rgb.device:
                raise ValueError("parameters must be FP32 and on the same device as rgb")
        if not bool(torch.isfinite(rgb).all()) or bool(((rgb < 0) | (rgb > 1)).any()):
            raise ValueError("rgb must contain finite linear-SDR values in [0, 1]")
        pad_height, pad_width = plan["padded_height"], plan["padded_width"]
        features = F.pad(
            self.stem(rgb), (0, pad_width - width, 0, pad_height - height), "replicate"
        )
        valid = torch.zeros((batch, 1, pad_height, pad_width), dtype=torch.bool, device=rgb.device)
        valid[:, :, :height, :width] = True
        valid = _partition(valid).squeeze(-1)
        tokens = _partition(features)
        for block in self.blocks:
            tokens = block(tokens, valid)
        features = (
            tokens.reshape(batch, pad_height // 4, pad_width // 4, 4, 4, 16)
            .permute(0, 5, 1, 3, 2, 4)
            .reshape(batch, 16, pad_height, pad_width)
        )
        # Crop BEFORE fusion so the learned 3x3 border uses replication of real tokens.
        features = self.fusion(features[:, :, :height, :width])
        return self.head(features, rgb)
