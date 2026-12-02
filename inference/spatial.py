#!/usr/bin/env python3
"""Run bounded CPU inference from explicit trusted local raw-FP32 contracts.

Example (all hashes must come from the caller's reviewed records)::

    PYTHONPATH=src python inference/spatial.py --checkpoint model.ckpt \
      --checkpoint-hash BODY_SHA --config run.json --config-hash CONFIG_SHA \
      --training-manifest train.json --training-manifest-hash TRAIN_SHA \
      --protocol-hash SPEC_SHA --input-manifest test.json \
      --input-manifest-hash TEST_SHA --input-root data --sample-id test-1 \
      --scale 2 --layout CHW --color-profile linear_srgb_d65_sdr_v1 \
      --exposure 1 --tile-size 16 16 --output-dir inference-result

Input paths are supplied by validated SampleRecord-v1 metadata. Output is raw
unclipped little-endian C-order FP32 plus a JSON identity/geometry record. There
is no PNG decoding, color conversion, resize, clipping or display encoding.
"""

from __future__ import annotations

import argparse
import json
import sys

from repixel.inference.spatial import (
    canonical_json_hash,
    load_json_document,
    load_raw_input,
    load_spatial_checkpoint,
    write_prediction,
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "checkpoint",
        "checkpoint-hash",
        "config",
        "config-hash",
        "training-manifest",
        "training-manifest-hash",
        "protocol-hash",
        "input-manifest",
        "input-manifest-hash",
        "input-root",
        "sample-id",
        "color-profile",
        "output-dir",
    ):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--scale", required=True, type=int)
    parser.add_argument("--layout", required=True, choices=("CHW",))
    parser.add_argument("--exposure", required=True, type=float)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--tile-size", type=int, nargs=2, metavar=("HEIGHT", "WIDTH"))
    args = parser.parse_args(argv)
    try:
        config = load_json_document(args.config)
        if canonical_json_hash(config) != args.config_hash:
            raise ValueError("trusted config-hash differs from the supplied configuration")
        training = load_json_document(args.training_manifest)
        if canonical_json_hash(training) != args.training_manifest_hash:
            raise ValueError(
                "trusted training-manifest-hash differs from supplied training manifest"
            )
        inputs = load_json_document(args.input_manifest)
        predictor = load_spatial_checkpoint(
            args.checkpoint,
            expected_config=config,
            expected_manifest=training,
            expected_protocol_hash=args.protocol_hash,
            expected_checkpoint_hash=args.checkpoint_hash,
            device=args.device,
        )
        rgb = load_raw_input(
            args.input_root,
            inputs,
            expected_manifest_hash=args.input_manifest_hash,
            sample_id=args.sample_id,
            scale=args.scale,
        )
        prediction, record = predictor.predict(
            rgb,
            layout=args.layout,
            scale=args.scale,
            color_profile=args.color_profile,
            exposure=args.exposure,
            input_manifest=inputs,
            expected_input_manifest_hash=args.input_manifest_hash,
            sample_ids=[args.sample_id],
            tile_size=None if args.tile_size is None else tuple(args.tile_size),
        )
        paths = write_prediction(args.output_dir, prediction, record)
    except (ValueError, TypeError, OSError, ImportError) as error:
        print(
            json.dumps(
                {"status": "failed", "error_type": type(error).__name__, "error": str(error)}
            ),
            file=sys.stderr,
        )
        return 2
    print(
        json.dumps(
            {
                "status": "completed",
                **paths,
                "checkpoint_body_sha256": args.checkpoint_hash,
                "output_raw_sha256": record["output"]["raw_sha256"],
                "fallback": None,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
