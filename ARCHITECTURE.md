# Architecture

## Scope and architectural decision

RePixel has two separate concerns: an engineering control system and a future graphics reconstruction implementation. The currently inspected control system is real executable Python code. The graphics package is an initial namespace, and neural, temporal, and GPU subsystems remain future work. Architectural choices follow the [Linux-reference-first decision](.agents/intelligence/architectural_decisions/0001-linux-reference-first.md); the [ADR index](docs/adr/README.md) explains how to extend it.

This document describes the recovered core reviewed at `0de0b25` and the context/handoff source integrated at `d7b4db0`. A009 adds the local execution, pinned policy and derived-view integration described below; its author report and integration audit await independent acceptance. See [Project status](PROJECT_STATUS.md) for the current integration boundary.

## Source and responsibility map

| Source | Responsibility | Boundary |
| --- | --- | --- |
| [orchestrator.py](.agents/orchestration/orchestrator.py) | Campaign lifecycle, task claims, report ingestion, review promotion, status and audit | Manual lifecycle plus explicit bounded local-command dispatch; no external agent API |
| [state_store.py](.agents/orchestration/state_store.py) | Canonical JSON snapshot, cooperative locking, validated atomic replacement | Local Linux storage; not a remote database or authorization service |
| [scheduler.py](.agents/orchestration/scheduler.py) | Deterministic dependency, wave, capacity, and scope selection | Selection does not execute a task |
| [dependency_graph.py](.agents/orchestration/dependency_graph.py) | Validate graph references and cycles | Does not establish that a prerequisite was scientifically sufficient |
| [conflict_resolver.py](.agents/orchestration/conflict_resolver.py) | Conservative conflict checks over declared repository-relative scopes | Cannot prevent an untrusted process from writing elsewhere |
| [dispatcher.py](.agents/orchestration/dispatcher.py) | Run an argument-vector command with explicit time and output limits | Local command helper, not an LLM worker provider or isolation sandbox |
| [budget_manager.py](.agents/orchestration/budget_manager.py) | Reserve, settle, and inspect declared resource use | In-process utility plus a ledger in canonical state; no remote billing enforcement |
| [execution_adapter.py](.agents/orchestration/execution_adapter.py) | Claim/reserve, foreground dispatch, cancellation, settlement and explicit orphan recovery | Own local process groups only; no provider, authentication or OS sandbox |
| [state_views.py](.agents/orchestration/state_views.py) | Reproducible task, agent and wave exports with source revision/hash | Derived views only; no capability or maturity inference |
| [context_builder.py](.agents/orchestration/context_builder.py) | Repository-confined, budgeted source snippets and prior-handoff context | Token counts are estimates; no execution or task completion |
| [wave_manager.py](.agents/orchestration/wave_manager.py) | Build evidence summaries and block incomplete wave handoffs | Readiness does not promote tasks or authenticate reviewers |
| [report_assignment.py](scripts/report_assignment.py) | Validate required report fields and render Markdown | Structural report validation is not independent acceptance |
| [src/repixel](src/repixel/__init__.py) | Reusable graphics-package namespace and version | No implemented neural reconstruction API at this baseline |
| [pyproject.toml](pyproject.toml) | Python package metadata and optional dependency groups | Declaring an optional dependency does not implement its feature |

The registry defines planned scopes. The shared resource policy is normalized and pinned in canonical state; the local adapter enforces its allocation and command bounds. External/manual execution remains outside local metering. The improvement modules, native CPU buffer contract and CI definitions are integrated source; inspect their actual reports and independent acceptance for verified behavior. Directory names and planned scopes alone do not establish availability.

## Persistent campaign state

`project_state.json` is the authoritative campaign snapshot. It contains the campaign identity and status, the task mapping, ordered events, report snapshots, reviews, and monotonically increasing revision. The registry supplies initial planned assignments. Initialization refuses to overwrite an existing campaign and rejects a registry that pretends to contain prior executions. Historical executions enter through explicitly imported reports.

`StateStore` coordinates cooperating readers and writers with a separate Linux advisory lock. A transaction modifies a private copy, validates it, serializes strict JSON, writes a temporary file, flushes it, and replaces the snapshot. The implementation also flushes the containing directory. Duplicate JSON keys, nonfinite numbers, oversized input, and direct symbolic links for the authoritative state are rejected. See the implementation and [state tests](.agents/tests/test_state_cli.py) for the tested boundary; these checks do not make arbitrary filesystem access safe against a hostile owner of the directory.

A derived task list, capability matrix, dashboard, or report must identify its source revision. Such views must never become competing editable sources of campaign truth. The coordinator owns shared state integration; workers commit their own code and reports.

## Allocation, execution, report, acceptance

These are distinct events:

1. **Registration:** a planned task exists in the registry.
2. **Allocation:** `next --claim` records an attempt and reserves its declared scope. No worker has necessarily started.
3. **Execution:** `start --task-id ... --execution-kind ...` records an external-worker attestation without creating that worker. Alternatively, `run-local` reserves resources and executes one actual local argv command. Local process evidence is recorded independently of engineering-agent execution kind.
4. **Report ingestion:** `record-report` stores a report snapshot and its digest. A completed author report becomes `awaiting_review`.
5. **Acceptance:** a distinct reviewer supplies an approved review with evidence. The CLI validates the report and review, checks dependencies and prior waves, and then promotes the task.

An imported report preserves unknown allocation or start times as unknown. An approved task is immutable in the current CLI; follow-up changes require a new assignment. Rejected, partial, or blocked work retains its evidence and must be handled explicitly.

