"""The fixed Res16x3-R native 2x/4x model for ReplicateResidual-SDR-v1.

The stem is linear. Each of the three independent blocks evaluates
``f + 0.1 * conv2(relu(conv1(f)))``; there is no activation after its addition.
The shared reconstruction head performs one native pixel shuffle and adds one
half-pixel bilinear RGB baseline. Its zero initialization makes the initial
prediction exactly the baseline. A head update is necessary before nonzero
gradients can reach the feature extractor.

Inputs are nonempty NCHW FP32 RGB with finite linear-SDR values in [0, 1].
Outputs remain unclipped. Color metadata and exposure are caller contracts;
tensor values cannot prove them. Construction always allocates CPU FP32
parameters and consumes the caller's CPU Torch RNG without reseeding. Callers
may explicitly move the module; no device/dtype conversion or fallback is
performed here. Only CPU FP32 eager execution is verified. Value checks read
tensors eagerly and are not certified for tracing or export.
"""

from __future__ import annotations

try:
    import torch
    from torch import Tensor, nn
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise ImportError(
        "RePixel spatial residual model requires optional PyTorch; install repixel[train]."
    ) from exc

from repixel.models.spatial.upsampling import (
    PROTOCOL_ID,
    ResidualReconstructionHead,
    make_conv3x3,
    validate_scale,
)


__all__ = ["Res16x3R", "build_model", "default_config"]


def default_config(scale: int) -> dict[str, object]:
    """Return a fresh complete JSON configuration for the fixed native model.

    Scale is the sole model choice. Changing width, depth, residual scaling or
    any other declared setting requires a different architecture identity.
    The count includes every trainable convolution weight and bias.
    """
    if type(scale) is not int:
        raise TypeError("scale must be a JSON integer, not bool or a coercion")
    scale = validate_scale(scale)
    return {
        "schema_version": 1,
        "architecture": "Res16x3-R",
        "protocol": PROTOCOL_ID,
        "scale": scale,
        "parameter_count": 14368 + 435 * scale**2,
        "settings": {
            "input_channels": 3,
            "output_channels": 3,
            "feature_channels": 16,
            "stem": {"in_channels": 3, "out_channels": 16, "activation": None},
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
    """Check complete JSON structure, exact scalar types and selected values."""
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
        raise ValueError(f"{path} must equal {expected!r} for Res16x3-R")


def build_model(config: dict[str, object]) -> Res16x3R:
    """Validate the complete Res16x3-R recipe before allocating parameters.

    Unknown, omitted or changed settings reject without consuming the RNG.
    This architecture-specific builder never substitutes a different model.
    """
    if type(config) is not dict:
        raise TypeError("config must be a JSON object")
    if "scale" not in config:
        raise ValueError("config.scale is required")
    expected = default_config(config["scale"])
    _check_config(config, expected)
    return Res16x3R(expected["scale"])


class _ResidualBlock(nn.Module):
    """One fixed 16-channel residual block with its own two convolutions."""

    def __init__(self):
        super().__init__()
        self.conv1 = make_conv3x3(16, 16)
        self.relu = nn.ReLU()
        self.conv2 = make_conv3x3(16, 16)

    def forward(self, features: Tensor) -> Tensor:
        return features + 0.1 * self.conv2(self.relu(self.conv1(features)))


class Res16x3R(nn.Module):
    """A linear 16-channel stem, three residual blocks and one RGB head.

    ``stem``, ``blocks`` and ``head.conv`` expose the fixed architecture for
    inspection and normal PyTorch state-dict training/inference workflows.
    Different instances and blocks never share parameter storage.
    """

    def __init__(self, scale: int):
        super().__init__()
        # Keep direct construction and JSON construction on the same contract.
        if type(scale) is not int:
            raise TypeError("scale must be a JSON integer, not bool or a coercion")
        self.scale = validate_scale(scale)
        self.stem = make_conv3x3(3, 16)
        self.blocks = nn.Sequential(*(_ResidualBlock() for _ in range(3)))
        self.head = ResidualReconstructionHead(16, self.scale)

    def to_config(self) -> dict[str, object]:
        """Return a fresh recipe with no aliases to caller-supplied records."""
        return default_config(self.scale)

    def forward(self, rgb: Tensor) -> Tensor:
        """Reconstruct N,3,sH,sW without input casts or prediction clipping."""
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
                raise ValueError("Res16x3-R parameters must retain FP32 dtype")
            if parameter.device != rgb.device:
                raise ValueError("Res16x3-R parameters and rgb must be on the same device")
        # The head owns source finite/range checks and the only baseline addition.
        return self.head(self.blocks(self.stem(rgb)), rgb)
