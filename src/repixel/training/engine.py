"""Injected, cooperatively bounded CPU FP32 training for original-data plumbing.

Importing this module needs only the standard library. PyTorch is loaded when
training is requested. This engine owns neither model construction, provenance
validation, data shuffling, checkpoints, nor experiment tracking.
"""

from __future__ import annotations

from collections.abc import Mapping
import math
import time
from types import MappingProxyType


_CONFIG_KEYS = frozenset(
    (
        "device",
        "precision",
        "loss",
        "batch_size",
        "accumulation_steps",
        "max_steps",
        "max_wall_seconds",
    )
)


def _integer(value, name, *, minimum=1):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer, not bool")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


def _config(config, start_step):
    if not isinstance(config, Mapping):
        raise TypeError("config must be a mapping")
    if set(config) != _CONFIG_KEYS:
        raise ValueError(f"config must contain exactly these keys: {sorted(_CONFIG_KEYS)}")
    config = dict(config)
    if config["device"] != "cpu":
        raise ValueError("unsupported device: this engine supports CPU only; no automatic fallback")
    if config["precision"] != "fp32":
        raise ValueError("unsupported precision: this engine supports CPU fp32 only")
    if config["loss"] != "mse":
        raise ValueError("unsupported loss: this engine supports explicit mse only")
    for key in ("batch_size", "accumulation_steps"):
        _integer(config[key], key)
    _integer(config["max_steps"], "max_steps", minimum=0)
    _integer(start_step, "start_step", minimum=0)
    if start_step > config["max_steps"]:
        raise ValueError("start_step cannot exceed the absolute max_steps target")
    wall = config["max_wall_seconds"]
    if isinstance(wall, bool) or not isinstance(wall, (int, float)):
        raise TypeError("max_wall_seconds must be a finite nonnegative number")
    if not math.isfinite(wall) or wall < 0:
        raise ValueError("max_wall_seconds must be finite and nonnegative")
    return config


def _check_model(torch, model, optimizer):
    if not isinstance(model, torch.nn.Module) or not isinstance(optimizer, torch.optim.Optimizer):
        raise TypeError("model and optimizer must be injected PyTorch Module and Optimizer objects")
    parameters = list(model.parameters())
    trainable = [p for p in parameters if p.requires_grad]
    if not trainable:
        raise ValueError("model must have at least one trainable parameter")
    for tensor in parameters + list(model.buffers()):
        if tensor.device.type != "cpu":
            raise ValueError("model parameters and buffers must already be on CPU")
        if tensor.is_complex() or (tensor.is_floating_point() and tensor.dtype != torch.float32):
            raise ValueError("model floating parameters and buffers must already have fp32 dtype")
    owned = [p for group in optimizer.param_groups for p in group["params"]]
    owned_ids = {id(p) for p in owned}
    if (
        len(owned_ids) != len(owned)
        or not owned_ids.issubset({id(p) for p in parameters})
        or not {id(p) for p in trainable}.issubset(owned_ids)
    ):
        raise ValueError(
            "optimizer must own every trainable model parameter exactly once, and no others"
        )
    return parameters


def _check_batch(torch, batch):
    if not isinstance(batch, Mapping) or "lr" not in batch or "hr" not in batch:
        raise ValueError("each batch must be a mapping containing lr and hr tensors")
    lr, hr = batch["lr"], batch["hr"]
    for name, tensor in (("lr", lr), ("hr", hr)):
        if not isinstance(tensor, torch.Tensor):
            raise TypeError(f"{name} must be a PyTorch tensor")
        if tensor.device.type != "cpu" or tensor.dtype != torch.float32:
            raise ValueError(f"{name} must already be a CPU fp32 tensor")
        if tensor.ndim != 4 or tensor.shape[1] != 3 or any(d <= 0 for d in tensor.shape):
            raise ValueError(f"{name} must have nonempty NCHW RGB shape")
        if tensor.requires_grad:
            raise ValueError(f"{name} data must not require gradients")
    if lr.shape[0] != hr.shape[0]:
        raise ValueError("lr and hr must contain the same number of samples")
    return lr, hr


