"""Bounded residual-dense experiment RD16-G8-L3-B2-R; no quality claim.

A linear 16-channel stem feeds two residual-dense blocks. Each has three
8-channel ReLU growth layers and a linear 1x1 local fusion, with residual
scaling 0.1. A 1x1 fusion of the two block outputs and a 3x3 refinement feed
a global residual (also scaled 0.1). The shared native 2x/4x zero head adds
the ReplicateResidual-SDR-v1 bilinear baseline exactly once.

The explicit ``no_dense`` ablation chains the growth layers and fuses only
the block input and final growth output. It has fewer parameters; it is not
a parameter-matched comparison. Both variants remain experimental and are
outside the selected training/inference factories.

NCHW FP32 RGB input must be finite linear-SDR [0,1]. Inputs are bounded before
any convolution or value scan. Color/exposure metadata remain caller duties;
predictions are unclipped. Construction allocates CPU FP32 and consumes the
caller's Torch RNG without reseeding. Only CPU eager execution is verified.
Training limits in the config are mandatory caller budgets, not a counter
enforced by a stateless model forward. No trainer is silently installed here.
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
        "RePixel residual-dense experiment requires optional PyTorch; install repixel[train]."
    ) from exc

from repixel.models.spatial.upsampling import (
    PROTOCOL_ID,
    ResidualReconstructionHead,
    make_conv3x3,
    validate_scale,
)


__all__ = ["ResidualDenseSR", "build_model", "default_config"]
ARCHITECTURE = "RD16-G8-L3-B2-R"
MAX_PARAMETERS = 24_000
MAX_BATCH = 4
MAX_SIDE = 64
MAX_INPUT_PIXELS = 4096
MAX_OUTPUT_PIXELS = 65_536


def default_config(scale: int, variant: str = "dense") -> dict[str, object]:
    """Return the complete fresh JSON recipe; width/depth are fixed identities."""
    if type(scale) is not int:
        raise TypeError("scale must be a JSON integer, not bool or a coercion")
    scale = validate_scale(scale)
    if type(variant) is not str:
        raise TypeError("variant must be a JSON string")
    if variant not in ("dense", "no_dense"):
        raise ValueError("variant must be dense or no_dense")
    dense = variant == "dense"
    return {
        "schema_version": 1,
        "architecture": ARCHITECTURE,
        "variant": variant,
        "protocol": PROTOCOL_ID,
        "scale": scale,
        "parameter_count": (15024 if dense else 8752) + 435 * scale**2,
        "settings": {
            "input_channels": 3,
            "output_channels": 3,
            "feature_channels": 16,
            "stem_activation": None,
            "block_count": 2,
            "growth_channels": 8,
            "growth_layers": 3,
            "growth_input_channels": [16, 24, 32] if dense else [16, 8, 8],
            "local_fusion_input_channels": 40 if dense else 24,
            "local_fusion": "input_and_all_growth" if dense else "input_and_final_growth",
            "local_residual_scaling": 0.1,
            "global_fusion_input_channels": 32,
            "global_fusion": "concatenate_all_block_outputs",
            "global_refinement_kernel": 3,
            "global_residual_scaling": 0.1,
            "activation": "relu_after_each_growth_convolution_only",
            "post_add_activation": None,
            "shared_weights": False,
            "convolution": {
                "kernel_size": 3,
                "padding": 1,
                "padding_mode": "replicate",
                "stride": 1,
                "dilation": 1,
                "groups": 1,
                "bias": True,
            },
            "fusion_convolution": {
                "kernel_size": 1,
                "padding": 0,
                "stride": 1,
                "dilation": 1,
                "groups": 1,
                "bias": True,
            },
            "initialization": {
                "non_head_3x3_weights": "normal(0,sqrt(2/(9*Cin)))",
                "fusion_1x1_weights": "normal(0,sqrt(2/Cin))",
                "non_head_bias": 0.0,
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
            "normalization": None,
            "dropout": False,
        },
        "budgets": {
            "max_parameters": MAX_PARAMETERS,
            "max_batch_size": MAX_BATCH,
            "max_input_side": MAX_SIDE,
            "max_input_pixels_including_batch": MAX_INPUT_PIXELS,
            "max_output_pixels_including_batch": MAX_OUTPUT_PIXELS,
            "max_optimizer_updates": 32,
            "max_training_wall_seconds": 60,
            "training_budget_enforcement": "caller",
        },
        "evidence_status": "experimental_unpromoted",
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
        raise ValueError(f"{path} must equal {expected!r} for {ARCHITECTURE}")


def build_model(config: dict[str, object]) -> ResidualDenseSR:
    """Validate every field before parameter allocation or RNG consumption."""
    if type(config) is not dict:
        raise TypeError("config must be a JSON object")
    if "scale" not in config or "variant" not in config:
        raise ValueError("config.scale and config.variant are required")
    expected = default_config(config["scale"], config["variant"])
    _check_config(config, expected)
    return ResidualDenseSR(expected["scale"], expected["variant"])


def _fusion(in_channels: int) -> nn.Conv2d:
    result = nn.Conv2d(in_channels, 16, 1, bias=True, device="cpu", dtype=torch.float32)
    nn.init.normal_(result.weight, mean=0.0, std=math.sqrt(2.0 / in_channels))
    nn.init.zeros_(result.bias)
    return result


class _ResidualDenseBlock(nn.Module):
    def __init__(self, dense: bool):
        super().__init__()
        self.dense = dense
        inputs = (16, 24, 32) if dense else (16, 8, 8)
        self.growth = nn.ModuleList(make_conv3x3(channels, 8) for channels in inputs)
        self.relu = nn.ReLU()
        self.fusion = _fusion(40 if dense else 24)

    def forward(self, features: Tensor) -> Tensor:
        history = [features]
        for convolution in self.growth:
            value = torch.cat(history, dim=1) if self.dense else history[-1]
            history.append(self.relu(convolution(value)))
        fused = history if self.dense else [features, history[-1]]
        return features + 0.1 * self.fusion(torch.cat(fused, dim=1))


class ResidualDenseSR(nn.Module):
    """Fixed bounded candidate with explicit dense/no_dense checkpoint identity."""

    def __init__(self, scale: int, variant: str = "dense"):
        super().__init__()
        config = default_config(scale, variant)
        self.scale = config["scale"]
        self.variant = config["variant"]
        self.stem = make_conv3x3(3, 16)
        self.blocks = nn.ModuleList(_ResidualDenseBlock(variant == "dense") for _ in range(2))
        self.global_fusion = _fusion(32)
        self.refinement = make_conv3x3(16, 16)
        self.head = ResidualReconstructionHead(16, self.scale)
        if sum(parameter.numel() for parameter in self.parameters()) != config["parameter_count"]:
            raise RuntimeError("residual-dense parameter identity mismatch")

    def to_config(self) -> dict[str, object]:
        return default_config(self.scale, self.variant)

    def forward(self, rgb: Tensor) -> Tensor:
        if not isinstance(rgb, Tensor):
            raise TypeError("rgb must be a PyTorch tensor")
        if rgb.layout != torch.strided or rgb.device.type == "meta":
            raise ValueError("rgb must be a materialized strided tensor")
        if rgb.ndim != 4 or any(dimension <= 0 for dimension in rgb.shape):
            raise ValueError("rgb must have nonempty NCHW shape")
        batch, channels, height, width = rgb.shape
        if channels != 3:
            raise ValueError("rgb must have exactly three channels in RGB order")
        if rgb.dtype != torch.float32:
            raise ValueError("rgb must already have FP32 dtype; no implicit conversion")
        if (
            batch > MAX_BATCH
            or max(height, width) > MAX_SIDE
            or batch * height * width > MAX_INPUT_PIXELS
            or batch * height * width * self.scale**2 > MAX_OUTPUT_PIXELS
        ):
            raise ValueError("rgb exceeds the declared input/output budget")
        for parameter in self.parameters():
            if parameter.dtype != torch.float32:
                raise ValueError("residual-dense parameters must retain FP32 dtype")
            if parameter.device != rgb.device:
                raise ValueError("residual-dense parameters and rgb must be on the same device")
        if not bool(torch.isfinite(rgb).all()) or bool(((rgb < 0) | (rgb > 1)).any()):
            raise ValueError("rgb must contain finite linear-SDR values in [0, 1]")
        stem = self.stem(rgb)
        features = stem
        history = []
        for block in self.blocks:
            features = block(features)
            history.append(features)
        fused = self.refinement(self.global_fusion(torch.cat(history, dim=1)))
        return self.head(stem + 0.1 * fused, rgb)
