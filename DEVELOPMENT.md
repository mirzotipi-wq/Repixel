# Development on Linux

## Supported target and prerequisites

Use Ubuntu 24.04 LTS as the primary development and CI environment, Python 3.12 or newer, and Git. Native work additionally requires a C++17 compiler and CMake. No Windows or macOS runner is part of the project. GPU training and hardware benchmarking are separate, explicitly authorized activities.

The [historical bootstrap record](.agents/reports/benchmarks/environment-bootstrap.json) describes Linux with Python 3.12.14 and CPU-only PyTorch `2.15.0+cpu`; no GPU device interface was exposed. The [recovered environment record](.agents/reports/benchmarks/environment-recovered.json) records Python 3.12.16 and no exposed GPU interfaces; PyTorch had not yet been restored when that record was captured. The later [current CPU environment record](.agents/reports/benchmarks/environment-current-cpu.json), produced by the coordinator, identifies Debian 13, CPU-only PyTorch 2.15.0+cpu and no exposed GPU device paths. Its interpolation/matrix smoke verifies CPU plumbing only. These local observations do not establish Ubuntu 24.04 execution. Record the actual environment for each run instead of copying historical package versions into new evidence. See [Benchmarks](BENCHMARKS.md).

## Python environments

The orchestration core uses the standard library and can be checked before any package installation:

```bash
python3 --version
python3 .agents/orchestration/orchestrator.py --help
python3 -m unittest discover -s .agents/tests -p 'test_*.py' -v
```

For package development, create a local virtual environment from the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements/dev.txt
python -m pip install --no-build-isolation --no-deps -e .
python -m pytest
python -m ruff check src tests scripts .agents
python -m build
```

These are setup and validation commands, not a claim that they passed on every checkout. Consult the latest assignment and integration reports for actual outcomes. Network access and an approved package source are needed when dependencies are not already available. If reviewed constraints exist in `requirements/`, apply the appropriate constraints file from that checkout and record the resulting installed versions.

Install `.[train]` only for an implemented training task and `.[export]` only for implemented export work. The optional groups in [pyproject.toml](pyproject.toml) are dependency declarations. They do not provide a training CLI, a model checkpoint, or an ONNX export recipe at the foundation baseline.

## Current milestone verification

The [50-assignment milestone](docs/MILESTONE_50.md) records actual end-to-end CPU and native/package results with exact source and environment boundaries. For the implemented neural workflow, install the pinned CPU-only profile explicitly:

```bash
python -m pip install -r requirements/torch-support.txt
python -m pip install --no-deps -r requirements/torch-cpu.txt
python -m pip check
```

The [README example](README.md#run-the-complete-cpu-example) runs data generation, training, checkpoint-backed inference and metric evaluation. Training, inference and benchmark wrappers require the checkout; the wheel distributes the reusable `repixel` modules.

`python -S scripts/validate_repository.py all` includes the read-only `progress` gate. It validates canonical acceptance evidence and requires matching current headlines in README, PROJECT_STATUS, HANDOFF and NEXT_WAVE. Update all four when an independently approved assignment changes the count; do not edit the state to satisfy a document. Accepted snapshots and historical receipts remain unchanged.

## Disposable CLI walkthrough

The following commands use a separate temporary state directory. Run them after the reviewed campaign registry exists at `.agents/config/agent_registry.yaml`. They register and inspect a demonstration campaign without running workers or changing the coordinator's real campaign.

```bash
repixel_demo_state="$(mktemp -d -t repixel-campaign.XXXXXX)"
python3 .agents/orchestration/orchestrator.py init \
  --registry .agents/config/agent_registry.yaml \
  --state-dir "$repixel_demo_state" --campaign-id repixel-demo
python3 .agents/orchestration/orchestrator.py start --state-dir "$repixel_demo_state"
python3 .agents/orchestration/orchestrator.py status --state-dir "$repixel_demo_state"
python3 .agents/orchestration/orchestrator.py next \
  --state-dir "$repixel_demo_state" --max-parallel 3 --max-attempts 2
python3 .agents/orchestration/orchestrator.py pause \
  --state-dir "$repixel_demo_state" --reason 'Inspecting demonstration state'
python3 .agents/orchestration/orchestrator.py resume --state-dir "$repixel_demo_state"
python3 .agents/orchestration/orchestrator.py audit --state-dir "$repixel_demo_state"
```

`next` without `--claim` only lists ready assignments. Adding `--claim` allocates them and still executes zero workers. Do not record a task start or an execution report just to make demonstration counts increase. Inspect the temporary path and preserve any evidence needed before removing only that demo directory.

## Operating the real campaign

Read [AGENTS.md](AGENTS.md), [Project status](PROJECT_STATUS.md), [Handoff](HANDOFF.md), and the latest accepted handoff artifact first. Inspect existing state before deciding whether to initialize, resume, or continue:

```bash
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
```

For a genuinely new campaign only, use `init --campaign-id <unique-id>` and then `start`. Existing initialized campaigns use `start`; paused campaigns use `resume`. A terminated campaign is terminal. Missing or corrupt state requires investigation and recovery from a reviewed checkpoint, not silent reinitialization.

To reserve the actual assigned task, with its ID substituted:

```bash
python3 .agents/orchestration/orchestrator.py next --claim --task-id A007 \
  --state-dir .agents/state --max-parallel 3 --max-attempts 2
