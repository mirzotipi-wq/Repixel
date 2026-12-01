# Development on Linux

## Supported target and prerequisites

Use Ubuntu 24.04 LTS as the primary development and CI environment, Python 3.12 or newer, and Git. Native work additionally requires a C++17 compiler and CMake. No Windows or macOS runner is part of the project. GPU training and hardware benchmarking are separate, explicitly authorized activities.

The [historical bootstrap record](.agents/reports/benchmarks/environment-bootstrap.json) describes Linux with Python 3.12.14 and CPU-only PyTorch `2.15.0+cpu`; no GPU device interface was exposed. The [recovered environment record](.agents/reports/benchmarks/environment-recovered.json) records Python 3.12.16 and no exposed GPU interfaces; PyTorch had not yet been restored when that record was captured. Neither observation establishes that the host is Ubuntu 24.04. Record the actual environment for each run instead of copying historical package versions into new evidence. See [Benchmarks](BENCHMARKS.md).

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
python -m pip install -e '.[dev]'
python -m pytest
python -m ruff check src tests scripts .agents
python -m build
```

These are setup and validation commands, not a claim that they passed on every checkout. Consult the latest assignment and integration reports for actual outcomes. Network access and an approved package source are needed when dependencies are not already available. If reviewed constraints exist in `requirements/`, apply the appropriate constraints file from that checkout and record the resulting installed versions.

Install `.[train]` only for an implemented training task and `.[export]` only for implemented export work. The optional groups in [pyproject.toml](pyproject.toml) are dependency declarations. They do not provide a training CLI, a model checkpoint, or an ONNX export recipe at the foundation baseline.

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

Use `sequential_assignment` if one coordinator performs the task without an independently spawned worker. Never relabel a recovery attempt or a subtask as another independent agent. The configured attempt limit includes the first attempt. Explicit flags avoid the known baseline mismatch between the CLI default and resource policy; they do not provide provider-billing enforcement.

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

## Native build, when integrated

Run this section only when the checkout includes the reviewed `CMakeLists.txt`, `runtime/`, and `sdk/include/repixel/repixel.h` from the native foundation assignment:

```bash
cmake -S . -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --parallel 2
ctest --test-dir build/native --output-on-failure
cmake --install build/native --prefix build/install
```

The initial static library is `librepixel_runtime.a`, exposing `RePixel::runtime` to CMake consumers. The planned ABI-v1 functions are `repixel_get_version`, `repixel_get_capabilities`, `repixel_compute_buffer_requirements`, and `repixel_validate_image_buffer`. Check the integrated header and assignment report for the exact signatures and verified formats. This validates CPU image-buffer contracts; it does not run neural inference or Vulkan shaders.

These commands were supplied by the native assignment. A007 documents them conditionally and does not claim to have compiled C++ or run CI. Shader, training, export, or renderer commands must be added only alongside their actual implementations and verification.

## Worktrees and integration

Start from a coordinator-approved commit. Substitute the actual assignment and base; do not reuse another worker's branch:

```bash
# Run from the checkout approved by the coordinator.
repixel_base_commit="$(git rev-parse HEAD)"
git worktree add -b work/a007 ../worktrees/a007 "$repixel_base_commit"
```

Each worker edits only its assigned scope, runs meaningful checks, commits locally, and sends the coordinator its SHA and report paths. The coordinator independently reviews and tests the combined tree before integration. Preserve user changes and unrelated worktrees. For the recovered session, the durable review branch is `work/repixel-campaign`; updates there do not prove that `main` was updated.

Checkpoint reviewed work to the authorized remote branch promptly. A local commit alone is insufficient recovery protection, as described in the [workspace incident record](.agents/reports/audits/workspace_recovery.md). Never guess the cause of that incident or reuse lost commit IDs as retrievable artifacts.
