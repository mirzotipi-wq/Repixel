# Security policy and operating boundary

RePixel is an early Linux research repository, not an isolation service. The
current foundation coordinates trusted local work, stores campaign evidence,
and validates native image-buffer layouts. It does not supply a trained model,
an external model-provider adapter, a checkpoint loader, or a GPU inference
runtime. Ubuntu 24.04 and Python 3.12 are the CI targets. No supported production
release or security response-time guarantee is established.

The [foundation security review](.agents/reports/audits/foundation_security.md)
names the exact inspected commit, performed checks, and unresolved findings.
An accepted worker report does not close findings against later integration;
the coordinator and final independent reviewer must verify the resulting code.

## Trusted local execution

Only run reviewed repository code and reviewed argument lists under an account
whose files and credentials may be accessed by that code. Use a dedicated work
account or a disposable, externally restricted execution environment when the
code is not trusted. Selecting a worktree, a file scope, or a working directory
does not restrict an executed program's filesystem or network access.

| Boundary | Current control | Remaining responsibility |
| --- | --- | --- |
| Local command arguments | `dispatcher.run_command` requires a list and uses `shell=False` | A caller can explicitly invoke a shell, Python, or any other executable; review the executable and its arguments |
| Credentials and environment | Subprocess standard input is closed; unrelated descriptors are closed by `Popen` | The child inherits the launcher's environment and account permissions; remove unnecessary credentials before launching the orchestrator |
| Runtime and output | A deadline, bounded output retention, and process-group termination apply to dispatched commands | A deliberately detached process can escape the group; there is no cgroup, container, network policy, or provider billing enforcement here |
| Work ownership | Registry scopes, scheduling conflicts, isolated worktrees, and the Git diff scope gate | These are review and coordination controls, not protection against a malicious worker or concurrent filesystem writer |
| Evidence and reviews | Reports, content digests, independent-review fields, and wave gates | Names are attestations, not authenticated identities; verify evidence and the actual reviewer separately |
| Policy changes | Improvement tooling writes proposals and provenance; it has no activation API | Adopt a policy only through a distinct review, applicable passing checks, and a version-controlled change with rollback information |

Stop active local work through the documented command/cancellation interface
available at the reviewed revision. Pause and termination state alone must not
be assumed to stop externally launched workers. If an external worker or a
detached process was launched, its owning operator must also stop it through
the actual execution environment. Verify the stop and preserve actual usage;
do not erase reservations or mark interrupted work completed to resume a run.

The committed resource policy defaults to zero paid API cost, zero GPU time,
and zero GPU cost. Automatic spawning and automatic expensive work are disabled.
These defaults express the allowed workflow; the foundation is not a hostile
program spending firewall. No API spending or long GPU run is permitted without
the user's authorization, recorded limits, and an independently reviewed
execution path. A CPU smoke test establishes plumbing, not trained quality.

## Secrets, logs, and published evidence

Never place access tokens, passwords, private keys, credential-bearing URLs,
private user data, or proprietary samples in arguments, reports, prompts,
contexts, committed state, screenshots, or published logs. Keep credential
files outside the repository and outside selected context sources. Git ignore
rules and filename exclusions are not secret detection.

Dispatcher output logs are created as owner-only regular files, but their
contents are the child's unredacted stdout/stderr. The result also returns the
argument list, working directory, and retained output. Output truncation is a
size limit; it does not sanitize secrets. Review and redact evidence before
copying it into reports or uploading an artifact. A report is embedded in
authoritative state and may later be carried into a handoff, so sanitizing a
separate log after import is insufficient.

Use synthetic markers when testing credential handling. Do not enumerate or
print the real process environment. Do not add secrets to test fixtures merely
to prove that a scanner finds them. A narrow pattern scan with no matches is
not a guarantee that a repository, its history, or its artifacts contain no
secrets. If a credential is exposed, stop its use, revoke or rotate it through
its owner, identify copies and publication scope without reposting the value,
and coordinate cleanup while preserving nonsensitive incident evidence.

## Files, serialization, and untrusted content

Campaign JSON inputs must be bounded regular files. The current shared JSON
loader rejects duplicate keys, nonfinite numbers, final-component symlinks,
and nonregular files, including FIFOs. Campaign snapshots are limited to
32 MiB; smaller report and context limits apply at their callers. Writes use
an advisory lock and atomic replacement. Do not delete a live lock file to
recover a campaign; investigate its owner and use the supported recovery path.

