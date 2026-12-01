"""Optional CPU PyTorch adaptation of manifested, dependency-injected arrays.

Importing this module does not import Torch. ``PairDataset`` and
``collate_samples`` require the optional ``repixel[train]`` dependency and fail
explicitly when it is unavailable. NumPy augmentation remains independently
usable. This module never opens a path or downloads data: ``load_array(ref)``
must enforce its own root containment and returns the exact canonical ndarray.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import importlib
import operator
import random

import numpy as np

from .augmentation import ARRAY_FIELDS, transform_sample
from .manifests import content_digest, validate_manifest


def _require_torch():
    try:
        return importlib.import_module("torch")
    except ImportError as exc:
        raise ImportError(
            "PyTorch is unavailable; install the optional repixel[train] dependency"
        ) from exc


class PairDataset:
    """Map-style dataset returning unbatched CPU tensors plus one metadata record.

    ``records`` is an iterable of SampleRecord-v1 dicts (array references, not
    loaded arrays). All supplied splits are validated together before loading;
    pass the combined manifest first to establish global split disjointness.
    ``load_array`` receives an independent reference dict and must return a
    canonical C-contiguous NumPy array with its declared dtype, shape and digest.
    Each access verifies all buffers before any transform. Source refs are kept
    under ``metadata['storage_refs']``; they describe the untransformed arrays.

    ``transform`` is None, a transform_spec mapping, or a callable taking a
    loaded {arrays, metadata} sample and returning a loaded sample (for example
    ``transform_sample(sample, spec)``). Callbacks
    are spatial-only; temporal data require one fixed spec for the whole dataset
    so a worker cannot choose inconsistent current/previous frame transforms.
    Use ``seed_worker`` and a seeded Torch Generator with DataLoader to reproduce
    random spatial spec choices. Epoch/cursor state remains the caller's job.
    """

    def __init__(self, records, *, load_array, transform=None):
        _require_torch()
        if not callable(load_array):
            raise TypeError("load_array must be callable")
        if transform is not None and not isinstance(transform, Mapping) and not callable(transform):
            raise TypeError("transform must be a spec mapping, callable or None")
        if isinstance(records, Mapping):
            raise TypeError("records must be the manifest records iterable, not its envelope")
        document = {"schema_version": 1, "records": deepcopy(list(records))}
        validate_manifest(document)
        self._records = tuple(document["records"])
        self._load_array = load_array
        self._transform = deepcopy(dict(transform)) if isinstance(transform, Mapping) else transform
        if callable(transform) and any("sequence_id" in record for record in self._records):
            raise ValueError(
                "temporal samples require one fixed transform spec across their sequence"
            )

    def __len__(self):
        return len(self._records)

    def __getitem__(self, index):
        if isinstance(index, (bool, np.bool_)):
            raise TypeError("dataset index must be an integer, not bool")
        index = operator.index(index)
        record = deepcopy(self._records[index])
        arrays = {}
        refs = {}
        for key in ARRAY_FIELDS:
            if key not in record:
                continue
            ref = record.pop(key)
            refs[key] = deepcopy(ref)
            try:
                array = self._load_array(deepcopy(ref))
            except Exception as exc:
                raise ValueError(f"sample {record['sample_id']} could not load {key}") from exc
            if type(array) is not np.ndarray:
                raise ValueError(f"{key} loader must return a NumPy ndarray")
            if array.dtype.str != ref["dtype"] or list(array.shape) != ref["shape"]:
                raise ValueError(f"{key} dtype/shape mismatch; no implicit cast or resize")
            if not array.flags.c_contiguous:
                raise ValueError(f"{key} storage must be C-contiguous")
            actual = content_digest(array.tobytes(order="C"), dtype=ref["dtype"], shape=array.shape)
            if actual != ref["sha256"]:
                raise ValueError(f"{key} content hash mismatch")
            arrays[key] = array
        record["storage_refs"] = refs
        sample = {**arrays, "metadata": record}
        # Validate/copy before invoking caller randomness. A returned sample may
        # change pixels but must preserve the checked source provenance.
        sample = transform_sample(sample, None)
        if callable(self._transform):
            selected = self._transform(deepcopy(sample))
            if not isinstance(selected, Mapping) or not {"lr", "hr", "metadata"} <= selected.keys():
                raise ValueError(
                    "a transform callback must return a loaded sample with lr, hr and metadata"
                )
            source_fields = (
                "sample_id",
                "source_id",
                "split",
                "scale",
                "protocol_id",
                "color_profile",
                "exposure",
                "seed",
                "generator",
                "provenance",
                "degradation",
                "lineage",
                "storage_refs",
            )
            if not isinstance(selected["metadata"], Mapping) or any(
                selected["metadata"].get(key) != sample["metadata"].get(key)
                for key in source_fields
            ):
                raise ValueError(
                    "a transform callback must preserve source metadata and storage_refs"
                )
            sample = transform_sample(selected, None)
        else:
            sample = transform_sample(sample, self._transform)
        torch = _require_torch()
        return {
            key: torch.from_numpy(value) if key != "metadata" else value
            for key, value in sample.items()
        }


def collate_samples(samples):
    """Stack equal CHW CPU samples into NCHW without casts, resize or metadata merging."""
    torch = _require_torch()
    samples = list(samples)
    if not samples:
        raise ValueError("cannot collate an empty batch")
    signature = None
    array_keys = None
    metadata = []
    for sample in samples:
        if not isinstance(sample, Mapping) or not isinstance(sample.get("metadata"), Mapping):
            raise ValueError("each sample requires arrays and a metadata mapping")
        meta = sample["metadata"]
        keys = set(sample) - {"metadata"}
        if not {"lr", "hr"} <= keys or keys - set(ARRAY_FIELDS):
            raise ValueError("unexpected or missing sample array fields")
        if array_keys is None:
            array_keys = keys
        if keys != array_keys:
            raise ValueError("batch members must have the same spatial/temporal fields")
        tensors = {}
        for key in keys:
            value = sample[key]
            if not isinstance(value, torch.Tensor) or value.device.type != "cpu":
                raise ValueError(f"{key} must be a CPU tensor")
            if value.requires_grad:
                raise ValueError("dataset tensors must not require gradients")
            tensors[key] = value.numpy()
        # Numerical validation also catches manually composed corrupt samples.
        transform_sample({**tensors, "metadata": meta}, None)
        current = (
            meta["scale"],
            meta["color_profile"],
            meta["protocol_id"],
            meta["exposure"],
            tuple((key, tuple(sample[key].shape), sample[key].dtype) for key in sorted(keys)),
        )
        if signature is not None and current != signature:
            raise ValueError("batch dimensions, scale, color/profile and protocol must match")
        signature = current
        metadata.append(deepcopy(dict(meta)))
    return {
        **{
            key: torch.stack([sample[key] for sample in samples], dim=0)
            for key in sorted(array_keys)
        },
        "metadata": metadata,
    }


def seed_worker(worker_id):
    """Seed Python and NumPy from DataLoader's already assigned Torch worker seed.

    Pass as ``worker_init_fn=seed_worker`` with an explicitly seeded Generator.
    Torch sets a distinct full seed per worker before this callback; modulo
    2**32 makes that seed valid for NumPy's legacy random API as well.
    """
    if isinstance(worker_id, bool) or not isinstance(worker_id, int) or worker_id < 0:
        raise ValueError("worker_id must be a nonnegative integer")
    torch = _require_torch()
    seed = torch.initial_seed() % (2**32)
    random.seed(seed)
    np.random.seed(seed)
