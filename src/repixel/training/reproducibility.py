"""Explicit process-global reproducibility controls for bounded CPU training.

Importing this module needs only the standard library. Configure before model,
optimizer or data construction; on resume configure first, then restore A027's
saved RNG states after reconstructing objects. This function never seeds a GPU,
starts training, sets memory/time budgets, or changes environment variables.
"""

import os
import platform
import random
import sys


MAX_CPU_THREADS = 64


def configure_cpu(seed, *, threads=1, deterministic=True):
    """Seed Python, legacy NumPy and the default CPU Torch generator.

    ``seed`` is an integer in [0, 2**32-1], the common NumPy seed range.
    ``threads`` is an integer in [1, 64] for both Torch intra/inter-op pools;
    ``deterministic`` is a bool. Missing NumPy/PyTorch raises explicitly, before
    any RNG or thread mutation. No optional dependency is imported at module load.

    Torch inter-op threads can be set only once, before inter-op work. If their
    actual value already matches, the setter is skipped, so repeated calls work.
    An incompatible locked setting raises before other controls or RNGs change;
    use a new process. Other runtime errors also propagate, and configuration is
    not transactional: a successfully changed inter-op pool cannot be rolled back.

    The JSON-compatible return value records observed controls, software, host,
    environment variables and limits. PYTHONHASHSEED is a startup property: its
    current environment value cannot prove this interpreter's effective seed.
    Independent NumPy Generators, Torch Generators and loader workers are outside
    this global-RNG contract. Deterministic algorithms reject known unsupported
    operations; they do not promise equality across releases, hardware or kernels.
    """
    if type(seed) is not int:
        raise TypeError("seed must be an integer, not bool")
    if not 0 <= seed <= 2**32 - 1:
        raise ValueError("seed must be between 0 and 2**32-1 inclusive")
    if type(threads) is not int:
        raise TypeError("threads must be an integer, not bool")
    if not 1 <= threads <= MAX_CPU_THREADS:
        raise ValueError(f"threads must be between 1 and {MAX_CPU_THREADS} inclusive")
    if type(deterministic) is not bool:
        raise TypeError("deterministic must be bool")

    try:
        import numpy as np
    except ImportError as error:
        raise RuntimeError("CPU reproducibility requires NumPy") from error
    try:
        import torch
    except ImportError as error:
        raise RuntimeError(
            "CPU reproducibility requires the optional PyTorch dependency"
        ) from error

    interop = torch.get_num_interop_threads()
    if interop != threads:
        try:
            torch.set_num_interop_threads(threads)
        except RuntimeError as error:
            raise RuntimeError(
                f"cannot change CPU inter-op threads from {interop} to {threads}; "
                "PyTorch permits setting this only once before inter-op work. "
                "Start a new process with the requested setting."
            ) from error
    torch.set_num_threads(threads)
    torch.use_deterministic_algorithms(deterministic, warn_only=False)
    actual = {
        "intra_op_threads": torch.get_num_threads(),
        "inter_op_threads": torch.get_num_interop_threads(),
        "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
        "deterministic_warn_only": torch.is_deterministic_algorithms_warn_only_enabled(),
    }
    if actual != {
        "intra_op_threads": threads,
        "inter_op_threads": threads,
        "deterministic_algorithms": deterministic,
        "deterministic_warn_only": False,
    }:
        raise RuntimeError(f"CPU runtime did not apply the requested controls: {actual}")

    random.seed(seed)
    np.random.seed(seed)
    # torch.manual_seed seeds all devices; use the CPU default generator only.
    torch.random.default_generator.manual_seed(seed)
    try:
        distribution = platform.freedesktop_os_release().get("PRETTY_NAME")
    except OSError:
        distribution = None
    try:
        affinity_count = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        affinity_count = None
    return {
        "schema_version": 1,
        "device": "cpu",
        "seed": seed,
        "torch_cpu_initial_seed": torch.random.initial_seed(),
        "requested": {"threads": threads, "deterministic": deterministic},
        "actual": actual,
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "torch": str(torch.__version__),
        },
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "distribution": distribution,
            "logical_cpus": os.cpu_count(),
            "affinity_cpus": affinity_count,
        },
        "thread_environment": {
            name: os.environ.get(name)
            for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")
        },
        "python_hash_seed": {
            "environment_value": os.environ.get("PYTHONHASHSEED"),
            "effective_seed": None,
            "hash_randomization_enabled": bool(sys.flags.hash_randomization),
            "changed_by_configure_cpu": False,
            "note": "Startup property; the current environment does not establish the effective seed.",
        },
        "gpu": {
            "torch_cuda_build": torch.version.cuda,
            "runtime_probed": False,
            "configured": False,
        },
        "limits": {
            "max_steps": None,
            "max_wall_seconds": None,
            "max_rss_bytes": None,
            "note": "No run budget is set here; the engine and external supervisor own those limits.",
        },
        "limitations": [
            "Only global Python, legacy NumPy and default CPU Torch RNGs are seeded.",
            "Seed custom generators and loader workers explicitly; preserve data ordering.",
            "Torch thread counts do not bound every process or NumPy BLAS thread pool.",
            "Set BLAS/OpenMP environment before process startup; values here are observations.",
            "Determinism is scoped to supported operations in the tested software/hardware stack.",
            "No GPU configuration, quality result or memory/latency measurement is implied.",
        ],
    }
