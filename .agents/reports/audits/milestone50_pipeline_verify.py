"""Verify the retained 50-assignment CPU pipeline artifacts without training.

Run from a checkout with the pinned CPU development profile::

    python .agents/reports/audits/milestone50_pipeline_verify.py

The sibling receipt binds every archive member. Extraction uses bounded regular
files under a fresh temporary directory, with no archive-provided links or paths
outside that directory. Verification loads pickle-free states, replays the six
model families, and recomputes image metrics and bilinear/box-mean references.
Hashes identify evidence bytes; they do not authenticate an arbitrary author or
establish representative reconstruction quality. No model is promoted.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib
import importlib.util
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
import tempfile
import time
import zlib

ROOT = Path(__file__).resolve().parents[3]
RECEIPT = Path(__file__).with_name("milestone50_pipeline_receipt.json")
ARCHIVE = Path(__file__).with_name("milestone50_pipeline_artifacts.tar.gz")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def extract_checked(destination, record):
    require(ARCHIVE.stat().st_size <= 8 * 1024 * 1024, "archive size limit exceeded")
    raw = ARCHIVE.read_bytes()
    require(len(raw) == record["bytes"], "archive byte count differs")
    require(hashlib.sha256(raw).hexdigest() == record["sha256"], "archive SHA256 differs")
    expected, seen = record["members"], set()
    require(len(expected) <= 256, "archive member count exceeds bound")
    total = 0
    with tarfile.open(ARCHIVE, "r:gz") as archive:
        for index, member in enumerate(archive):
            require(index < 512, "archive entry count exceeds bound")
            relative = PurePosixPath(member.name)
            require(
                not relative.is_absolute()
                and ".." not in relative.parts
                and bool(relative.parts)
                and relative.parts[0] == "a049",
                "invalid archive member path",
            )
            require(member.isdir() or member.isfile(), "archive links/devices are refused")
            if member.isdir():
                continue
            require(member.name in expected and member.name not in seen, "unexpected member")
            require(0 <= member.size <= 8 * 1024 * 1024, "member size exceeds bound")
            require(member.size == expected[member.name]["bytes"], "member size differs")
            total += member.size
            require(total <= 32 * 1024 * 1024, "uncompressed evidence exceeds bound")
            stream = archive.extractfile(member)
            require(stream is not None, "missing member content")
            with stream:
                content = stream.read(member.size + 1)
            require(len(content) == member.size, "member content length differs")
            require(
                hashlib.sha256(content).hexdigest() == expected[member.name]["sha256"],
                "member content SHA256 differs",
            )
            output = destination.joinpath(*relative.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("xb") as handle:
                handle.write(content)
            seen.add(member.name)
    require(seen == set(expected), "archive omits expected members")
    require(total == record["uncompressed_file_bytes"], "total member byte count differs")
    return destination / "a049"


def verify(data, expected):
    import numpy as np
    import torch

    comparison = load(ROOT / "benchmarks/architecture_comparison.py", "milestone50_comparison")
    oracle = load(ROOT / "tests/test_spatial_end_to_end.py", "milestone50_oracles")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    receipt = json.loads((data / "result.json").read_text())
    digest = expected["a049"]["fresh_receipt"]["canonical_sha256"]
    require(comparison.canonical_hash(receipt) == digest, "fresh receipt identity differs")
    require(receipt["sources"] == comparison.source_bindings(), "runtime source differs")
    artifacts = comparison.verify_artifacts(
        data, expected_receipt_hash=digest, expected_source_bindings=receipt["sources"]
    )
    markdown = (ROOT / "evaluation/architecture_promotion.md").read_text()
    encoded = re.search(
        r"<!-- A049-RECEIPT-BEGIN -->\s*```text\s*(.*?)\s*```", markdown, re.S
    ).group(1)
    old_raw = zlib.decompress(base64.b64decode("".join(encoded.split()), validate=True))
    historical = expected["a049"]["retained_historical_receipt"]
    require(
        hashlib.sha256(old_raw).hexdigest() == historical["raw_sha256"],
        "historical receipt bytes differ",
    )
    old = json.loads(old_raw)
    comparison.validate_receipt(
        old,
        expected_receipt_hash=historical["canonical_sha256"],
        expected_source_bindings=receipt["sources"],
    )
    fields = expected["a049"]["historical_comparison"]["compared_per_trial_fields"]
    exact = 0
    for key in (
        "datasets",
        "sources",
        "plan",
        "plan_sha256",
        "selected_before",
        "selected_after",
        "completed_updates",
    ):
        require(receipt[key] == old[key], f"historical {key} differs")
        exact += 1
    for current, prior in zip(receipt["rows"], old["rows"], strict=True):
        for key in fields:
            require(current[key] == prior[key], f"historical trial {key} differs")
            exact += 1
    arrays, box_pixels = {}, 0
    for scale_text, dataset in receipt["datasets"].items():
        scale = int(scale_text)
        for row in dataset["manifest"]["records"]:
            for kind in ("lr", "hr"):
                desc = row[kind]
                values = np.fromfile(
                    data / dataset["directory"] / desc["path"], dtype=desc["dtype"]
                )
                arrays[(scale, row["sample_id"], kind)] = values.reshape(desc["shape"])
            lr, hr = [arrays[(scale, row["sample_id"], kind)] for kind in ("lr", "hr")]
            for c, y, x in np.ndindex(lr.shape):
                mean = math.fsum(
                    float(hr[c, y * scale + dy, x * scale + dx])
                    for dy in range(scale)
                    for dx in range(scale)
                ) / (scale * scale)
                require(lr[c, y, x] == np.float32(mean), "independent box mean differs")
                box_pixels += 1
    metric_images = state_replays = output_replays = bilinear_outputs = 0
    max_mse = max_ssim = max_bilinear = 0.0
    for row in receipt["rows"]:
        model = None
        if row["family"] != "bilinear":
            model = (
                importlib.import_module(comparison.FAMILIES[row["family"]])
                .build_model(row["config"])
                .eval()
            )
            with np.load(data / row["state_file"], allow_pickle=False) as archive:
                model.load_state_dict(
                    {key: torch.from_numpy(archive[key].copy()) for key in archive.files},
                    strict=True,
                )
            state_replays += 1
        for index, descriptor in enumerate(row["predictions"]):
            prediction = np.fromfile(data / descriptor["path"], dtype=descriptor["dtype"]).reshape(
                descriptor["shape"]
            )
            target = arrays[(row["scale"], descriptor["sample_id"], "hr")]
            lr = arrays[(row["scale"], descriptor["sample_id"], "lr")]
            error = prediction.astype(np.float64) - target.astype(np.float64)
            mse = math.fsum(float(value) ** 2 for value in error.flat) / error.size
            ssim, channels = oracle._independent_ssim(target, prediction)
            observed = row["quality"]["per_image"][index]["metrics"]
            require(
                math.isclose(mse, observed["psnr"]["mse"], rel_tol=1e-13, abs_tol=1e-15),
                "independent MSE differs",
            )
            require(abs(ssim - observed["ssim"]["value"]) <= 2e-12, "independent SSIM differs")
            require(
                np.max(np.abs(np.asarray(channels) - np.asarray(observed["ssim"]["per_channel"])))
                <= 2e-12,
                "independent SSIM channel differs",
            )
            max_mse = max(max_mse, abs(mse - observed["psnr"]["mse"]))
            max_ssim = max(max_ssim, abs(ssim - observed["ssim"]["value"]))
            if model is not None:
                with torch.inference_mode():
                    replay = model(torch.from_numpy(lr).unsqueeze(0)).numpy()[0]
                require(np.array_equal(replay, prediction), "saved model replay differs")
                output_replays += 1
            else:
                independent = np.empty_like(prediction)
                for c, y, x in np.ndindex(prediction.shape):
                    independent[c, y, x] = oracle._scalar_interpolation(
                        lr, row["scale"], "bilinear", c, y, x
                    )
                difference = float(np.max(np.abs(independent - prediction)))
                require(difference <= 2e-7, "independent bilinear differs")
                max_bilinear = max(max_bilinear, difference)
                bilinear_outputs += 1
            metric_images += 1
    require(
        (metric_images, state_replays, output_replays, bilinear_outputs) == (56, 24, 48, 8),
        "verified evidence counts differ",
    )
    return {
        "status": "passed",
        "optimizer_updates_performed": 0,
        "exact_historical_numeric_fields": exact,
        "shared_artifact_verifier": artifacts,
        "independent_scalar_box_mean_pixels": box_pixels,
        "independent_metric_images": metric_images,
        "independent_ssim_channel_values": metric_images * 3,
        "saved_model_state_replays": state_replays,
        "byte_exact_neural_output_replays": output_replays,
        "independent_bilinear_outputs": bilinear_outputs,
        "maximum_mse_absolute_error": max_mse,
        "maximum_ssim_absolute_error": max_ssim,
        "maximum_bilinear_absolute_error": max_bilinear,
        "promotion": comparison.promotion_decision(
            receipt, expected_receipt_hash=digest, expected_source_bindings=receipt["sources"]
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch-parent", type=Path, default=ROOT / "build")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "src"))
    require(RECEIPT.stat().st_size <= 512 * 1024, "evidence receipt too large")
    record = json.loads(RECEIPT.read_text())
    args.scratch_parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="milestone50-", dir=args.scratch_parent) as name:
        data = extract_checked(Path(name), record["archive"])
        result = verify(data, record)
    result["wall_seconds"] = time.perf_counter() - started
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