def train_steps(model, optimizer, batches, *, config, start_step=0, stop_requested, on_step):
    """Perform finite MSE updates and return truthful invocation progress.

    ``config`` has exactly the seven keys in ``configs/training/base.json``.
    ``max_steps`` is the absolute completed-update target, including
    ``start_step``; ``max_wall_seconds`` bounds this invocation. Zero targets or
    wall budgets are valid. The caller supplies the resumed model/optimizer and
    data cursor; this function never skips or repeats the input iterable.

    Batches are mappings with CPU float32 NCHW RGB ``lr``/``hr`` tensors.
    Each supplied batch is split into microbatches of at most ``batch_size``;
    short tails are kept. Up to ``accumulation_steps`` microbatches form one
    update. Summed squared-error gradients are divided by the actual target
    element count, so unequal sizes and a final incomplete group are correctly
    weighted. Nominal effective batch size is batch_size * accumulation_steps.
    A clean end of input flushes a partial group; cancellation or timeout drops
    its pending gradients. The iterable is never automatically restarted.

    ``stop_requested()`` is checked at operation boundaries. ``on_step(event)``
    receives a read-only mapping after a finite optimizer update, while the
    budget still permits the callback: completed_steps, loss, samples,
    accumulation_steps (actual microbatch count), elapsed_seconds. It can copy
    the mapping with ``dict(event)`` for JSON/checkpoint/tracker adapters.

    The result contains completed_steps (absolute), steps_this_run, status,
    stop_reason, losses (one pre-update mean per returned optimizer step), and
    elapsed_seconds. Only reaching max_steps returns status=completed. Early
    exhaustion/cancellation/timeout returns interrupted; nonfinite values or
    runtime failures return failed. Invalid configuration/model/optimizer and
    a missing PyTorch dependency raise before training starts. Runtime errors
    include error_type/error; optimizer exceptions also mark
    optimizer_state_uncertain because arbitrary optimizers are not atomic.

    A step is counted immediately after optimizer.step() returns, even if a
    subsequent nonfinite check, deadline or callback fails. No rollback is
    implied. Model parameters/buffers and all data/output/loss/gradients are
    checked for finiteness. Pending gradients are cleared and the original
    per-module train/eval flags are restored on exit.

    Wall/cancellation checks are cooperative: no operation starts after an
    observed limit, but an injected iterator, model, optimizer or callback may
    itself block or overrun it. Hard preemption requires the caller's process
    supervisor. No implicit device/dtype conversion, thread changes, mixed
    precision, clipping, optimizer closure, or hidden downstream imports occur.
    """
    began = time.monotonic()
    config = _config(config, start_step)
    if not callable(stop_requested) or not callable(on_step):
        raise TypeError("stop_requested and on_step must be callable")
    completed = start_step
    losses = []

    def result(status, reason, error=None, *, uncertain=False):
        output = {
            "completed_steps": completed,
            "steps_this_run": completed - start_step,
            "status": status,
            "stop_reason": reason,
            "losses": list(losses),
            "elapsed_seconds": max(0.0, time.monotonic() - began),
        }
        if error is not None:
            output.update(error_type=type(error).__name__, error=str(error))
        if uncertain:
            output["optimizer_state_uncertain"] = True
        return output

    def stopped():
        if time.monotonic() - began >= config["max_wall_seconds"]:
            return "max_wall_seconds"
        if stop_requested():
            return "stop_requested"
        if time.monotonic() - began >= config["max_wall_seconds"]:
            return "max_wall_seconds"
        return None

    if completed == config["max_steps"]:
        return result("completed", "max_steps")
    reason = stopped()
    if reason:
        return result("interrupted", reason)
    try:
        import torch
    except ImportError as error:
        raise RuntimeError(
            "CPU training requires the optional PyTorch training dependency"
        ) from error

    parameters = _check_model(torch, model, optimizer)
    tensors = parameters + list(model.buffers())

    def finite(values):
        return all(bool(torch.isfinite(value).all()) for value in values)

    modes = [(module, module.training) for module in model.modules()]
    phase = "setup"
    try:
        optimizer.zero_grad(set_to_none=True)
        if not finite(tensors):
            return result("failed", "nonfinite_model")
        reason = stopped()
        if reason:
            return result("interrupted", reason)
        model.train()
        phase = "batch"
        iterator = iter(batches)
        active = None
        offset = 0
        exhausted = False
        while completed < config["max_steps"]:
            total_elements = total_samples = microbatches = 0
            loss_sum = 0.0
            while microbatches < config["accumulation_steps"]:
                phase = "stop_requested"
                reason = stopped()
                if reason:
                    return result("interrupted", reason)
                phase = "batch"
                if active is None:
                    try:
                        batch = next(iterator)
                    except StopIteration:
                        exhausted = True
                        break
                    reason = stopped()
                    if reason:
                        return result("interrupted", reason)
                    active = _check_batch(torch, batch)
                    if not finite(active):
                        return result("failed", "nonfinite_batch")
                    offset = 0
                lr, hr = active
                end = min(offset + config["batch_size"], lr.shape[0])
                lr, hr = lr[offset:end], hr[offset:end]
                offset = end
                if offset == active[0].shape[0]:
                    active = None
                phase = "forward"
                reason = stopped()
                if reason:
                    return result("interrupted", reason)
                prediction = model(lr)
                if (
                    not isinstance(prediction, torch.Tensor)
                    or prediction.shape != hr.shape
                    or prediction.device.type != "cpu"
                    or prediction.dtype != torch.float32
                ):
                    raise ValueError("model output must match hr shape and CPU fp32 dtype exactly")
                if not finite([prediction]):
                    return result("failed", "nonfinite_prediction")
                reason = stopped()
                if reason:
                    return result("interrupted", reason)
                phase = "loss"
                squared_error = (prediction - hr).square().sum()
                if not finite([squared_error]):
                    return result("failed", "nonfinite_loss")
                loss_sum += squared_error.detach().item()
                phase = "backward"
                reason = stopped()
                if reason:
                    return result("interrupted", reason)
                squared_error.backward()
                if not finite([p.grad for p in parameters if p.grad is not None]):
                    return result("failed", "nonfinite_gradient")
                microbatches += 1
                total_samples += hr.shape[0]
                total_elements += hr.numel()
            if microbatches == 0:
                return result("interrupted", "data_exhausted")
            with torch.no_grad():
                for parameter in parameters:
                    if parameter.grad is not None:
                        parameter.grad.div_(total_elements)
            if not finite([p.grad for p in parameters if p.grad is not None]):
                return result("failed", "nonfinite_gradient")
            phase = "stop_requested"
            reason = stopped()
            if reason:
                return result("interrupted", reason)
            phase = "optimizer"
            optimizer.step()
            completed += 1
            losses.append(loss_sum / total_elements)
            phase = "post_update"
            optimizer.zero_grad(set_to_none=True)
            if not finite(tensors):
                return result("failed", "nonfinite_model")
            reason = stopped()
            if reason:
                return result("interrupted", reason)
            phase = "on_step"
            on_step(
                MappingProxyType(
                    {
                        "completed_steps": completed,
                        "loss": losses[-1],
                        "samples": total_samples,
                        "accumulation_steps": microbatches,
                        "elapsed_seconds": max(0.0, time.monotonic() - began),
                    }
                )
            )
            phase = "stop_requested"
            reason = stopped()
            if reason:
                return result("interrupted", reason)
            if exhausted and completed < config["max_steps"]:
                return result("interrupted", "data_exhausted")
        return result("completed", "max_steps")
    except KeyboardInterrupt as error:
        return result("interrupted", "keyboard_interrupt", error, uncertain=phase == "optimizer")
    except Exception as error:
        return result("failed", f"{phase}_error", error, uncertain=phase == "optimizer")
    finally:
        optimizer.zero_grad(set_to_none=True)
        for module, training in modes:
            module.training = training
