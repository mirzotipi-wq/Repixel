# Bounded Linux checks

All jobs use the literal `ubuntu-24.04` runner, read-only repository permissions,
full action commit pins, a maximum 15-minute timeout, and cancellation of
superseded runs. Push and pull-request workflows have source path filters.
Manual-only release and dependency-audit workflows have no automatic trigger.
No workflow starts engineering agents or requests GPU runners.

| Workflow | Purpose | Job bounds |
| --- | --- | --- |
| `python.yml` | Standard-library orchestration; existing repository report/docs validator; lightweight tests, packaging, lint and format; optional CPU neural suite | 5 / 10 / 15 minutes |
| `native.yml` | Ubuntu C/C++ toolchain, CMake/CTest/install, conditional shader compilation and SPIR-V validation | 10 minutes |
| `release.yml` | Manual wheel, source archive and native SDK archive for review; artifact upload only | 15 minutes |
| `dependency-audit.yml` | Manual advisory lookup for pinned development and optional CPU profiles; preserve JSON findings | 10 minutes |

The neural job installs Torch only after finding a real `torch` import in Python
implementation files under `src`, `models`, `training`, or `inference`. Future
optional tests must skip cleanly when Torch is absent in the lightweight job.
The CPU job runs all tests once implementation is present; no synthetic training
or performance result is implied by the workflow name. The shader step runs
only when `.comp`, `.vert`, `.frag`, `.geom`, `.tesc`, or `.tese` sources exist
under `shaders`; successful compilation is not evidence of GPU execution.

The governance gate intentionally fails if required documentation or valid
report/config evidence is missing. Its sole validator is
`scripts/validate_repository.py`; no alternate validator bypasses that gate.

Action provenance checked against the official release pages and linked commits
on 2026-12-01:

| Action release | Immutable commit source |
| --- | --- |
| checkout v7.0.1 | [3d3c42e5aac5ba805825da76410c181273ba90b1](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1) |
| setup-python v7.1.0 | [6d4fd22b20465ccc0f7354476588e8df7c9ca0e0](https://github.com/actions/setup-python/commit/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0) |
| upload-artifact v7.0.2 | [cf430e030ddbb5b0abf93d22962f4752f3646cd9](https://github.com/actions/upload-artifact/commit/cf430e030ddbb5b0abf93d22962f4752f3646cd9) |

Local tests and parsed workflow files do not establish that GitHub-hosted runs,
package installation on Ubuntu, online audits, or artifact uploads succeeded.
Those outcomes must be recorded from the actual workflow run.
