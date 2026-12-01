"""Rebuild the tiny, original A022 manifest-validation fixture; no downloads.

Run from the repository root with ``PYTHONPATH=src python
datasets/manifests/build_original_fixture.py``. All six arrays are raw canonical
little-endian float32 CHW data, totalling 648 bytes. These constant-color samples
exercise provenance and checksums only; they are not a training dataset.
"""

import hashlib
import json
from pathlib import Path
import struct

from repixel.data.manifests import content_digest, validate_manifest


def build():
    directory = Path(__file__).resolve().parent
    code_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    sources = {
        "schema_version": 1,
        "origin": "original_generated",
        "license": "Apache-2.0",
        "attribution": "RePixel original synthetic author; A022 /root/a022",
        "no_external_assets": True,
        "generator": {
            "formula_id": "constant_rgb_by_split_v1",
            "version": "1",
            "code_sha256": code_hash,
        },
        "sources": [
            {
                "source_id": f"a022-original-{split}",
                "split": split,
                "seed": i,
                "parameters": {"rgb": [0.125 * (i + 1), 0.25, 0.5]},
            }
            for i, split in enumerate(("train", "validation", "test"))
        ],
    }
    source_bytes = (json.dumps(sources, indent=2, sort_keys=True) + "\n").encode("utf-8")
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    (directory / "original_synthetic_v1.source.json").write_bytes(source_bytes)
    records = []
    for i, source in enumerate(sources["sources"]):
        scale = 4 if source["split"] == "test" else 2
        refs = {}
        for role, height, width in (("lr", 1, 2), ("hr", scale, 2 * scale)):
            values = [value for value in source["parameters"]["rgb"] for _ in range(height * width)]
            payload = struct.pack("<" + "f" * len(values), *values)
            path = f"fixtures/{source['split']}-{role}.f32"
            (directory / path).parent.mkdir(exist_ok=True)
            (directory / path).write_bytes(payload)
            refs[role] = {
                "path": path,
                "dtype": "<f4",
                "shape": [3, height, width],
                "sha256": content_digest(payload, dtype="<f4", shape=(3, height, width)),
            }
        records.append(
            {
                "schema_version": 1,
                "sample_id": f"a022-{source['split']}-identity",
                "source_id": source["source_id"],
                "split": source["split"],
                "scale": scale,
                "protocol_id": "ReplicateResidual-SDR-v1",
                **refs,
                "color_profile": "linear_srgb_d65_sdr_v1",
                "exposure": 1.0,
                "seed": i,
                "generator": {**sources["generator"], "parameters": source["parameters"]},
                "provenance": {
                    key: sources[key]
                    for key in ("origin", "license", "attribution", "no_external_assets")
                }
                | {"source_manifest_sha256": source_hash},
                "degradation": {
                    "method": "exact_box_mean_v1",
                    "scale": scale,
                    "original_hr_size": [scale, 2 * scale],
                    "retained_hr_size": [scale, 2 * scale],
                    "crop_origin": [0, 0],
                    "discarded_bottom": 0,
                    "discarded_right": 0,
                },
                "lineage": {"parent_ids": [], "augmentation": {"type": "identity"}},
            }
        )
    manifest = {"schema_version": 1, "schema_id": "SampleRecord-v1", "records": records}
    validate_manifest(manifest)
    (directory / "original_synthetic_v1.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    build()
