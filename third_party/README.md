# Third-party dependencies, data, and model provenance

RePixel's original code is Apache-2.0 under the repository [LICENSE](../LICENSE).
Third-party material keeps its own terms. This directory records provenance;
it does not relicense dependencies or assert that a dependency's license covers
images, datasets, model architectures, or pretrained weights.

## Current declared dependency inventory

[licenses.json](licenses.json) inventories all **22 exact package declarations**
in the six `requirements/*.txt` profiles at the recorded base. It includes
official version-specific metadata URLs and SHA-256 digests, upstream project
links, and release-tag license evidence where legacy metadata is ambiguous.
For optional Torch, it also records the exact CPython 3.12 Linux x86-64 CPU
wheel's metadata and confirms that metadata's digest against the official CPU
index. The CPU wheel itself was not downloaded for this review.

| Profile | Exact versions reviewed | License declarations or core licenses |
| --- | --- | --- |
| Lightweight references | NumPy 2.3.5; Pillow 13.0.0 | NumPy core BSD-3-Clause, with additional bundled notices; Pillow MIT-CMU |
| Python build | build 1.6.1; packaging 26.4; pyproject_hooks 1.3.3; setuptools 84.2.1; wheel 0.48.0 | MIT, except packaging: Apache-2.0 OR BSD-2-Clause |
| Development | iniconfig 2.3.1; pluggy 1.7.0; Pygments 2.21.0; pytest 9.2.0; Ruff 0.17.6 | MIT, except Pygments: BSD-2-Clause |
| Optional CPU support | filelock 4.2.4; fsspec 2026.9.0; Jinja2 3.1.6; MarkupSafe 3.0.3; mpmath 1.3.0; NetworkX 3.7; SymPy 1.14.0; typing_extensions 4.16.0 | filelock MIT; typing_extensions PSF-2.0; the other listed core licenses BSD-3-Clause; component notices still apply |
| Optional CPU framework | Torch 2.15.0+cpu | Full expression in the manifest: Apache, LLVM exception, BSD, BSL, ISC, MIT, and Zlib terms; the core BSD label alone is insufficient |
| Manual advisory tool | pip-audit 2.10.1 | Apache-2.0 |

The individual metadata and license URLs in the manifest are the evidence for
this table. Pillow 13.0.0 declares **MIT-CMU** in both upstream release metadata
and the observed installed distribution. The older HPND family label in the
requirements documentation at the audited base should not be used as the
release-specific identifier.

NumPy's release metadata and the observed installed Linux 2.3.5 distribution
also contain notices for OpenBLAS, LAPACK, GCC runtime libraries, and
libquadmath. In particular, the runtime notices include
`GPL-3.0-or-later WITH GCC-exception-3.1` and `LGPL-2.1-or-later`. Those terms
must be considered for the actual distributed artifact. A top-level BSD or
Apache label does not remove them. The Torch CPU metadata likewise includes
many component license files. Preserve all applicable notices, exceptions, and
source or source-offer requirements before redistributing bundled artifacts.

This is an inventory of the declared Python versions, not a complete binary
SBOM, a legal approval, or a reproducible artifact lock. It excludes audit-tool
transitive dependencies resolved at installation, operating-system/compiler
packages, action internals, and consumer versions selected by broad package
ranges. Optional ONNX export extras are not implemented or pinned by the
foundation and require their own version, compatibility, advisory, and license
review before use. Refresh the manifest and its tests whenever exact pins change.

## Advisory evidence

The [raw advisory result](../.agents/reports/audits/dependency-audit.json) records
the actual pip-audit output for all 22 declarations, mapping the `+cpu` Torch
build identifier to upstream `2.15.0` only for advisory lookup. The
[security review](../.agents/reports/audits/foundation_security.md) records the
date, command, successful exit, and coverage check, including the initially
incomplete nested-requirements run. A successful tool exit is insufficient if
the returned package set does not match the declared pins.

Advisory coverage and licensing are separate questions. Empty vulnerability
lists do not establish artifact integrity, safe bundled binaries, permission to
redistribute, or freedom from unknown vulnerabilities. This inventory's metadata
hashes identify inspected source bytes. They do not turn requirements into
`--require-hashes` installation locks. The CPU wheel hash in the manifest was
read from the official index and was not verified against downloaded wheel bytes.

## Before acquiring a dataset or pretrained weights

No datasets or pretrained weights were acquired by this assignment, and the
foundation has no accepted data or weight collection. The wave-three data
pipeline must implement the following reviewable manifest before acquisition.
Until that implementation is accepted, use a manually reviewed, versioned
manifest with the same information; do not download first and invent provenance
later.

1. Identify the asset, exact release/revision, original publisher, source URL,
   proposed acquisition route, intended research/training/evaluation use, and
   responsible reviewer. Distinguish an original source from a mirror.
2. Record the applicable data or weight license and its authoritative source,
   terms-of-use version, required attribution/notices, redistribution rules,
   commercial-use restrictions, and any access conditions. Record model code,
   pretrained weights, and underlying training-data terms separately. An absent,
   unclear, or incompatible license blocks acquisition until resolved.
3. Record the expected artifact filename, size bound, and trusted SHA-256 digest
   when the publisher supplies one. After an approved download, compute and
   record the actual digest; preserve the source of the expected digest and
   whether it matched. A self-computed hash establishes identity, not trust or
   permission. Use TLS and approved sources; do not bypass access controls.
4. Specify train/validation/test splits before use, including exact item or
   sequence identifiers, split-generation seed/version, deduplication and
   overlap checks, and rules preventing adjacent frames or near-duplicate
   scenes from leaking across splits. Preserve an untouched held-out test set
   and record every later split change.
5. Record transformations, crop/degradation parameters, derived-asset hashes
   or reproducible generation code, storage and retention rules, and any
   restrictions that remain on derived material or trained outputs. Review
   privacy, consent, personal data, and removal requirements where applicable.
6. Validate archives and formats with bounded, reviewed loaders; reject path
   traversal, escaping symlinks, executable deserialization, unexpected files,
   and excessive expanded/decoded sizes. Record acquisition results and failed
   checks honestly. Approval does not authorize paid APIs or long GPU training.

Synthetic fixtures should state how they were generated and contain no real
credentials or private user data. A public URL, availability through a model
hub, a permissive code license, or a download tool's successful exit does not
substitute for this asset-level review.

## Before vendoring or distributing dependencies

Record the upstream repository, immutable source revision or release artifact,
verified artifact hash, license/notice files, local modifications, and why
vendoring is needed. Retain required notices with the distributed material.
Review the actual wheel, native runtime, and any transitive/bundled libraries;
do not infer the full package's obligations from its top-level identifier.

For a release, produce the complete applicable notice bundle and review any
source distribution or offer requirements. Record the approval and tested
artifact checksums. Neither this manifest nor the existing packaging workflow
constitutes that future release review. See [SECURITY.md](../SECURITY.md) for
the command, credential, and execution boundaries.
