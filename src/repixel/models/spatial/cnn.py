"""The fixed Plain24-R native 2x/4x model for ReplicateResidual-SDR-v1.

Inputs are nonempty NCHW FP32 linear-SDR RGB in [0, 1]; outputs are NCHW
RGB at the selected native scale and remain unclipped. The shared A033 head
validates source values and adds the half-pixel bilinear baseline exactly once.
Color metadata and provenance must be checked by the caller, since tensors
alone cannot authenticate them. Only CPU FP32 eager execution is verified.

Construction allocates CPU FP32 parameters independently of Torch's global
defaults and consumes the caller's CPU RNG without reseeding. Configuration
identifies the complete fixed recipe, not weights, a training seed, or a device.
Changing width, depth, padding or initialization requires another architecture
identity. Callers may explicitly move this module; implicit conversion or
fallback is never performed. Eager validation is not an export guarantee.
"""

from __future__ import annotations

try:
    import torch
    from torch import Tensor, nn
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise ImportError(
        "RePixel spatial CNN requires optional PyTorch; install repixel[train]."
    ) from exc

from repixel.models.spatial.upsampling import (
    PROTOCOL_ID,
    ResidualReconstructionHead,
    make_conv3x3,
    validate_scale,
)


__all__ = ["Plain24R", "build_model", "default_config"]


def default_config(scale: int) -> dict[str, object]:
    """Return a fresh complete JSON configuration for one native scale.

    Every field is required by :func:`build_model`; unsupported values and
    unknown fields reject instead of silently selecting a different model.
    The parameter count includes all trainable convolution weights and biases.
    """
    if type(scale) is not int:
        raise TypeError("scale must be a JSON integer, not bool or a coercion")
    scale = validate_scale(scale)
    return {
        "schema_version": 1,
        "architecture": "Plain24-R",
        "protocol": PROTOCOL_ID,
        "scale": scale,
        "parameter_count": 11088 + 651 * scale**2,
        "settings": {
            "input_channels": 3,
            "output_channels": 3,
            "feature_channels": 24,
            "trunk_convolutions": 3,
            "activation": "relu_after_each_trunk_convolution",
            "convolution": {
                "kernel_size": 3,
                "stride": 1,
                "padding": 1,
                "padding_mode": "replicate",
                "dilation": 1,
                "groups": 1,
                "bias": True,
            },
            "initialization": {
                "non_head_weights": "normal(0,sqrt(2/(9*Cin)))",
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
    }


def _check_config(actual: object, expected: object, path: str = "config") -> None:
    """Check JSON types as well as values (notably bool versus int)."""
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
        raise ValueError(f"{path} must equal {expected!r} for Plain24-R")


def build_model(config: dict[str, object]) -> Plain24R:
    """Construct only an exactly matching, complete Plain24-R configuration.

    Validation finishes before allocating parameters or consuming the RNG.
    This module is an architecture-specific builder, not a fallback factory.
    """
    if type(config) is not dict:
        raise TypeError("config must be a JSON object")
    if "scale" not in config:
        raise ValueError("config.scale is required")
    expected = default_config(config["scale"])
    _check_config(config, expected)
    return Plain24R(expected["scale"])


class Plain24R(nn.Module):
    """Three 24-channel Conv/ReLU stages and one shared residual RGB head.

    ``trunk`` contains exactly Conv3->24/ReLU, Conv24->24/ReLU and
    Conv24->24/ReLU. ``head.conv`` produces 3*scale**2 phase channels and is
    initially zero. Initial output therefore equals the shared baseline
    exactly; a first head update is needed before trunk gradients can be
    nonzero. Each instance owns its own native-scale parameters.
    """

    def __init__(self, scale: int):
        super().__init__()
        if type(scale) is not int:
            raise TypeError("scale must be a JSON integer, not bool or a coercion")
        self.scale = validate_scale(scale)
        self.trunk = nn.Sequential(
            make_conv3x3(3, 24),
            nn.ReLU(),
            make_conv3x3(24, 24),
            nn.ReLU(),
            make_conv3x3(24, 24),
            nn.ReLU(),
        )
        self.head = ResidualReconstructionHead(24, self.scale)

    def to_config(self) -> dict[str, object]:
        """Return a fresh configuration with no aliases to a supplied record."""
        return default_config(self.scale)

    def forward(self, rgb: Tensor) -> Tensor:
        """Reconstruct N,3,sH,sW from N,3,H,W without casts or output clipping."""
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
        for parameter in self.parameters():
            if parameter.dtype != torch.float32:
                raise ValueError("Plain24-R parameters must retain FP32 dtype")
            if parameter.device != rgb.device:
                raise ValueError("Plain24-R parameters and rgb must be on the same device")
        # The head owns finite/range checks and the sole baseline addition.
        return self.head(self.trunk(rgb), rgb)
