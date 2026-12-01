# Architecture

## Scope and architectural decision

RePixel has two separate concerns: an engineering control system and a future graphics reconstruction implementation. The currently inspected control system is real executable Python code. The graphics package is an initial namespace, and neural, temporal, and GPU subsystems remain future work. Architectural choices follow the [Linux-reference-first decision](.agents/intelligence/architectural_decisions/0001-linux-reference-first.md); the [ADR index](docs/adr/README.md) explains how to extend it.

This document describes the recovered core reviewed at `0de0b25` and the context/handoff source integrated at `d7b4db0`. Later integration must update affected sections and link the accepting report. See [Project status](PROJECT_STATUS.md) for the current integration boundary.

## Source and responsibility map

| Source | Responsibility | Boundary |
| --- | --- | --- |
| [orchestrator.py](.agents/orchestration/orchestrator.py) | Campaign lifecycle, task claims, report ingestion, review promotion, status and audit | No external agent API or automatic subprocess launch |
| [state_store.py](.agents/orchestration/state_store.py) | Canonical JSON snapshot, cooperative locking, validated atomic replacement | Local Linux storage; not a remote database or authorization service |
| [scheduler.py](.agents/orchestration/scheduler.py) | Deterministic dependency, wave, capacity, and scope selection | Selection does not execute a task |
| [dependency_graph.py](.agents/orchestration/dependency_graph.py) | Validate graph references and cycles | Does not establish that a prerequisite was scientifically sufficient |
| [conflict_resolver.py](.agents/orchestration/conflict_resolver.py) | Conservative conflict checks over declared repository-relative scopes | Cannot prevent an untrusted process from writing elsewhere |
| [dispatcher.py](.agents/orchestration/dispatcher.py) | Run an argument-vector command with explicit time and output limits | Local command helper, not an LLM worker provider or isolation sandbox |
| [budget_manager.py](.agents/orchestration/budget_manager.py) | Reserve, settle, and inspect declared resource use | In-process accounting; no remote billing enforcement |
| [context_builder.py](.agents/orchestration/context_builder.py) | Repository-confined, budgeted source snippets and prior-handoff context | Token counts are estimates; no execution or task completion |
| [wave_manager.py](.agents/orchestration/wave_manager.py) | Build evidence summaries and block incomplete wave handoffs | Readiness does not promote tasks or authenticate reviewers |
| [report_assignment.py](scripts/report_assignment.py) | Validate required report fields and render Markdown | Structural report validation is not independent acceptance |
| [src/repixel](src/repixel/__init__.py) | Reusable graphics-package namespace and version | No implemented neural reconstruction API at this baseline |
| [pyproject.toml](pyproject.toml) | Python package metadata and optional dependency groups | Declaring an optional dependency does not implement its feature |

The registry and policies define planned scopes and limits. Their existence is separate from enforcement in a real execution adapter. Improvement modules, native contracts, and CI are further assigned integrations; inspect their source and accepting reports when present. Directory names and planned scopes alone do not establish availability.

## Persistent campaign state

`project_state.json` is the authoritative campaign snapshot. It contains the campaign identity and status, the task mapping, ordered events, report snapshots, reviews, and monotonically increasing revision. The registry supplies initial planned assignments. Initialization refuses to overwrite an existing campaign and rejects a registry that pretends to contain prior executions. Historical executions enter through explicitly imported reports.

`StateStore` coordinates cooperating readers and writers with a separate Linux advisory lock. A transaction modifies a private copy, validates it, serializes strict JSON, writes a temporary file, flushes it, and replaces the snapshot. The implementation also flushes the containing directory. Duplicate JSON keys, nonfinite numbers, oversized input, and direct symbolic links for the authoritative state are rejected. See the implementation and [state tests](.agents/tests/test_state_cli.py) for the tested boundary; these checks do not make arbitrary filesystem access safe against a hostile owner of the directory.

A derived task list, capability matrix, dashboard, or report must identify its source revision. Such views must never become competing editable sources of campaign truth. The coordinator owns shared state integration; workers commit their own code and reports.

## Allocation, execution, report, acceptance

These are distinct events:

