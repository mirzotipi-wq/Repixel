# Dependency profiles

Ubuntu 24.04 and Python 3.12 are the CI targets. The standard-library orchestration
suite needs no installation. `base.txt` supplies NumPy/Pillow for image references;
`dev.txt` includes that profile and exact Python 3.12/Linux test, lint, and build
dependencies. `build.txt` can be installed alone for wheel/source packaging.
These files pin versions, including their normal transitive dependencies. They
are not hash-verified artifact locks, and they do not pin Ubuntu package archives.
Supported library ranges remain in `pyproject.toml` for downstream consumers.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements/dev.txt
.venv/bin/python -m pip install --no-build-isolation --no-deps -e .
.venv/bin/python -m pytest -q
```

Install optional PyTorch separately, using its official CPU index:

```sh
.venv/bin/python -m pip install -r requirements/dev.txt -r requirements/torch-support.txt
.venv/bin/python -m pip install --no-deps -r requirements/torch-cpu.txt
.venv/bin/python -m pip check
```

`torch==2.15.0+cpu` explicitly chooses a CPU wheel. Its CPython 3.12 Linux x86-64
wheel was checked in the [official CPU index](https://download.pytorch.org/whl/cpu/torch/)
on 2026-12-01. This does not install a dataset or pretrained weights. The CPU CI
job checks that CUDA is not built into the installed wheel before running tests.
Version upgrades must rerun the relevant test suite and refresh observed
environment evidence; a requirements file is not evidence that installation or
execution succeeded.

The manual dependency-audit workflow uses [PyPA pip-audit](https://github.com/pypa/pip-audit)
2.10.1 to query public advisories for the development profile, optional CPU
dependencies, and the directly pinned audit tool. Its own unpinned transitive
dependencies are outside this explicit-pin audit and are resolved at audit time;
the advisory database also changes over time. The workflow passes `base.txt` and
`build.txt` explicitly because pip-audit 2.10.1 with `--disable-pip --no-deps` did
not expand their nested `-r` references during the local A008 review.

`scripts/check_dependency_audit.py` separately expands requirement includes,
normalizes package names, and requires an exact-version result for every pin
(currently 22 unique packages). Missing, skipped, errored, duplicate, unexpected,
wrong-version, malformed, or vulnerable results fail the gate. Both the raw
audit JSON and its coverage result are preserved. This prevents a partial scan
from being accepted solely because pip-audit exits successfully.

The audit maps Torch's `+cpu` build identifier to the same upstream
release version because PyPI's advisory API does not publish that CPU index
artifact; the generated mapping is retained with the audit. This checks known
upstream package advisories, not the contents of bundled native libraries.
Auditing is not proof that all dependencies are vulnerability-free.

Package source/license references (no model or dataset licenses are implied):

| Package family | Upstream | License family |
| --- | --- | --- |
| NumPy | [numpy/numpy](https://github.com/numpy/numpy) | BSD-3-Clause |
| Pillow | [python-pillow/Pillow](https://github.com/python-pillow/Pillow) | [MIT-CMU](https://pypi.org/project/pillow/13.0.0/) |
| PyTorch | [pytorch/pytorch](https://github.com/pytorch/pytorch) | BSD-3-Clause; bundled notices apply |
| pytest | [pytest-dev/pytest](https://github.com/pytest-dev/pytest) | MIT |
| Ruff | [astral-sh/ruff](https://github.com/astral-sh/ruff) | MIT |
| Build tools | [PyPA](https://github.com/pypa) | MIT/BSD/Apache-2.0 by package |

No optional ONNX package is installed by the initial CI. Export support must add
its own tested pins when an implementation exists. No Vulkan driver, GPU runner,
large training run, or external model download is configured.