Context reads are confined to the chosen repository root and enforce per-file
and aggregate limits. Directory-descriptor reads reject an escaping symlink.
Internal aliases that resolve to repository files can be included. Context
assembly does not remove embedded instructions or confidential content: treat
source text and imported evidence as data, and select sources deliberately.
Recorded hashes establish which bytes were reviewed, not the truth of their
claims or the identity of their author.

The caller chooses the state directory, report input, command working
directory, and optional log directory. State storage is not generally confined
to the repository; its ancestor directories must be trusted. The proposal
tools' path checks also assume a trusted worktree without hostile concurrent
path replacement. Byte limits are not universal filesystem I/O deadlines or
JSON nesting limits. These interfaces are local tools, not public upload APIs.

No current RePixel implementation loads model checkpoints or image datasets.
Before adding such a loader, review its format and execution behavior, bound
input and decoded sizes, validate dimensions/types/tensor shapes, reject
unexpected filesystem destinations, and add bounded negative tests. Do not
deserialize an untrusted pickle or execute downloaded code. Restricted or
nonexecutable formats still require resource and provenance checks. Package
installation can also execute code; inspect and trust the chosen distribution
and source before installing it.

## Dependencies, CI, and releases

The [license inventory](third_party/licenses.json) records exact declared
dependency versions and primary-source metadata. Read the
[third-party policy](third_party/README.md) before acquiring data, model weights,
or vendored source. RePixel's Apache-2.0 license applies to its original code;
it does not relicense dependencies, datasets, model weights, or bundled native
libraries.

Requirements are exact version pins, not artifact hash locks. The audit tool's
transitive dependencies are resolved at install time. No complete reproducible
binary supply chain or redistribution notice bundle is claimed. Before a
distributable release, identify the actual artifacts, preserve all required
notices, and review bundled components and source-offer obligations against
their own license terms. Record approved hashes for downloaded data and weights
before use.

CI must keep every job on `ubuntu-24.04` with explicit bounded timeouts and
concurrency cancellation. Third-party actions must use reviewed full commit
SHAs; checkouts must not persist credentials. Tokens are `contents: read` and
jobs must not add write permissions without a separately reviewed need. Do not
introduce privileged pull-request triggers, recursive workflow triggers,
credential-bearing PR execution, automatic GPU jobs, or automatic publication.
The current release workflow builds artifacts for review; it does not publish
to a package registry. Action pins do not by themselves audit action internals.

Run the manual advisory audit on every proposed dependency update and before a
release. Explicitly supply every requirements profile when using
`pip-audit --disable-pip --no-deps`; do not assume nested `-r` includes were
audited. Compare returned name/version rows with the exact declared pins,
including the documented CPU Torch to upstream-version mapping. Service errors,
skipped packages, missing rows, or an unexecuted scan are incomplete results.
Retain the raw JSON, command, date, and outcome. Resolve known advisories through
reviewed updates or a specific documented risk decision; never silently ignore
an advisory to make a gate pass. A scan covers known advisory records at that
time, not every binary or possible vulnerability.

## Native API contract

The C/C++ API computes row bytes, stride, and minimum capacity with checked
arithmetic, validates formats/alignment, and rejects insufficient declared
capacity. It does not read or write pixels and reports no neural or Vulkan
capability. Its caller must supply valid layout/output pointers and truthful
storage capacity and lifetime. A nonnull pointer and a numeric capacity cannot
prove that memory is actually allocated or accessible. Review these contracts
again before adding a function that accesses pixel data or a GPU resource.

## Reporting and handling a vulnerability

For sensitive findings, use the repository's private vulnerability reporting
channel if one is enabled, or an established private maintainer contact. No
dedicated contact address or enabled GitHub security setting has been verified
by this policy. If no private route is available, ask publicly only for a
private contact without posting exploit details, credentials, or user data.

Provide the affected commit, Linux/Python or compiler version, the relevant
interface, expected and observed behavior, a minimal synthetic reproduction,
and the impact under the trust boundary above. State what you did not test.
Maintainers should reproduce with a bounded fixture, record severity and
ownership, preserve evidence safely, add a focused regression where useful,
and arrange independent review before closing the issue. Findings that block
wave or release acceptance remain open until their integrated fix is checked.
