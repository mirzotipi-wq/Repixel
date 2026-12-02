# Architecture

## Scope and architectural decision

RePixel contains an engineering control system, an experimental data/CPU-training toolkit and the selected native 2x/4x spatial model implementations. A037–A040 compose original data, actual model updates, immutable tracking, checkpoint resume, full/tiled inference and independently checked metrics. A041–A050 add four experimental architecture families, objectives, artifact diagnostics, bounded comparisons and an independent evidence audit. Temporal reconstruction, GPU inference and useful-quality trained models remain outside this checkpoint's evidence. Architectural choices follow the [Linux-reference-first decision](.agents/intelligence/architectural_decisions/0001-linux-reference-first.md); the [ADR index](docs/adr/README.md) explains how to extend it.

The control-system contracts below originated in the recovered foundation and are independently accepted through A010. Research is accepted through A020, data/training composition through A030, spatial reconstruction through A040, and experimental architecture/evidence work through A050. Historical source-bound reports remain authoritative for their original checks. See [Project status](PROJECT_STATUS.md) for subsequent integration and capability boundaries.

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
| [src/repixel/data](src/repixel/data) | Source/split validation, original fixtures, exact degradation, injected loading and aligned augmentation | Original CPU synthetic scope; no approved external acquisition |
| [src/repixel/training](src/repixel/training) | Injected CPU updates, explicit checkpoint recovery and immutable local tracking | Composition is caller-owned; no complete learned RePixel model or GPU training |
| [src/repixel/models](src/repixel/models) | Two selected spatial architectures and four separate experimental families | Native 2×/4× CPU implementations; no useful-quality trained model is released |
| [src/repixel/inference](src/repixel/inference) | Trusted checkpoint-backed full-frame and halo-tiled reconstruction | Current selected spatial models only; global/window attention needs separate integration evidence |
| [src/repixel/evaluation](src/repixel/evaluation) | Spatial metrics, optional perceptual checks and artifact diagnostics | Explicit linear-SDR contracts; learned perceptual weights remain unavailable |
| [benchmarks](benchmarks) | Fixed original-data spatial and architecture experiments | Checkout workflows; bounded CPU observations cannot establish real-time or general quality claims |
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

## Data and CPU training composition

A022 defines the complete `SampleRecord-v1` envelope and canonical array identity. Source/license/attribution/generator information and source-disjoint splits are metadata contracts; validating a manifest does not read its referenced files. A025's injected loader verifies the supplied canonical dtype, shape and exact bytes before producing CPU tensors. The loader callback owns safe path resolution and decoding. Stored arrays are CHW and batches NCHW, with one metadata record per member.

A023 implements the selected native 2x/4x degradation: crop bottom/right to aligned dimensions, average each block in float64 from stored FP32 HR, and store FP32 LR. A024 provides original spatial patterns and analytic temporal scenes. Temporal point sampling has a distinct protocol; its sequence-level source manifest is immutable across frames. Extents use [W,H], viewport origins [x,y], and crop/degradation coordinates [H,W]/[y,x]. A025 transforms paired arrays and temporal vectors/masks/jitter together while retaining original storage references and provenance.

A026 receives the model, optimizer and batch iterable explicitly. It accepts exactly the seven engine configuration keys documented in `src/repixel/training/engine.py`; the selected path is CPU FP32 MSE. It splits input batches into microbatches and divides accumulated summed squared-error gradients by the actual target element count, including short final groups. Cancellation or timeout discards unfinished accumulation. A returned optimizer step is counted immediately, even if a subsequent check or callback fails. An optimizer exception can leave an uncertain state; the engine does not claim rollback. Operation-boundary deadlines are cooperative, so a caller-owned process supervisor is needed for hard enforcement.

The engine does not invoke checkpoint or tracking code. The composition owner creates the run, forwards step callbacks, saves explicit state at a committed optimizer boundary, and records the terminal engine result. A027's atomic bounded checkpoint contains typed JSON/base64 CPU state with embedded full configuration/manifest, source hashes, RNG, progress and `{batch_index,sample_offset}`. The returned checkpoint identity hashes the body, not the complete file. Loading validates and returns data without mutating model, optimizer, scheduler or RNG. The caller reconstructs objects and data position before restoring RNG and continuing; pending gradients and worker-prefetch queues are not captured.

A028 stores immutable planned/running/terminal events in a local hash chain. Its semantic configuration excludes the storage directory; the absolute run directory remains part of the persistent run identity. A child resume requires a terminal parent, matching actual steps and checkpoint hash, and unchanged source/config/protocol/manifest identities. Final results preserve updates missed by a deadline callback. Measurements retain their clock domain, and unmeasured usage stays null with a reason. These integrity checks do not authenticate a caller's measurements or the contents of a separately referenced checkpoint.

These modules support original scalar CPU correctness tests and exact same-environment resumption. They do not establish useful learned reconstruction quality, temporal accumulation, GPU execution or real-time performance.

## Graphics boundaries and implemented native contract

Reusable reference implementations belong under `src/repixel`, with thin recipes or examples in domain directories when concrete code justifies them. NumPy/Pillow are package dependencies; PyTorch, ONNX, and ONNX Runtime are optional groups. No package dependency establishes training, export, or inference capability by itself.

The foundation native work defines a C-compatible buffer contract with a C++17 implementation. The integrated implementation validates interleaved uint8/float32 image-buffer descriptions and reports capability flags. Its CMake target is `repixel_runtime`, with exported target `RePixel::runtime`. This is CPU buffer validation, not a neural runtime. Do not infer GPU execution from the target name. Native compilation and capability evidence must come from the native/coordinator verification records; A009 did not rerun that unchanged build.

Future reconstruction needs explicit input contracts for image layout, color domain, motion-vector direction and units, jitter, depth convention, exposure, history lifetime, and synchronization. Each contract must precede code that depends on it. Spatial quality, temporal stability, runtime correctness, latency, and hardware compatibility are separate acceptance claims.

## Trust and review

Reports and reviewer identities are human or tool attestations; they are not cryptographically authenticated identities. A digest binds a stored review to a report snapshot, not to the truth of its measurements. `audit` validates stored state and evidence structure; it does not rerun tests or inspect an uncommitted working tree.

Policy improvement may propose versioned changes supported by observed failures. Activation still requires independent review, tests, and a preserved prior policy. No code commit should start another agent campaign, enlarge a budget, or weaken a quality gate automatically. See [Contributing](CONTRIBUTING.md) for the acceptance procedure and [Technical debt](TECHNICAL_DEBT.md) for integration work.

## Accepted data/training composition

A030 freezes a clean-checkout P0 integration over all accepted A021–A029 public APIs. It validates sixteen original arrays and split/source/license identities, performs exactly twelve real scalar CPU updates across control, repeat and interrupted/resumed trajectories, then verifies exact state, prediction and immutable-history agreement. A029 observes actual CPU seed/thread/determinism controls. P0 requires a clean source checkout and emits hashes plus measured resource evidence; each later root or CI invocation is a separate reproduction. Its constant LR, scalar model and zero-momentum SGD keep the conclusion limited to this data/training workflow. No learned RePixel architecture, useful image quality or GPU inference is implied.