The scheduler treats running and awaiting-review tasks as active when checking capacity and conflicts. This prevents overlapping work from proceeding simply because an author finished editing. Prior-wave tasks must be accepted before later-wave scheduling. The CLI performs stronger report validation at promotion than the scheduler's structural review checks alone.

## Control and resource boundaries

The CLI pins a validated resource policy in the canonical snapshot at initialization. Legacy campaigns adopt it on their first mutation and explicitly identify historical/external usage as unmeasured. Overrides can only reduce the stored concurrency, retry, timeout and output caps. A supplied alternate policy must match; no CLI reset or automatic policy expansion exists. Attempts include the initial execution and are counted from canonical task history. Distinct task allocation is capped as well.

`PersistentBudget` operates inside `StateStore.transaction`. The same locked snapshot holds reservations, settlement receipts, charges, task attempts and events, eliminating independent budget/state files. The local compute metric sums elapsed owned-command time, including cleanup. Individual preserved charges are summed with Decimal to avoid cumulative JSON-float rounding errors. Campaign wall time survives process restart and includes paused time; same-boot monotonic time guards wall-clock rollback. Changing the host clock across reboots is outside a tamper-resistant accounting guarantee.

`run-local` records a reservation before spawning. Its argv uses `shell=False`; timeout and bounded combined-output retention are enforced by the dispatcher. Each reservation includes a random run identity, a held advisory lease, and Linux boot/PID/start-time ownership observations. A successful command leaves the engineering assignment unaccepted. Real reports and distinct reviews are still required. Failed, timed-out and interrupted outcomes keep their exit, output, timestamps and attempt history. Observed local process counts never become independent-agent counts automatically.

`pause` and `terminate` persist stop requests that the owning foreground runner polls, even if the campaign is immediately resumed. The owner performs bounded SIGTERM/SIGKILL cleanup of its own process group. The leader remains unreaped until group cleanup so PID reuse cannot redirect cleanup to an unrelated group. Control commands record the request and do not wait for the child to finish. SIGINT/SIGTERM are also recorded cancellations; SIGKILL cannot be intercepted. Externally managed workers, escaped descendants, blocked kernel operations and trusted host/filesystem administration remain outside this control boundary.

Crash leftovers retain their reservations. `recover-local` requires a free lease, no matching live runner or direct child, and an explicit assertion that descendants have stopped. It never kills by saved PID. Recovery charges at least the reserved amount and elapsed time until confirmation, preserves partial logs when available, and records unknown completion fields as unknown. Normal and conservative settlements record overruns before freezing future allocation. API/GPU budgets default to zero and no provider adapter is present; arbitrary trusted commands are not network/GPU-isolated and external billing is not measured or enforced. The old `BudgetManager` remains a supported in-process utility.

The three exported state views derive from one canonical revision and hash. Their self-contained schemas live in `state_views.VIEW_SCHEMAS`; deterministic output contains no generated timestamp or invented capabilities. Atomic replacement applies to each file, so matching source metadata is the bundle consistency check. The coordinator maintains capability assessments separately. See [Development](DEVELOPMENT.md) for exact commands and cancellation/recovery semantics, and [A009 integration evidence](.agents/reports/audits/foundation_integration.md) for observed verification and remaining limits.

## Bounded context and wave handoffs

The recovered context integration exposes `build_context(root, task, files=None, ...)`. It confines source reads to repository files, records source hashes and truncation, and bounds serialized context size. Its token estimate is the ceiling of compact JSON UTF-8 bytes divided by four; this is not provider token billing. Directory/glob scopes are not expanded automatically. A later-wave task requires the immediately preceding complete handoff to fit in full; it is not silently truncated.

The wave module exposes `build_handoff`, `write_handoff`, and `require_wave_complete`. It prefers preserved report snapshots from canonical state, carries forward limitations and debt, and reports blockers for missing or unresolved acceptance evidence. Written artifacts use `.agents/reports/handoffs/wave_NN.json` and `.md`. A ready-for-review handoff is an evidence package, not an automatic state transition or proof of independent review. These helpers have no standalone campaign-execution CLI; the coordinator or reviewed integration calls them explicitly.

## Graphics boundaries and implemented native contract

Reusable reference implementations belong under `src/repixel`, with thin recipes or examples in domain directories when concrete code justifies them. NumPy/Pillow are package dependencies; PyTorch, ONNX, and ONNX Runtime are optional groups. No package dependency establishes training, export, or inference capability by itself.

The foundation native work defines a C-compatible buffer contract with a C++17 implementation. The integrated implementation validates interleaved uint8/float32 image-buffer descriptions and reports capability flags. Its CMake target is `repixel_runtime`, with exported target `RePixel::runtime`. This is CPU buffer validation, not a neural runtime. Do not infer GPU execution from the target name. Native compilation and capability evidence must come from the native/coordinator verification records; A009 did not rerun that unchanged build.

Future reconstruction needs explicit input contracts for image layout, color domain, motion-vector direction and units, jitter, depth convention, exposure, history lifetime, and synchronization. Each contract must precede code that depends on it. Spatial quality, temporal stability, runtime correctness, latency, and hardware compatibility are separate acceptance claims.

## Trust and review

Reports and reviewer identities are human or tool attestations; they are not cryptographically authenticated identities. A digest binds a stored review to a report snapshot, not to the truth of its measurements. `audit` validates stored state and evidence structure; it does not rerun tests or inspect an uncommitted working tree.

Policy improvement may propose versioned changes supported by observed failures. Activation still requires independent review, tests, and a preserved prior policy. No code commit should start another agent campaign, enlarge a budget, or weaken a quality gate automatically. See [Contributing](CONTRIBUTING.md) for the acceptance procedure and [Technical debt](TECHNICAL_DEBT.md) for integration work.