```

The coordinator starts the worker through the available agent environment separately. Only after that actual event should it attest execution:

```bash
python3 .agents/orchestration/orchestrator.py start --task-id A007 \
  --execution-kind independent_agent --state-dir .agents/state \
  --max-parallel 3 --max-attempts 2
```

Use `sequential_assignment` if one coordinator performs the task without an independently spawned worker. Never relabel a recovery attempt or a subtask as another independent agent. The configured attempt limit includes the first attempt. The CLI now pins the shared resource policy when initializing a campaign, and existing campaigns adopt it on their first mutation. Defaults come from that policy: the checked-in configuration permits two attempts and three concurrent assignments. Overrides may reduce these caps; they cannot enlarge them. Manual starts remain execution attestations and do not meter external workers.

## Resource policy and bounded local commands

The authoritative execution policy lives in `project_state.json` as `resource_policy` and its digest. Initialization loads `.agents/config/resource_limits.yaml` relative to the orchestration source; use `--resource-limits <path>` for an explicit configuration, particularly in tests. Subsequent invocations use the pinned campaign policy. An explicitly supplied policy must normalize to the same limits. Editing the shared file or choosing a larger override cannot reset an existing campaign's caps. Policy migration is a separate reviewed operation; this CLI deliberately has no budget-reset command. Pre-adoption and externally attested usage remains unmeasured.

`run-local` launches one foreground local command for the requested assignment. It can claim a dependency-ready task or execute an existing unstarted allocation. It never launches an LLM worker, recursively retries, commits changes, or approves an engineering assignment. Put global and command options before `--`; every token after `--` belongs to the child argument vector:

```bash
python3 .agents/orchestration/orchestrator.py run-local \
  --state-dir "$repixel_demo_state" --task-id A001 \
  --cwd . --timeout-seconds 10 --output-limit-bytes 4096 \
  -- python3 -c 'print("Observed bounded local command")'
```

Run this example only after the separate demonstration campaign is running and the task is ready. `shell=False` preserves argument boundaries; the adapter does not interpret shell operators. The command itself is trusted code and has the ordinary permissions of its user. It is not a filesystem, network, GPU, or external-billing sandbox. API/GPU allowances remain zero by default and no provider adapter is implemented; arbitrary child programs can still perform operations outside this accounting boundary.

Before launch, one locked canonical transaction claims the task and reserves its timeout plus a 1.5-second cleanup allowance. The persisted ledger contains active reservations, immutable settlement receipts, and accumulated charges. It enforces the configured concurrency, attempts, distinct-task, campaign wall-time and local-compute caps across CLI restarts. Local compute is the sum of elapsed owned-command time including cleanup, not CPU utilization or machine-wide compute. Campaign wall time includes pauses and restarts. Measured use is settled even for nonzero exits, timeouts, interruption, or launch errors. If actual use exceeds the reservation or campaign cap, the overrun is recorded and subsequent allocation freezes.

The dispatcher retains bounded combined stdout/stderr, a log path and digest, actual exit status, timestamps, elapsed time, timeout/cancellation flags and cleanup outcome. Logs live below the selected state directory's `local-runs/<run-id>/logs/`; output is drained after its retention bound is reached. A successful command leaves the task allocated for a real report; it does not set the task to completed. A failed command consumes its attempt. Retry requires another explicit `run-local` invocation and retains previous results. A later engineering report can attach to a finished failed/interrupted local attempt without replacing its process evidence.

CLI exit codes are the child's nonnegative code when available; signal exits use `128 + signal`. Timeout is 124, cancellation is 130, and launch/control/cleanup or accounting failure is 125. These wrapper codes do not replace the actual `exit_code` stored in the command result. Invalid requests return 2 before execution.

### Stopping and recovering local execution

`pause` and `terminate` prevent new allocations and persist cancellation requests for all owned local reservations. A quick resume cannot erase a request. The foreground owner polls at up to 50 ms intervals, with a 100 ms state-lock wait limit, sends SIGTERM to its owned process group, then SIGKILL after a 100 ms grace interval when necessary. The normal kill/reap waits are bounded; OS scheduling, blocked storage and kernel process states prevent a hard real-time guarantee. Control commands return after recording requests; inspect the running invocation or status for settlement. SIGINT and SIGTERM received by the runner follow this same recorded cancellation path. Only its own unreaped child anchors process-group ownership. External workers and descendants that deliberately escape the session require their owning environment.

SIGKILL, a host crash, or a failed final state write can leave an unresolved reservation. Restart does not release it. After stopping all surviving owned descendants, including escaped processes, explicitly recover:

```bash
python3 .agents/orchestration/orchestrator.py recover-local \
  --state-dir <campaign-state-directory> --task-id <task-id> \
  --confirm-stopped --reason 'Describe how the owned process and descendants were stopped'
