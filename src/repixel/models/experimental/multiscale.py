"""Bounded MS16-B3-F124-R experiment with explicitly aligned feature fusion.

A linear 16-channel stem feeds parallel fine, half and quarter resolution
residual branches. Each branch applies two replication-padded convolutions
at its own resolution, then returns to the original LR grid. Their ordered
concatenation feeds a learned 1x1 fusion and a scaled stem skip. The shared
zero residual head performs one native 2x/4x shuffle and adds one baseline.

Factor f pooling replicates only the bottom/right borders to multiples of f.
Coarse sample k is centered at f*k+(f-1)/2 in original LR coordinates. Bilinear
expansion samples (j+0.5)/f-0.5 on that coarse grid, clamps taps at its edges,
and crops only after integer expansion. Resizing directly to an odd original
size would stretch the coarse lattice and is deliberately not used here.

The no_fine/no_half/no_quarter ablations zero exactly one fusion input slot
and skip that branch's computation. All parameters remain allocated with
identical names, shapes and initialization order. The shared stem skip remains
active. These are branch-removal ablations, not smaller deployed models.

Inputs are bounded NCHW FP32 finite linear-SDR RGB [0,1]; outputs are unclipped.
Only CPU eager execution is verified. Color metadata is the caller's duty.
The caller's RNG is consumed without reseeding. The stateless model enforces
geometry and parameter bounds; the future comparison runner must enforce
the declared 32-update/60-second training ceilings. No selected factory is
extended and no quality or promotion claim is made.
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
        "RePixel multiscale experiment requires optional PyTorch; install repixel[train]."
    ) from exc

from repixel.models.spatial.upsampling import (
    PROTOCOL_ID,
    ResidualReconstructionHead,
    make_conv3x3,
    validate_scale,
)


__all__ = ["MultiscaleSR", "build_model", "default_config"]
ARCHITECTURE = "MS16-B3-F124-R"
MAX_PARAMETERS = 24_000
MAX_BATCH = 4
MAX_SIDE = 64
MAX_INPUT_PIXELS = 4096
MAX_OUTPUT_PIXELS = 65_536
_FACTORS = {"fine": 1, "half": 2, "quarter": 4}
_VARIANTS = ("full", "no_fine", "no_half", "no_quarter")


def default_config(scale: int, variant: str = "full") -> dict[str, object]:
    """Return a complete fresh JSON identity with fixed architecture and budgets."""
    if type(scale) is not int:
        raise TypeError("scale must be a JSON integer, not bool or a coercion")
    scale = validate_scale(scale)
    if type(variant) is not str:
        raise TypeError("variant must be a JSON string")
    if variant not in _VARIANTS:
        raise ValueError(f"variant must be one of {_VARIANTS}")
    enabled = [name for name in _FACTORS if variant != f"no_{name}"]
    return {
        "schema_version": 1,
        "architecture": ARCHITECTURE,
        "variant": variant,
        "protocol": PROTOCOL_ID,
        "scale": scale,
        "parameter_count": 15152 + 435 * scale**2,
        "settings": {
            "input_channels": 3,
            "output_channels": 3,
            "feature_channels": 16,
            "stem_activation": None,
            "branch_order": list(_FACTORS),
            "branch_factors": list(_FACTORS.values()),
            "enabled_branches": enabled,
            "branch_convolutions": 2,
            "branch_residual_scaling": 0.1,
            "activation": "relu_between_branch_convolutions_only",
            "post_add_activation": None,
            "shared_weights": False,
            "downsampling": {
                "method": "box_mean",
                "kernel_equals_stride": True,
                "padding": "replicate_bottom_right_to_factor_multiple",
                "coarse_center_lr": "factor*k+(factor-1)/2",
            },
            "branch_expansion": {
                "method": "bilinear",
                "size": "factor*coarse_size_then_crop_bottom_right",
                "coarse_coordinate": "(j+0.5)/factor-0.5",
                "align_corners": False,
                "antialias": False,
                "border": "edge_clamp",
            },
            "fusion": {
                "input_channels": 48,
                "kernel_size": 1,
                "padding": 0,
                "stride": 1,
                "dilation": 1,
                "groups": 1,
                "bias": True,
                "fusion_scaling": 0.1,
                "formula": "stem+0.1*fusion(concat(fine,half,quarter))",
                "disabled_branch": "zero_slot_skip_compute_keep_allocated_parameters",
            },
            "convolution": {
                "kernel_size": 3,
                "padding": 1,
                "padding_mode": "replicate",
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
                "allocation_order_independent_of_variant": True,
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


def build_model(config: dict[str, object]) -> MultiscaleSR:
    """Validate every field before parameter allocation or RNG consumption."""
    if type(config) is not dict:
        raise TypeError("config must be a JSON object")
    if "scale" not in config or "variant" not in config:
        raise ValueError("config.scale and config.variant are required")
    expected = default_config(config["scale"], config["variant"])
    _check_config(config, expected)
    return MultiscaleSR(expected["scale"], expected["variant"])


class _AlignedBranch(nn.Module):
    def __init__(self, factor: int):
        super().__init__()
        self.factor = factor
        self.conv1 = make_conv3x3(16, 16)
        self.conv2 = make_conv3x3(16, 16)

    def forward(self, features: Tensor) -> Tensor:
        height, width = features.shape[-2:]
        if self.factor > 1:
            padded = F.pad(
                features, (0, (-width) % self.factor, 0, (-height) % self.factor), mode="replicate"
            )
            features = F.avg_pool2d(padded, kernel_size=self.factor, stride=self.factor)
        features = features + 0.1 * self.conv2(torch.relu(self.conv1(features)))
        if self.factor > 1:
            # Keep coarse centers fixed even when height/width are odd or tiny.
            features = F.interpolate(
                features,
                scale_factor=self.factor,
                mode="bilinear",
                align_corners=False,
                antialias=False,
            )
        return features[:, :, :height, :width]


class MultiscaleSR(nn.Module):
    """Fixed three-branch candidate with matched-allocation removal ablations."""

    def __init__(self, scale: int, variant: str = "full"):
        super().__init__()
        config = default_config(scale, variant)
        self.scale, self.variant = config["scale"], config["variant"]
        self.enabled_branches = tuple(config["settings"]["enabled_branches"])
        self.stem = make_conv3x3(3, 16)
        self.branches = nn.ModuleDict(
            {f"{name}_branch": _AlignedBranch(factor) for name, factor in _FACTORS.items()}
        )
        self.fusion = nn.Conv2d(48, 16, 1, bias=True, device="cpu", dtype=torch.float32)
        nn.init.normal_(self.fusion.weight, mean=0.0, std=math.sqrt(2.0 / 48))
        nn.init.zeros_(self.fusion.bias)
        self.head = ResidualReconstructionHead(16, self.scale)
        count = sum(parameter.numel() for parameter in self.parameters())
        if count != config["parameter_count"] or count > MAX_PARAMETERS:
            raise RuntimeError("multiscale parameter identity/budget mismatch")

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
                raise ValueError("multiscale parameters must retain FP32 dtype")
            if parameter.device != rgb.device:
                raise ValueError("multiscale parameters and rgb must be on the same device")
        if not bool(torch.isfinite(rgb).all()) or bool(((rgb < 0) | (rgb > 1)).any()):
            raise ValueError("rgb must contain finite linear-SDR values in [0, 1]")
        stem = self.stem(rgb)
        branches = [
            branch(stem)
            if name.removesuffix("_branch") in self.enabled_branches
            else torch.zeros_like(stem)
            for name, branch in self.branches.items()
        ]
        features = stem + 0.1 * self.fusion(torch.cat(branches, dim=1))
        return self.head(features, rgb)
