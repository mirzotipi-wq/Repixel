# A006 follow-up: require complete dependency audit coverage

Date: 2026-12-01. Author: independent worker A006, continuing the existing
assignment. Base: `f3fc238032a4d43f517e2802c9fbea048b35488b`. Branch:
`work/a006-audit`. The accepted `.agents/reports/agents/006.json` and `.md`
remain unchanged. This note records a later defect and its correction; it does
not rewrite earlier acceptance evidence.

## Finding and correction

A008 found that pip-audit 2.10.1 with `--disable-pip --no-deps` did not expand
the nested `-r base.txt` and `-r build.txt` references in `requirements/dev.txt`
during the observed local execution. A successful process exit therefore did
not prove coverage of the intended requirements.

A008's first audit explicitly included the audit tool and returned 15 rows with
exit 0. It omitted seven pinned packages: `build`, `numpy`, `packaging`, `pillow`,
`pyproject-hooks`, `setuptools`, and `wheel`. Adding the base/build files
explicitly produced 22 rows. The earlier A006 workflow did not include the audit
tool itself, so its intended profile had 21 packages; this follow-up includes
the directly pinned auditor and requires all 22 current declarations.

The workflow now passes `base.txt`, `build.txt`, `dev.txt`, `torch-support.txt`,
`audit.txt`, and the generated public Torch advisory version as explicit inputs.
After pip-audit succeeds, `scripts/check_dependency_audit.py` independently reads
the original requirement profiles, including nested references. Its standard-
library implementation normalizes package names, maps only Torch's `+cpu`
version suffix to its public advisory version, and requires a corresponding
exact-version JSON result for each pin.

Missing rows, skipped/error rows, duplicate or unexpected names, wrong versions,
missing or malformed vulnerability lists, known vulnerabilities, malformed JSON,
duplicate JSON keys, conflicting pins, include cycles, and unsupported
requirement syntax fail the guard. Raw audit JSON and the coverage result are
both retained as workflow artifacts. An audit process failure still fails the
job; this check does not suppress or replace pip-audit's exit status.

The requirements README also corrects Pillow 13.0.0's license expression from
HPND to **MIT-CMU**. Both the installed distribution metadata and the
[official version-specific PyPI page](https://pypi.org/project/pillow/13.0.0/)
reported MIT-CMU when checked on 2026-12-01.

## Scope and independent review

The coordinator authorized these exact additional paths before integration:

- `scripts/check_dependency_audit.py`
- `tests/test_dependency_audit.py`
- `.agents/reports/audits/A006-dependency-audit-followup.md`

Existing-file changes are confined to `.github/workflows/dependency-audit.yml`
and `requirements/README.md`. No dependency pins, shared virtual environment,
accepted assignment report, campaign state, or unrelated source were changed.
The coordinator inspected the guard and workflow and independently ran the
guard against A008's complete saved audit, observing expected/reported/matched
counts of 22 with no missing entries or errors. Final integrated checks and
publication remain coordinator actions.

## Focused execution evidence

Commands ran from `/workspace/scratch/6f1f22639403/worktrees/a006-audit` using the
existing coordinator virtual environment; no packages were installed.

```bash
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S -m unittest discover -s tests -p test_dependency_audit.py -v
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m ruff check scripts/check_dependency_audit.py tests/test_dependency_audit.py
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m ruff format --check scripts/check_dependency_audit.py tests/test_dependency_audit.py
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S scripts/validate_repository.py workflows
git diff --check
```

The targeted standard-library suite passed **9 tests**. It covers nested-profile
omissions, normalized names, exact versions, explicit skip/error rows, duplicate
and unexpected results, vulnerability findings, malformed output, include
cycles/conflicts, the narrow Torch mapping, and actual CLI success/failure exits
under `python -S`. Ruff lint/format and the existing workflow policy validator
passed. No full campaign, native, training, shader, or benchmark rerun is claimed
for this focused follow-up.

The guard was also run against A008's actual retained artifacts, read-only:

```bash
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S scripts/check_dependency_audit.py /workspace/scratch/6f1f22639403/worktrees/a008/.agents/runs/a008-advisory-incomplete.json -r requirements/dev.txt -r requirements/torch-support.txt -r requirements/torch-cpu.txt -r requirements/audit.txt
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S scripts/check_dependency_audit.py /workspace/scratch/6f1f22639403/worktrees/a008/.agents/reports/audits/dependency-audit.json -r requirements/dev.txt -r requirements/torch-support.txt -r requirements/torch-cpu.txt -r requirements/audit.txt
```

| Saved input | Exit | Expected | Reported | Matched | Result |
| --- | --- | --- | --- | --- | --- |
| A008 incomplete audit | 1 | 22 | 15 | 15 | Rejected; exactly the seven base/build pins listed above were missing |
| A008 complete audit | 0 | 22 | 22 | 22 | Accepted; no missing rows or errors |

SHA-256 of the exact inputs checked:

- Incomplete: `ac3165733ba927c4189cff8a3ff71eabff0942acad9c427f5ddc04b31a61b097`
- Complete: `42b5b5095403c0a71aad381c72c132348c042e5fcb4fc0a52e8c95643a8faf60`

These are checks of A008's saved online-audit results. A006 did not independently
repeat the network advisory query or run the corrected GitHub workflow. The
fixtures containing synthetic vulnerability identifiers are explicitly unit
test data, not real advisory findings.

## Limits and handoff

Coverage is defined by the explicit exact requirement declarations and their
recursive includes. The audit tool's unpinned transitive dependencies, bundled
native libraries, repository source security, undisclosed vulnerabilities, and
platform-specific artifacts remain outside this check. Requirement syntax is a
deliberately narrow repository subset, not a general implementation of pip's
requirements grammar; unsupported changes require an explicit implementation
and review rather than silently disappearing from coverage.

Integrate this follow-up commit, retain A008's raw audit evidence, and run the
manual dependency-audit workflow when authorized. Its acceptance must include
both a successful advisory process and successful completeness verification.
The complete 22-row saved result establishes the guard's behavior at this
revision and observation time, not a permanent security-clean status.