```

Recovery refuses a held run lease or a matching live runner/direct child. It never signals a stored PID. The stopped-descendant flag is an operator attestation, not independently verified isolation. Recovery charges the greater of the original reservation and elapsed time until recovery, which can exhaust the budget; missing exit status and timing remain unknown. Any retained log prefix is preserved and marked partial. A terminated campaign remains terminal; recovery can settle its existing reservations but cannot resume it. Storage failures or a full 32 MiB canonical snapshot require explicit investigation and evidence preservation; they are not reasons to reset usage.

### Derived state exports

```bash
python3 .agents/orchestration/orchestrator.py export-state \
  --state-dir <campaign-state-directory> --output-dir <derived-output-directory>
```

This writes `task_registry.json`, `agent_status.json` and `wave_status.json` from a single snapshot. They are reproducible, nonauthoritative views carrying `source_state_revision` and a SHA-256 of the sorted compact UTF-8 canonical JSON. The versioned schemas are exposed as `state_views.VIEW_SCHEMAS`. Each file is atomically replaced; consumers must require matching source revisions and digests across a bundle. Export never mutates campaign state or creates a capability/maturity matrix. Registry identities, observed local processes and human execution reports are separate counts. The coordinator owns capability assessments.

## Reports and review

Populate all 30 fields required by AGENTS, including exact commands, exits, test evidence, limitations, and the base commit. Render the Markdown counterpart from the JSON report:

```bash
python3 scripts/report_assignment.py .agents/reports/agents/007.json
```

The coordinator ingests the real report for the correct allocated task:

```bash
python3 .agents/orchestration/orchestrator.py record-report --task-id A007 \
  --report .agents/reports/agents/007.json --state-dir .agents/state
```

Use `--import` only for a real historical execution that was not previously allocated in this state. Unknown start times remain unknown. Import does not grant approval or waive dependencies.

A distinct reviewer prepares a review JSON object with `reviewer`, `status` (`approved` or `rejected`), and a nonempty `evidence` list describing actual inspected code and verification. A supplied `report_sha256` must match the report snapshot. Approval requires passing test evidence or an explicit `tests_not_applicable` reason and `verification_evidence`. The reviewer must not approve a failing report. The coordinator records that actual review with `record-report --task-id A007 --review-file <review-path> --state-dir .agents/state`.

`audit` checks stored evidence structure and invariants. It does not substitute for rerunning the applicable tests on the integration commit.

## Native buffer-contract build

The checkout contains `CMakeLists.txt`, `runtime/` and `sdk/include/repixel/repixel.h` for the implemented CPU buffer contract. Build and test that source with:

```bash
cmake -S . -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --parallel 2
ctest --test-dir build/native --output-on-failure
cmake --install build/native --prefix build/install
```

The initial static library is `librepixel_runtime.a`, exposing `RePixel::runtime` to CMake consumers. The ABI-v1 functions are `repixel_get_version`, `repixel_get_capabilities`, `repixel_compute_buffer_requirements`, and `repixel_validate_image_buffer`. Check the integrated header and assignment report for the exact signatures and verified formats. This validates CPU image-buffer contracts; it does not run neural inference or Vulkan shaders.

These commands describe the integrated source. Inspect the coordinator/native verification evidence for actual build outcomes; A009 did not rerun the unchanged native build or hosted CI. Shader, training, export, or renderer commands must be added only alongside their actual implementations and verification.

## Worktrees and integration

Start from a coordinator-approved main commit. Main is the only branch; use a detached worktree for each parallel assignment. Substitute the actual assignment and base:

```bash
# Run from the checkout approved by the coordinator.
repixel_base_commit="$(git rev-parse HEAD)"
git worktree add --detach ../worktrees/a007 "$repixel_base_commit"
```

Each worker edits only its assigned scope, runs meaningful checks, commits in its detached worktree, and sends the coordinator its SHA and report paths. The coordinator independently reviews and tests the combined tree, then integrates accepted commits into main. Preserve user changes and unrelated worktrees. Do not create or publish other branches without a changed user instruction.

Checkpoint reviewed work to main promptly. A local commit alone is insufficient recovery protection, as described in the [workspace incident record](.agents/reports/audits/workspace_recovery.md). Never guess the cause of that incident or reuse lost commit IDs as retrievable artifacts.
