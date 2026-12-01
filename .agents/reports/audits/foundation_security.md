# A008 foundation security and license review

Date: 2026-12-01. Independent worker: A008. Inspected base:
`f3fc238032a4d43f517e2802c9fbea048b35488b`, in isolated branch `work/a008`.
The base state records seven accepted assignments and open ADV-005/ADV-006.
No prior wave handoff exists at that base. The durable predecessor supplied by
the coordinator was `b66032141ed5a821d178679fa24cd2aad06cb1fa` on
`work/repixel-campaign`; this worker does not claim a remote or main-branch update.

## Outcome

The bounded review is complete within A008's file scope. It adds a concrete
[security policy](../../../SECURITY.md), a
[third-party acquisition policy](../../../third_party/README.md), a
[22-package license inventory](../../../third_party/licenses.json), six offline
security regressions, and the actual [advisory JSON](dependency-audit.json).
There is no whole-product security certification or maturity promotion.

The completed online advisory scan returned 22 exact declared packages, no
skipped rows, and no known advisories from the selected public service on this
date. An earlier scan returned success while omitting seven packages. That
coverage failure is preserved below and was promptly assigned for CI correction.
The review found no additional critical defect within the inspected scope.
Known core review/acceptance defects and the pending execution adapter still
require A010's independent assessment after integration.

## Findings and dispositions

| ID | Severity and boundary | Evidence / reproduction | Disposition |
| --- | --- | --- | --- |
| SEC-001 | Medium, advisory assurance | The base dependency workflow passes `dev.txt` with `--disable-pip --no-deps`; the actual 2.10.1 run did not include its nested base/build profiles. Exit 0 concealed seven missing audit rows. | A008 reran with explicit profiles and saved the complete raw result; the new snapshot test requires exact coverage. Coordinator assigned workflow and completeness-gate fixes to A006. At this audited base the workflow remains incomplete; integrated closure belongs to A010. |
| ADV-005 | High, gate integrity | Core `orchestrator.identity()` recognizes uppercase `A` only; `accepted()` accepts lowercase numeric aliases of the author as another reviewer. The A005 audit provides the exact reproduction. | Open at this base; A009 owns correction. No A009 source was modified or presumed fixed. |
| ADV-006 | Conditional acceptance boundary | Core `ready()` forwards supplied state to structural scheduling without full completed-report acceptance filtering. A reportless prerequisite can look structurally approved. | Open at this base; A009 owns the adapter correction. This is not a demonstrated separate normal CLI import bypass. |
| SEC-002 | Low, license metadata accuracy | Pillow 13.0.0's official and installed metadata declare `MIT-CMU`; the base requirements README still says HPND. | The new inventory uses MIT-CMU. A006 owns the documentation correction; final integration must retain the release-specific label. |
| Existing execution-policy integration | Documented limitation, potentially consequential outside trusted execution | The inspected core CLI does not execute commands, persist command-budget coupling, or stop external workers; the dispatcher and budget helper are separate. | A009 is implementing run-local policy/budget/cancellation integration. This review neither tests nor accepts that later code. Externally authenticated identity, containment, and provider billing remain separate boundaries. |

The coordinator independently checked A006's follow-up completeness guard against
the saved 22-row result and reported 22 expected/reported/matched with no errors.
A006 also reported rejection of the initial 15-row result. A006 supplied follow-up commit `ac98004e0111f0129fc7e6c4c850f915c6d05a49`.
Those are follow-up communications, not an A008 claim that the correction was
already integrated into this base. No A005 or A009 implementation was changed by A008.

## Inspected boundaries

**Commands, credentials, and output.** `dispatcher.run_command()` accepts an
explicit argument list, uses `shell=False`, closes standard input, caps retained
stdout/stderr, and terminates ordinary process groups. Its result preserves
the real exit code and reports incomplete cleanup. Inspection also confirms
inherited environment/account permissions and unredacted arguments/output.
An explicit shell or Python command remains arbitrary trusted code. A detached
process can escape group cleanup. State/scopes/budgets are not an OS sandbox or
a mechanism for stopping an externally billed service.

New tests run harmless Python children with a three-second dispatcher timeout.
They verify owner-only logs even under a permissive umask, and that a deliberately
inheritable unrelated descriptor is closed in the child. The descriptor points
only to a synthetic fixture, and the child checks descriptor existence rather
than reading private host material. Another test checks new state and lock
files are mode 0600. No real environment or credential values were printed.

A selected-pattern scan of all 113 tracked files at the inspected base found
zero matches for private-key headers and common GitHub, AWS, and provider-token
shapes, with zero skipped files. Only paths/rule names would have been reported
for matches. This was not a general secret scanner, history scan, environment
scan, or proof of absence. Logs, reports, contexts, and imported state can still
contain arbitrary user-supplied sensitive text. SECURITY documents that boundary.

