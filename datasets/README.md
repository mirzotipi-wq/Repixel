# Dataset acquisition and provenance

RePixel currently accepts **original local synthetic fixtures**. No external
dataset, image, model weight, or training corpus is included or downloaded.
External acquisition remains unavailable under the accepted A019 contract.

`repixel.data.acquisition.validate_acquisition(record)` validates metadata and
returns a normalized copy without opening files or network connections.
`acquire(record, destination, opt_in=True)` checks and copies a local original
fixture to a new destination file; its parent directory must already exist.
Omitting `opt_in=True` refuses acquisition before filesystem access. Existing
destination files are never overwritten, and a failed copy leaves no output.

## Required manifest fields

| Field | Contract |
| --- | --- |
| `artifact_id` | Safe single filename identifier, at most 128 characters |
| `source_uri` | Absolute `file:///...` URI; HTTPS provenance can be validated but acquisition is blocked |
| `license_id` | Nonempty applicable license identifier, independently reviewed before use |
| `attribution` | Original generator/author attribution; this field does not itself prove authorship |
| `sha256` | Exact SHA-256 of the source artifact bytes, 64 hexadecimal characters |
| `byte_size` | Exact integer length, from zero through 64 MiB |
| `split_id` | Named split identity; cross-record leakage validation belongs to A022 |
| `allowed_use_decision` | `approved_original_synthetic` or `blocked`; only the former permits local acquisition |
| `archive_format` | Optional `none`, `zip`, or uncompressed `tar` |

Original fixture manifests must also retain generator/version, seed, parameters
and a declaration that no external textures, photos, screenshots, meshes or
weights are embedded. Dataset schema and split validation are separate from the
byte-level acquisition interface. Do not interpret metadata validation as legal
review or as authorization to acquire external assets.

## Archive and integrity handling

Copies stream in bounded chunks and require an exact size and checksum match.
Regular source files are required; final-component symlinks and special files
are rejected. Publication uses an atomic no-clobber hard link from a temporary
file in the destination directory. Destination and source directories remain
trusted local paths; this helper is not a filesystem sandbox.

Declared ZIP and uncompressed TAR archives are validated but **never extracted**.
Traversal, absolute/Windows paths, duplicate normalized names, links, devices,
encrypted ZIP members and malformed archives are rejected. Limits are 4,096
members and 256 MiB total expanded member bytes. Member contents are read to
detect truncation and ZIP CRC errors. Compressed TAR is unsupported, keeping
metadata parsing bounded by the 64 MiB artifact limit. A future extractor or
external downloader needs separate implementation and acceptance.

Run the original-fixture checks with:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_data_acquisition.py' -v
```

These checks do not download data, train a model, measure reconstruction quality,
or establish external dataset/weight provenance.
