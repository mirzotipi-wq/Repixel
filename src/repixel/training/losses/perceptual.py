"""Original fixed RGB feature diagnostic; no learned perceptual metric.

The source and all coefficients are original RePixel work under Apache-2.0
(repository LICENSE). No pretrained weights, external image assets, downloads,
or provider imports are used. The empty approved-weight policy is unchanged.

For an NCHW linear-SDR RGB image x, Bk(x) is the per-channel k-by-k mean
with stride one and replicated borders. F(x) = (B3(x), B5(x), x-B3(x)).
The proxy is .5*mean((B3(p)-B3(t))**2) +
.375*mean((B5(p)-B5(t))**2) + .125*mean(((p-B3(p))-(t-B3(t)))**2).
Each mean includes every batch, channel and spatial element; coefficients
sum to one. The objective is mse_weight*MSE + proxy_weight*proxy.
These fixed analytic coefficients are not learned or human calibrated.

Targets must be in [0,1]. Predictions are retained, including overshoot;
the explicit [-4,4] safety envelope rejects extreme predictions, never clips
them. No encoding, channel normalization, resizing, crop or quantization is
performed. CPU FP32/FP64 are supported; FP64 permits numerical gradcheck.
Targets are detached supervision. Tensor metadata cannot prove color space.

The optional fixed-budget runner is a tiny original-fixture fitting study,
separate from the shared training engine and deferred S1. Its held-out analytic
fixtures do not establish perceptual validity or representative scene quality.
Acquisition averages stored FP32 HR in FP64, then narrows once to FP32.
Reported diagnostics cast both images to FP64 before arithmetic; training
objectives retain the FP32 model output precision.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import platform
import time

try:
    import torch
    from torch import Tensor, nn
    from torch.nn import functional as F
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise ImportError(
        "RePixel diagnostic losses require optional PyTorch; install repixel[train]."
    ) from exc


PROTOCOL = "FixedRGBPyramidProxy-v1"
MAX_BATCH_PIXELS = 65_536
MAX_DIMENSION = 512
MAX_BATCH = 4


def _weight(value: float, name: str) -> float:
    if type(value) is not float:
        raise TypeError(f"{name} must be a JSON float")
    if not math.isfinite(value) or not 0.0 <= value <= 4.0:
        raise ValueError(f"{name} must be finite and in [0,4]")
    return value


def default_config(*, mse_weight: float = 1.0, proxy_weight: float = 0.25) -> dict:
    """Complete fresh loss identity; changing fixed features needs a new ID."""
    mse_weight = _weight(mse_weight, "mse_weight")
    proxy_weight = _weight(proxy_weight, "proxy_weight")
    if mse_weight + proxy_weight == 0.0:
        raise ValueError("at least one objective weight must be positive")
    return {
        "schema_version": 1,
        "protocol": PROTOCOL,
        "interpretation": "original_fixed_feature_diagnostic_not_learned_perceptual_quality",
        "provenance": {
            "source": "original_RePixel_A045_formula_and_coefficients",
            "source_file": "src/repixel/training/losses/perceptual.py",
            "license": "Apache-2.0",
            "license_file": "LICENSE",
            "external_assets": [],
            "learned_weights": False,
        },
        "input": {
            "layout": "NCHW_RGB",
            "color_profile": "linear_srgb_d65_sdr_v1",
            "device": "cpu",
            "dtypes": ["float32", "float64"],
            "target_range": [0.0, 1.0],
            "prediction_envelope": [-4.0, 4.0],
            "clipping": False,
            "normalization": "identity_no_encoding_or_channel_standardization",
            "target_gradient": "detached",
            "max_batch": MAX_BATCH,
            "max_dimension": MAX_DIMENSION,
            "max_batch_pixels": MAX_BATCH_PIXELS,
        },
        "features": {
            "box_sizes": [3, 5],
            "box_coefficients": [1.0 / 9.0, 1.0 / 25.0],
            "padding": "replicate",
            "stride": 1,
            "bands": ["box3", "box5", "identity_minus_box3"],
            "squared_error_weights": [0.5, 0.375, 0.125],
            "reduction": "mean_N_C_H_W_per_band_then_weighted_sum",
            "trainable_parameters": 0,
        },
        "objective": {"mse_weight": mse_weight, "proxy_weight": proxy_weight},
    }


def _same(actual: object, expected: object, path: str = "config") -> None:
    if type(actual) is not type(expected):
        raise TypeError(f"{path} must have JSON type {type(expected).__name__}")
    if isinstance(expected, dict):
        if actual.keys() != expected.keys():
            raise ValueError(f"{path} must have exactly the declared keys")
        for key in expected:
            _same(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f"{path} must have {len(expected)} elements")
        for index, value in enumerate(expected):
            _same(actual[index], value, f"{path}[{index}]")
    elif actual != expected:
        raise ValueError(f"{path} must equal {expected!r}")


def build_loss(config: dict) -> FixedFeatureProxyLoss:
    """Reject missing, unknown, mistyped or modified fixed-contract fields."""
    if type(config) is not dict:
        raise TypeError("config must be a JSON object")
    objective = config.get("objective")
    if type(objective) is not dict or set(objective) != {"mse_weight", "proxy_weight"}:
        raise ValueError("config.objective requires exactly mse_weight and proxy_weight")
    expected = default_config(**objective)
    _same(config, expected)
    return FixedFeatureProxyLoss(**objective)


def _validate_pair(prediction: Tensor, target: Tensor) -> None:
    for name, value in (("prediction", prediction), ("target", target)):
        if not isinstance(value, Tensor):
            raise TypeError(f"{name} must be a PyTorch tensor")
        if value.layout != torch.strided or value.device.type != "cpu":
            raise ValueError(f"{name} must be a materialized CPU strided tensor")
        if value.dtype not in (torch.float32, torch.float64):
            raise ValueError(f"{name} must already have float32 or float64 dtype")
        if value.ndim != 4 or value.shape[1] != 3 or min(value.shape) < 1:
            raise ValueError(f"{name} must have nonempty NCHW RGB shape")
        n, _, h, w = value.shape
        if n > MAX_BATCH or max(h, w) > MAX_DIMENSION or n * h * w > MAX_BATCH_PIXELS:
            raise ValueError(f"{name} exceeds the declared input geometry budget")
        if not bool(torch.isfinite(value).all()):
            raise ValueError(f"{name} must contain only finite values")
    if prediction.shape != target.shape or prediction.dtype != target.dtype:
        raise ValueError("prediction and target must have identical shape and dtype")
    if bool(((target < 0.0) | (target > 1.0)).any()):
        raise ValueError("target must be in normalized linear-SDR [0,1]")
    if bool(((prediction < -4.0) | (prediction > 4.0)).any()):
        raise ValueError("prediction exceeds unclipped [-4,4] safety envelope")


def _box(image: Tensor, size: int) -> Tensor:
    pad = size // 2
    return F.avg_pool2d(F.pad(image, (pad, pad, pad, pad), mode="replicate"), size, stride=1)


class FixedFeatureProxyLoss(nn.Module):
    """Parameter-free analytic proxy, optionally combined with pixel MSE.

    ``components`` returns differentiable scalar ``mse``, ``proxy`` and
    ``total``. ``forward`` returns ``total``. No global RNG is consumed.
    """

    def __init__(self, *, mse_weight: float = 1.0, proxy_weight: float = 0.25):
        super().__init__()
        config = default_config(mse_weight=mse_weight, proxy_weight=proxy_weight)
        self._weights = tuple(config["objective"].values())

    def to_config(self) -> dict:
        return default_config(mse_weight=self._weights[0], proxy_weight=self._weights[1])

    def components(self, prediction: Tensor, target: Tensor) -> dict[str, Tensor]:
        _validate_pair(prediction, target)
        with torch.autocast(device_type="cpu", enabled=False):
            # Linearity makes filtering the error exactly equivalent in real
            # arithmetic to subtracting fixed features, with fewer allocations.
            error = prediction - target.detach()
            box3 = _box(error, 3)
            box5 = _box(error, 5)
            mse = error.square().mean()
            proxy = (
                0.5 * box3.square().mean()
                + 0.375 * box5.square().mean()
                + 0.125 * (error - box3).square().mean()
            )
            total = self._weights[0] * mse + self._weights[1] * proxy
        return {"mse": mse, "proxy": proxy, "total": total}

    def forward(self, prediction: Tensor, target: Tensor) -> Tensor:
        return self.components(prediction, target)["total"]


def default_ablation_config() -> dict:
    """Predeclared fixed experiment; budgets cannot be raised by a config edit."""
    return {
        "schema_version": 1,
        "experiment_id": "A045-fixed-proxy-plumbing-v2",
        "status": "diagnostic_only_not_S1_or_quality_promotion",
        "loss_protocol": PROTOCOL,
        "variants": [
            {"id": "mse", "loss": default_config(mse_weight=1.0, proxy_weight=0.0)},
            {"id": "mixed", "loss": default_config(mse_weight=1.0, proxy_weight=1.0)},
            {"id": "proxy_only", "loss": default_config(mse_weight=0.0, proxy_weight=1.0)},
        ],
        "model": "Plain24-R",
        "scales": [2, 4],
        "seeds": [45, 46],
        "initialization": "one_native_model_per_scale_seed_deepcopied_for_every_variant",
        "fixtures": {
            "source": "original_RePixel_A045_analytic_RGB",
            "license": "Apache-2.0",
            "lr_shape": [2, 3, 6, 8],
            "train_phases": [0, 1],
            "heldout_phases": [2, 3],
            "formula": (
                "H=6*s,W=8*s; y=i/(H-1),x=j/(W-1); "
                "c=((j+phase)//3+(i+phase)//2)%2; "
                "R=.15+.45*x+.15*c; G=.15+.45*y+.15*(1-c); "
                "B=.2+.2*x+.2*y+.15*((j+2*phase)>=W//2); "
                "LR=float32(nonoverlapping_s_by_s_stored_FP32_HR_block_mean_in_float64)"
            ),
            "acquisition": {
                "method": "exact_box_mean_v1",
                "stored_hr_dtype": "float32",
                "accumulation_dtype": "float64",
                "output_dtype": "float32",
                "narrowings_after_accumulation": 1,
            },
            "reuse": "identical_train_and_heldout_tensors_across_variants_and_seeds_per_scale",
        },
        "optimizer": {
            "name": "SGD",
            "learning_rate": 0.04,
            "momentum": 0.0,
            "weight_decay": 0.0,
            "steps_per_trial": 12,
        },
        "budget": {
            "trials": 12,
            "max_total_optimizer_updates": 144,
            "max_parameters_per_model": 21_504,
            "max_batch_hr_pixels": 1536,
            "max_trial_wall_seconds": 10.0,
            "max_study_wall_seconds": 60.0,
            "external_command_timeout_seconds": 180,
            "device": "cpu",
            "dtype": "float32",
            "intraop_threads": 1,
        },
        "measurement": {
            "splits": ["train", "heldout_analytic"],
            "metrics": ["mse", "psnr_db", "fixed_feature_proxy", "overshoot_values"],
            "aggregation": "mean_over_all_batch_RGB_elements_then_PSNR_peak_1",
            "arithmetic_dtype": "float64_cast_before_subtraction_filtering_and_reduction",
            "training_objective_dtype": "float32",
            "prediction_clipping": False,
            "crop_border": 0,
            "identities": "sha256_names_shapes_dtypes_and_contiguous_raw_tensor_bytes",
            "timing": "wall_and_process_CPU_training_loop_only; not_inference_latency",
            "limitations": [
                "Small related analytic fixtures are not representative or perceptually validated.",
                "Mixed loss changes gradient magnitude; identical SGD rate is not retuned.",
                "No learned perceptual score, model promotion, GPU or deferred S1 execution.",
            ],
        },
    }


def _tensor_hash(tensors: dict[str, Tensor]) -> str:
    digest = hashlib.sha256()
    for name, tensor in sorted(tensors.items()):
        digest.update(json.dumps([name, list(tensor.shape), str(tensor.dtype)]).encode())
        digest.update(tensor.detach().contiguous().numpy().tobytes())
    return digest.hexdigest()


def _fixtures(scale: int, phases: list[int]) -> tuple[Tensor, Tensor]:
    height, width = 6 * scale, 8 * scale
    iy = torch.arange(height, device="cpu", dtype=torch.float32)[:, None]
    ix = torch.arange(width, device="cpu", dtype=torch.float32)[None, :]
    y, x = iy / (height - 1), ix / (width - 1)
    images = []
    for phase in phases:
        checker = ((ix + phase) // 3 + (iy + phase) // 2) % 2
        red = 0.15 + 0.45 * x + 0.15 * checker
        green = 0.15 + 0.45 * y + 0.15 * (1 - checker)
        blue = 0.2 + 0.2 * x + 0.2 * y + 0.15 * ((ix + 2 * phase) >= width // 2)
        images.append(torch.stack((red, green, blue)))
    hr = torch.stack(images)
    # The frozen acquisition contract accumulates stored FP32 HR in FP64,
    # followed by exactly one narrowing. FP32 reduction differs on these data.
    lr = hr.reshape(len(phases), 3, 6, scale, 8, scale).mean(dim=(3, 5), dtype=torch.float64)
    lr = lr.to(torch.float32)
    return lr, hr


def _measure(prediction: Tensor, target: Tensor) -> dict:
    _validate_pair(prediction, target)
    # Evaluation follows the accepted cast-before-arithmetic FP64 convention;
    # it does not change the training loss or the stored/predicted FP32 images.
    parts = FixedFeatureProxyLoss().components(
        prediction.detach().to(torch.float64), target.detach().to(torch.float64)
    )
    mse = float(parts["mse"])
    return {
        "mse": mse,
        "psnr_db": -10.0 * math.log10(mse) if mse > 0.0 else None,
        "psnr_exact_match": mse == 0.0,
        "fixed_feature_proxy": float(parts["proxy"]),
        "overshoot_values": int(((prediction < 0.0) | (prediction > 1.0)).sum()),
        "arithmetic_dtype": "float64",
    }


def run_diagnostic_ablation(config: dict) -> dict:
    """Run exactly the predeclared CPU study, checking caps around each update.

    A failed or over-budget run raises without a success record. The external
    timeout provides the hard process limit for non-cooperative native calls.
    RNG state is restored; no model, checkpoint or shared engine is modified.
    """
    _same(config, default_ablation_config())
    if torch.get_num_threads() != 1:
        raise ValueError("ablation requires exactly one PyTorch intraop thread")
    from repixel.models.spatial.cnn import Plain24R

    began = time.monotonic()
    total_updates = 0
    result = {
        "experiment_id": config["experiment_id"],
        "config_sha256": hashlib.sha256(
            json.dumps(config, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "environment": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "platform": platform.platform(),
            "device": "cpu",
            "dtype": "float32",
            "intraop_threads": torch.get_num_threads(),
            "interop_threads": torch.get_num_interop_threads(),
        },
        "fixtures": [],
        "acquisition": deepcopy(config["fixtures"]["acquisition"]),
        "measurement": deepcopy(config["measurement"]),
        "trials": [],
        "actual_updates": 0,
        "learned_perceptual_measurement": {
            "available": False,
            "value": None,
            "reason": "no_approved_learned_weights; original_proxy_only",
        },
    }

    def guard(trial_began: float) -> None:
        now = time.monotonic()
        if now - began > config["budget"]["max_study_wall_seconds"]:
            raise TimeoutError("study wall budget exhausted")
        if now - trial_began > config["budget"]["max_trial_wall_seconds"]:
            raise TimeoutError("trial wall budget exhausted")

    with torch.random.fork_rng(devices=[]):
        for scale in config["scales"]:
            splits = {
                "train": _fixtures(scale, config["fixtures"]["train_phases"]),
                "heldout_analytic": _fixtures(scale, config["fixtures"]["heldout_phases"]),
            }
            for split, (lr, hr) in splits.items():
                if hr.shape[0] * hr.shape[2] * hr.shape[3] > 1536:
                    raise ValueError("study input budget exceeded")
                result["fixtures"].append(
                    {
                        "scale": scale,
                        "split": split,
                        "lr_shape": list(lr.shape),
                        "hr_shape": list(hr.shape),
                        "sha256": _tensor_hash({"lr": lr, "hr": hr}),
                    }
                )
            for seed in config["seeds"]:
                torch.manual_seed(seed)
                initial = Plain24R(scale)
                count = sum(p.numel() for p in initial.parameters())
                if count > config["budget"]["max_parameters_per_model"]:
                    raise ValueError("study parameter budget exceeded")
                initial_hash = _tensor_hash(initial.state_dict())
                with torch.no_grad():
                    before = {name: _measure(initial(lr), hr) for name, (lr, hr) in splits.items()}
                for variant in config["variants"]:
                    trial_began = time.monotonic()
                    guard(trial_began)
                    model = deepcopy(initial)
                    assert _tensor_hash(model.state_dict()) == initial_hash
                    loss = build_loss(variant["loss"])
                    optimizer = torch.optim.SGD(model.parameters(), lr=0.04, momentum=0.0)
                    started_wall, started_cpu = time.perf_counter(), time.process_time()
                    steps = 0
                    for _ in range(config["optimizer"]["steps_per_trial"]):
                        guard(trial_began)
                        if total_updates >= config["budget"]["max_total_optimizer_updates"]:
                            raise RuntimeError("optimizer update budget exhausted")
                        optimizer.zero_grad(set_to_none=True)
                        objective = loss(model(splits["train"][0]), splits["train"][1])
                        if not bool(torch.isfinite(objective)):
                            raise ValueError("nonfinite study loss")
                        objective.backward()
                        if any(
                            p.grad is None or not bool(torch.isfinite(p.grad).all())
                            for p in model.parameters()
                        ):
                            raise ValueError("missing or nonfinite study parameter gradient")
                        optimizer.step()
                        steps += 1
                        total_updates += 1
                        guard(trial_began)
                    wall_seconds = time.perf_counter() - started_wall
                    cpu_seconds = time.process_time() - started_cpu
                    with torch.no_grad():
                        after = {name: _measure(model(lr), hr) for name, (lr, hr) in splits.items()}
                    guard(trial_began)
                    result["trials"].append(
                        {
                            "scale": scale,
                            "seed": seed,
                            "variant": variant["id"],
                            "parameter_count": count,
                            "initial_state_sha256": initial_hash,
                            "final_state_sha256": _tensor_hash(model.state_dict()),
                            "actual_updates": steps,
                            "before": before,
                            "after": after,
                            "train_wall_seconds": wall_seconds,
                            "train_cpu_seconds": cpu_seconds,
                        }
                    )
    result["actual_updates"] = total_updates
    result["study_wall_seconds"] = time.monotonic() - began
    result["status"] = "completed_diagnostic_only"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ablation", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_diagnostic_ablation(json.loads(args.ablation.read_text()))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"status": result["status"], "actual_updates": result["actual_updates"]}))


if __name__ == "__main__":
    main()