1. **Registration:** a planned task exists in the registry.
2. **Allocation:** `next --claim` records an attempt and reserves its declared scope. No worker has necessarily started.
3. **Execution attestation:** an external worker is actually started; `start --task-id ... --execution-kind ...` records the coordinator's attestation. This CLI call does not create that worker.
4. **Report ingestion:** `record-report` stores a report snapshot and its digest. A completed author report becomes `awaiting_review`.
5. **Acceptance:** a distinct reviewer supplies an approved review with evidence. The CLI validates the report and review, checks dependencies and prior waves, and then promotes the task.

An imported report preserves unknown allocation or start times as unknown. An approved task is immutable in the current CLI; follow-up changes require a new assignment. Rejected, partial, or blocked work retains its evidence and must be handled explicitly.

The scheduler treats running and awaiting-review tasks as active when checking capacity and conflicts. This prevents overlapping work from proceeding simply because an author finished editing. Prior-wave tasks must be accepted before later-wave scheduling. The CLI performs stronger report validation at promotion than the scheduler's structural review checks alone.

## Control and resource boundaries

`pause` prevents new allocations; it does not terminate workers already running outside the CLI. `terminate` marks running attempts interrupted and makes the campaign terminal; the owner of each external process must stop that process separately. A terminated campaign cannot be resumed with `resume`, which applies only to paused campaigns.

The local dispatcher receives an explicit argument list, working directory, timeout, and output limit. It records actual exit status and truncation and attempts cleanup of the process group. Escaped descendants and system-level isolation remain outside that contract. Do not present it as a security sandbox.

`BudgetManager` uses explicit reservations, records actual settlement, retains consumed attempts after cancellation, and freezes later allocation after a recorded overrun. Its snapshot is an audit record, not durable cross-process enforcement. A future execution adapter must persist reservations, enforce limits at the actual operation, settle measured use, and recover interrupted attempts. At the inspected baseline, the CLI does not automatically load resource configuration, and its retry default differs from the configured limit. Use explicit limits and track closure in [Known issues](KNOWN_ISSUES.md).

## Bounded context and wave handoffs

The recovered context integration exposes `build_context(root, task, files=None, ...)`. It confines source reads to repository files, records source hashes and truncation, and bounds serialized context size. Its token estimate is the ceiling of compact JSON UTF-8 bytes divided by four; this is not provider token billing. Directory/glob scopes are not expanded automatically. A later-wave task requires the immediately preceding complete handoff to fit in full; it is not silently truncated.

The wave module exposes `build_handoff`, `write_handoff`, and `require_wave_complete`. It prefers preserved report snapshots from canonical state, carries forward limitations and debt, and reports blockers for missing or unresolved acceptance evidence. Written artifacts use `.agents/reports/handoffs/wave_NN.json` and `.md`. A ready-for-review handoff is an evidence package, not an automatic state transition or proof of independent review. These helpers have no standalone campaign-execution CLI; the coordinator or reviewed integration calls them explicitly.

## Graphics boundaries and planned native contract

Reusable reference implementations belong under `src/repixel`, with thin recipes or examples in domain directories when concrete code justifies them. NumPy/Pillow are package dependencies; PyTorch, ONNX, and ONNX Runtime are optional groups. No package dependency establishes training, export, or inference capability by itself.

The foundation native work defines a C-compatible buffer contract with a C++17 implementation. Once integrated, it is intended to validate interleaved uint8/float32 image-buffer descriptions and report capability flags. Its CMake target is `repixel_runtime`, with exported target `RePixel::runtime`. This is CPU buffer validation, not a neural runtime. Do not infer GPU execution from the target name. Native compilation and capability evidence must come from the native assignment report.

Future reconstruction needs explicit input contracts for image layout, color domain, motion-vector direction and units, jitter, depth convention, exposure, history lifetime, and synchronization. Each contract must precede code that depends on it. Spatial quality, temporal stability, runtime correctness, latency, and hardware compatibility are separate acceptance claims.

## Trust and review

Reports and reviewer identities are human or tool attestations; they are not cryptographically authenticated identities. A digest binds a stored review to a report snapshot, not to the truth of its measurements. `audit` validates stored state and evidence structure; it does not rerun tests or inspect an uncommitted working tree.

Policy improvement may propose versioned changes supported by observed failures. Activation still requires independent review, tests, and a preserved prior policy. No code commit should start another agent campaign, enlarge a budget, or weaken a quality gate automatically. See [Contributing](CONTRIBUTING.md) for the acceptance procedure and [Technical debt](TECHNICAL_DEBT.md) for integration work.