**Paths and serialization.** `state_store.load_json()` uses nonblocking,
no-follow descriptor opens, regular-file checks, a byte ceiling, duplicate-key
rejection, and finite-number parsing. The state store uses retained advisory
lock files and atomic fsynced replacement. `context_builder` uses canonical
root checks and directory-relative no-follow reads with snippet and aggregate
limits. Existing A003/A005 regressions cover traversal, escaping symlinks, FIFOs,
strict parsing, and oversized state. No executable serializer or model loader
exists in current RePixel code. Selected root/state/log paths and ancestor
directories remain trusted; this is not protection against malicious concurrent
filesystem replacement or all kernel I/O stalls. Context content is not
sanitized against embedded instructions or confidential text.

**Proposal-only improvements and cost defaults.** The strategy optimizer's
public actions are inspect/propose; it checks saved proposal content, source
hashes, protected policies, and bounded history. It has no activation API,
network call, provider dispatch, or model-weight write. Zero API/GPU budgets,
manual dispatch, disabled auto-spawning, and independent-review requirements
are present in configuration. They do not make an arbitrary local executable
unable to spend money. Existing in-process budget tests are not evidence of
the later durable adapter's behavior.

**CI permissions and supply chain.** All four checked-in workflows pass the
existing per-job Ubuntu 24.04/timeout/concurrency validator. The new offline
contract additionally checks full 40-character action references, root
`contents: read`, absent job permission overrides, and nonpersistent checkout
credentials. Current action commits were opened in their official repositories:
[checkout](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1),
[setup-python](https://github.com/actions/setup-python/commit/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0),
and [upload-artifact](https://github.com/actions/upload-artifact/commit/cf430e030ddbb5b0abf93d22962f4752f3646cd9).
This verifies the observed references, not the security of their internals.
No privileged PR trigger, recursive dispatch, automatic GPU job, secret
interpolation, or package-registry publication was found in those files.
Host settings, branch protection, permissions outside YAML, action internals,
and hosted run outcomes were not inspected by this worker.

**Native buffers.** Inspection covered `runtime/src/image_buffer.cpp`, the C
header, and both existing native tests. Width/channel/component multiplication,
preceding-row multiplication, final addition, stride/alignment, null arguments,
unsupported formats, and declared capacity are checked. The API never accesses
pixels; valid layout/output pointers and truthful allocation size remain the
caller's responsibility. Neural/Vulkan capability flags remain zero. Existing
tests compiled directly under UBSan passed: 41 C++ contract checks and the C
ABI smoke executable, with no sanitizer output. This does not establish safe
future pixel processing or a GPU runtime.

## Actual advisory execution and initial coverage failure

An isolated `.audit-venv` was created in this worktree and excluded locally from
Git. No shared development environment was mutated. The installation command
used the pinned audit requirements and no package cache:

```bash
python3 -m venv .audit-venv
.audit-venv/bin/python -m pip --isolated install --no-cache-dir \
  --disable-pip-version-check --timeout 12 --retries 1 \
  --index-url https://pypi.org/simple -r requirements/audit.txt
```

Installation exited 0 under a 120-second subprocess watchdog. The installed
tool identified itself as `pip-audit 2.10.1`. Its necessary transitive packages
were resolved at installation; they are not claimed to be a hash-locked or fully
audited tool environment.

The initial scan supplied `dev.txt`, `torch-support.txt`, a generated
`torch==2.15.0` file, and `audit.txt`. It exited 0 in 5.485 seconds and returned
only 15 rows. It omitted NumPy, Pillow, build, packaging, pyproject_hooks,
setuptools, and wheel. This initially successful exit was **not** accepted as
complete dependency coverage. Both raw output and execution details were
preserved in ignored worker scratch before rerunning. The initial output SHA-256
was `ac3165733ba927c4189cff8a3ff71eabff0942acad9c427f5ddc04b31a61b097`.

```bash
.audit-venv/bin/python -m pip_audit --strict --disable-pip --no-deps --timeout 20 --progress-spinner off -r requirements/dev.txt -r requirements/torch-support.txt -r .agents/runs/a008-torch-advisory-version.txt -r requirements/audit.txt --format json --output .agents/reports/audits/dependency-audit.json
```

The final executed command was:

```bash
.audit-venv/bin/python -m pip_audit --strict --disable-pip --no-deps \
  --timeout 20 --progress-spinner off \
  -r requirements/base.txt -r requirements/build.txt -r requirements/dev.txt \
  -r requirements/torch-support.txt \
  -r .agents/runs/a008-torch-advisory-version.txt -r requirements/audit.txt \
  --format json --output .agents/reports/audits/dependency-audit.json
```

It exited 0 in 5.732 seconds under a 150-second outer watchdog. All 22 distinct
name/version pairs were compared to the declared pins; no skipped package or
known advisory appeared. The saved JSON is unmodified tool output. Torch's
`2.15.0+cpu` pin was mapped to the public upstream `2.15.0` advisory identity;
this does not inspect its bundled native binaries. This was an actual public
PyPI advisory query, not a dry run, but it is a point-in-time package-name
advisory check rather than a claim that all software is vulnerability-free.

## License and asset provenance

Official version-specific PyPI JSON metadata was fetched for all 22 pins;
source URLs and SHA-256 values are retained in `third_party/licenses.json`.
Legacy fields were checked against tagged upstream license files where needed.
The official CPU Torch index yielded one CPython 3.12 Linux x86-64 match for
the pin. Its separate metadata download matched the index's advertised
SHA-256 and declared the full compound license expression; the wheel was not
downloaded. The index's wheel digest is recorded as an upstream claim, not a
locally verified wheel hash.

NumPy's upstream metadata and installed Linux metadata include GCC runtime
and libquadmath notices, including GPL with GCC runtime exception and LGPL
terms. The inventory does not flatten those into a bare BSD claim. Pillow's
current MIT-CMU declaration is recorded. Torch's compound expression and
component notice paths are preserved. No data or model weights were downloaded,
and no license compatibility or relicensing conclusion is asserted. The
pre-acquisition policy requires asset-specific source/license/hash records,
explicit dataset splits and leakage controls, review, and bounded loaders;
automated enforcement remains wave-three work.

## Focused checks and reproducibility

Worker host: Linux, Python 3.12.16, GNU g++ 14.2.0 (Debian build). This is not
an assertion that the worker host is the Ubuntu 24.04 CI target. Commands ran
from `/workspace/scratch/6f1f22639403/worktrees/a008`.

```bash
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m pytest -q tests/test_security_contracts.py --tb=short
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -S -m unittest discover -s tests -p test_security_contracts.py -v
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m ruff check tests/test_security_contracts.py
/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -m ruff format --check tests/test_security_contracts.py
```

Pytest: exit 0, **6 tests and 50 subtests passed**, 0.08 seconds. The installed
AnyIO pytest plugin emitted one deprecated `CallSpec2` import warning. The
standard-library-only run also passed all six tests. Ruff lint and formatting
checks passed. These new tests do not make network calls or execute a fresh
advisory scan; they check the saved evidence and existing local boundaries.

The initial CMake UBSan configure attempt exited 127 because `cmake` was not
available on the worker's command PATH. The coordinator's separate development
environment has CMake; no CMake/CTest success is claimed for A008. The bounded fallback
compiled and ran the existing test sources directly:

```bash
g++ -std=c++17 -O1 -g -fsanitize=undefined -fno-sanitize-recover=all \
  -Wall -Wextra -Wpedantic -Werror -I sdk/include \
  '-DREPIXEL_VERSION="0.1.0-a008-audit"' runtime/src/image_buffer.cpp \
  tests/native/test_image_buffer.cpp -o .agents/runs/a008-native-ubsan/buffer-test
.agents/runs/a008-native-ubsan/buffer-test
gcc -std=c11 -O1 -g -fsanitize=undefined -fno-sanitize-recover=all \
  -Wall -Wextra -Wpedantic -Werror -I sdk/include -c tests/native/test_c_api.c \
  -o .agents/runs/a008-native-ubsan/c-api-test.o
g++ -std=c++17 -O1 -g -fsanitize=undefined -fno-sanitize-recover=all \
  -Wall -Wextra -Wpedantic -Werror -I sdk/include \
  '-DREPIXEL_VERSION="0.1.0-a008-audit"' runtime/src/image_buffer.cpp \
  .agents/runs/a008-native-ubsan/c-api-test.o -o .agents/runs/a008-native-ubsan/c-api-test
.agents/runs/a008-native-ubsan/c-api-test
```

Each command had a 40-second outer timeout. All five exited 0; the C++ test
printed `41 contract checks; 0 failures`. Native tests were not modified.
No benchmark, training run, metered provider call, or GPU experiment was run.

Fixtures are fresh owned children of `.agents/runs/security-fixtures`; cleanup
only removes those allocated temporary directories. Other audit intermediates
remain in ignored `.agents/runs` and are not required for the committed result.
The exact report fields, rendered Markdown, repository gates, and Git scope are
checked separately before commit. Final A010 must review the merged A009/A006
changes and rerun integration gates; unresolved findings must not disappear
through acceptance of this bounded audit alone.

Final repository validation passed with zero errors. The report has exactly 30
fields, list-typed evidence, and exact renderer equality; new document links
resolve. Git scope validation passed all eight changed paths. Its first
invocation used `008` and was rejected as an unknown assignment; the corrected
`A008` invocation passed. This input error did not modify campaign state.
