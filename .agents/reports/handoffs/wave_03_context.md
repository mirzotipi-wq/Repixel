# Wave 03 handoff

Status: **ready_for_review**. All ten assignments have report-bound independent acceptance. This prepared handoff still needs independent transition review before next-wave dispatch.

## Generated At

2026-12-02T00:22:18.969538+00:00

## Campaign Id

repixel-campaign-001

## Source State Revision

69

## Ready For Completion

True

## Blockers

```json
[]
```

## Completed

```json
[
  "A021",
  "A022",
  "A023",
  "A024",
  "A025",
  "A026",
  "A027",
  "A028",
  "A029",
  "A030"
]
```

## Partially Completed

```json
[]
```

## Next Wave Plan Requires Review

True

## Prioritized Next Assignments

```json
[
  {
    "id": "A031",
    "agent_id": "031",
    "title": "Lightweight 2x and 4x CNNs",
    "objective": "Implement small trainable CNN models with explicit scale and shape contracts.",
    "scope": [
      "src/repixel/models/spatial/cnn.py",
      "configs/models/spatial_cnn.json",
      "tests/test_spatial_cnn.py",
      ".agents/reports/agents/031.json",
      ".agents/reports/agents/031.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030"
    ],
    "acceptance_criteria": [
      "Forward/backward passes are finite at both scales including odd-sized inputs.",
      "Tests verify real parameters, output dimensions and serialized configuration."
    ]
  },
  {
    "id": "A032",
    "agent_id": "032",
    "title": "Residual feature extraction model",
    "objective": "Implement configurable residual features and reconstruction heads.",
    "scope": [
      "src/repixel/models/spatial/residual.py",
      "configs/models/spatial_residual.json",
      "tests/test_spatial_residual.py",
      ".agents/reports/agents/032.json",
      ".agents/reports/agents/032.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030"
    ],
    "acceptance_criteria": [
      "Blocks preserve tensor shapes and propagate gradients.",
      "Tested configurations record architecture settings and parameter counts."
    ]
  },
  {
    "id": "A033",
    "agent_id": "033",
    "title": "Pixel shuffle and reconstruction layers",
    "objective": "Implement 2x and 4x upsampling with initialization and border contracts.",
    "scope": [
      "src/repixel/models/spatial/upsampling.py",
      "tests/test_upsampling.py",
      ".agents/reports/agents/033.json",
      ".agents/reports/agents/033.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030"
    ],
    "acceptance_criteria": [
      "Known fixtures verify pixel-shuffle shape and element order.",
      "Benchmarks contain actual CPU results and explicitly unavailable GPU results."
    ]
  },
  {
    "id": "A034",
    "agent_id": "034",
    "title": "Bicubic and Lanczos baselines",
    "objective": "Implement reproducible interpolation with matching color and border conventions.",
    "scope": [
      "src/repixel/baselines.py",
      "tests/test_baselines.py",
      "evaluation/baselines.md",
      ".agents/reports/agents/034.json",
      ".agents/reports/agents/034.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030"
    ],
    "acceptance_criteria": [
      "2x and 4x outputs match documented reference settings on fixed inputs.",
      "Evaluation records versions, resampling mode and preprocessing."
    ]
  },
  {
    "id": "A035",
    "agent_id": "035",
    "title": "PSNR and SSIM measurement",
    "objective": "Implement image metrics with explicit data ranges, crop and color domains.",
    "scope": [
      "src/repixel/evaluation/spatial_metrics.py",
      "tests/test_spatial_metrics.py",
      "evaluation/spatial_protocol.md",
      ".agents/reports/agents/035.json",
      ".agents/reports/agents/035.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030"
    ],
    "acceptance_criteria": [
      "Identity and perturbation fixtures verify numerical behavior and edge cases.",
      "Records preserve preprocessing and reject shape or range mismatches."
    ]
  },
  {
    "id": "A036",
    "agent_id": "036",
    "title": "Optional perceptual metrics",
    "objective": "Integrate optional licensed perceptual evaluation with provenance and availability reporting.",
    "scope": [
      "src/repixel/evaluation/perceptual.py",
      "tests/test_perceptual_metrics.py",
      "evaluation/perceptual_protocol.md",
      ".agents/reports/agents/036.json",
      ".agents/reports/agents/036.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030"
    ],
    "acceptance_criteria": [
      "Weights never download implicitly and missing dependencies report unavailable.",
      "Reference tests document metric version, normalization and interpretation limits."
    ]
  },
  {
    "id": "A037",
    "agent_id": "037",
    "title": "Real spatial training recipe",
    "objective": "Connect approved data, models, loss and checkpoints into a reproducible command.",
    "scope": [
      "training/train_spatial.py",
      "configs/training/spatial.json",
      "tests/test_spatial_training.py",
      ".agents/reports/agents/037.json",
      ".agents/reports/agents/037.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030"
    ],
    "acceptance_criteria": [
      "A bounded CPU run updates weights and resumes with actual training evidence.",
      "Long runs are opt-in and smoke evidence is separated from useful visual quality."
    ]
  },
  {
    "id": "A038",
    "agent_id": "038",
    "title": "Checkpoint image inference pipeline",
    "objective": "Load compatible checkpoints and reconstruct images under declared device and color contracts.",
    "scope": [
      "inference/spatial.py",
      "src/repixel/inference/spatial.py",
      "tests/test_spatial_inference.py",
      ".agents/reports/agents/038.json",
      ".agents/reports/agents/038.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030"
    ],
    "acceptance_criteria": [
      "Tests cover real checkpoint inference, unsupported scales, corrupt weights and tiling.",
      "Outputs record shape, checkpoint identity and fallback without silent model substitution."
    ]
  },
  {
    "id": "A039",
    "agent_id": "039",
    "title": "Controlled baseline and model evaluation",
    "objective": "Compare neural and interpolation outputs on fixed inputs with reproducible measurements.",
    "scope": [
      "benchmarks/spatial.py",
      "benchmarks/protocols/spatial.json",
      "tests/test_spatial_benchmark.py",
      ".agents/reports/agents/039.json",
      ".agents/reports/agents/039.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030",
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038"
    ],
    "acceptance_criteria": [
      "Results record split, checkpoint hash, PSNR, SSIM, latency and parameter count where available.",
      "Unequal settings and synthetic smoke training cannot support superiority claims."
    ]
  },
  {
    "id": "A040",
    "agent_id": "040",
    "title": "Spatial pipeline acceptance",
    "objective": "Independently validate training, inference, metrics and baselines at 2x and 4x.",
    "scope": [
      ".agents/reports/audits/wave_04_spatial.md",
      "tests/test_spatial_end_to_end.py",
      ".agents/reports/agents/040.json",
      ".agents/reports/agents/040.md"
    ],
    "dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029",
      "A030",
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039"
    ],
    "acceptance_criteria": [
      "A clean CPU end-to-end path yields verifiable output and gate results.",
      "Maturity ratings disclose gaps before quality or real-time claims."
    ]
  }
]
```

## Source State

```json
{
  "path": ".agents/reports/handoffs/wave_03_state.json",
  "revision": 69,
  "canonical_sha256": "905f0475c8734ec0398150fbc0cd0b73f8b87ba1b45f97da70d81933959443c4",
  "file_sha256": "adcebb18d562f9a924a91730be8b8f2438deb90fb17d654d43a4c8be4903a704"
}
```

## Source Commit

242466370b6ee61aaa4e15f8acb3393d700a0301

## Full Evidence

```json
{
  "path": ".agents/reports/handoffs/wave_03.json",
  "sha256": "15d2448f829fe17924fd06ce28d97bf15b263ec66d46bd1bda63b482e2d71487",
  "bytes": 171832
}
```

## Source Bindings

```json
[
  {
    "path": "research/implementation_spec.md",
    "sha256": "04efea33d8d20a7719a8198a6e8749ec74074e10f6232111ab5c0b52ff0c5dad"
  },
  {
    "path": "configs/research/experiment_matrix.json",
    "sha256": "a9617975efee67663790d1e935ea43118a63505cff59b9df50463d21d342ae4d"
  },
  {
    "path": "research/license_register.json",
    "sha256": "a928de76ebe95532073af998a25f01076562eae09206836489a531dfeabcb3f7"
  },
  {
    "path": ".agents/config/agent_registry.yaml",
    "sha256": "4f2a100684813708fd802346956b8887ba6b51d5ddb9608cb3483967b977e276"
  }
]
```

## Transition Review Requirement

```json
{
  "path": ".agents/reports/waves/03_audit.json",
  "required_status": "approved",
  "must_bind": [
    "full archive",
    "concise handoff",
    "source state",
    "all next-wave context hashes"
  ]
}
```

## Tasks

```json
[
  {
    "id": "A021",
    "agent_id": "021",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A021.report",
    "report_sha256": "827a86a1fba5b464ea8340e3e8bb4384255786fe2c286408cabe805bf60f168b",
    "execution_kind": "independent_agent",
    "summary": "Original local-artifact acquisition requires explicit opt-in, approved provenance and exact hash/size; external acquisition remains blocked; safe archive validation does not extract."
  },
  {
    "id": "A022",
    "agent_id": "022",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A022.report",
    "report_sha256": "d941a0326d1a6e28d18aa993d5e69d8afd3671bdb4a12b7909bc2560a087431d",
    "execution_kind": "independent_agent",
    "summary": "Full SampleRecord-v1 manifest validation and canonical array hashing enforce rights, stable source identity and split separation. Array references are validated by the loader at use time."
  },
  {
    "id": "A023",
    "agent_id": "023",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A023.report",
    "report_sha256": "661a7b2931415054a80de0234a824179612ed1f354c8ccbc1c6e55da3acd7421",
    "execution_kind": "independent_agent",
    "summary": "Native 2x/4x CHW linear-SDR pairing uses float64 nonoverlapping means of stored FP32 HR, then FP32 LR; top-left retained crop and bottom/right discard are explicit."
  },
  {
    "id": "A024",
    "agent_id": "024",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A024.report",
    "report_sha256": "f117f332fffe9ae33353068ff150e1dab0859b7682f85044049dbcb815be4fb3",
    "execution_kind": "independent_agent",
    "summary": "Original bounded spatial patterns and analytic orthographic translating scenes provide UV/depth/visibility ground truth. One immutable sequence source manifest covers every frame; temporal point sampling is a distinct protocol."
  },
  {
    "id": "A025",
    "agent_id": "025",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A025.report",
    "report_sha256": "58f6e58e38a07591717c242cbe395ca478e36cc177d568fe5f1f4937fd8c5fae",
    "execution_kind": "independent_agent",
    "summary": "Injected exact-hash array loading, aligned spatial/temporal transforms, collation and seeded workers preserve source lineage. Temporal crop requires matching prior crop geometry and rescales normalized UV vectors."
  },
  {
    "id": "A026",
    "agent_id": "026",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A026.report",
    "report_sha256": "1f304eab969872d7fad03db9e0287dcffc6e4426a738c2ba4c98849e8c6c8c7d",
    "execution_kind": "independent_agent",
    "summary": "Bounded CPU FP32 MSE engine performs real updates, weights accumulated microbatches by target element count, and records actual returned optimizer steps even after callback/deadline failure."
  },
  {
    "id": "A027",
    "agent_id": "027",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A027.report",
    "report_sha256": "ce0764af3a55cbaf5c116a822269065fa33afc93b886c4a1ba82283e4a97640b",
    "execution_kind": "independent_agent",
    "summary": "Atomic bounded pickle-free checkpoints validate embedded manifest/config/source identities and serialize CPU model/optimizer/scheduler/RNG plus a mid-batch data cursor. Exact deterministic control/repeat/resume is tested."
  },
  {
    "id": "A028",
    "agent_id": "028",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A028.report",
    "report_sha256": "ee51d48a351106cf387642a7853a1e38dbf58fbca2a549c95873f3b64dd3179d",
    "execution_kind": "independent_agent",
    "summary": "Append-only local planned/running/terminal records bind actual step counts, immutable measurements, parent checkpoint identity, source/config/manifest identities and measured clock domains."
  },
  {
    "id": "A029",
    "agent_id": "029",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A029.report",
    "report_sha256": "5c8bc06a1565e2437f7a7ab93efed112f43d22d06d38085899c23ce3e224f8e7",
    "execution_kind": "independent_agent",
    "summary": "CPU-only global seeding and observed deterministic/thread controls work across fresh repeated runs. Oversized thread counts reject before mutation. Only the CPU preset is enabled; hypothetical GPU memory figures remain disabled and explicitly unmeasured."
  },
  {
    "id": "A030",
    "agent_id": "030",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A030.report",
    "report_sha256": "059a579235d188e2df803cb7646a49daa7138e70883da3fb06cfe9cbc380c82f",
    "execution_kind": "independent_agent",
    "summary": "Clean original-data P0 composes every A021-A029 public API: exactly12 scalar SGD updates, identical control/repeat/2+2 resume parameters/optimizer/RNG/cursor, unchanged parent history, exact source/protocol/config/manifest checks and eight negative controls. Root reproduction and wave transition review remain separately recorded."
  }
]
```

## Context Selection

Complete concise handoff and AGENTS.md are included without truncation. Full evidence and task-specific source are hash-linked references for targeted reading under unchanged 32,768-byte / 8,000-estimated-token caps.

## Campaign Boundaries

```json
{
  "original_created_at": "2026-12-01T20:03:06.097869+00:00",
  "resource_policy": {
    "agent_timeout_seconds": 1800,
    "max_attempts_per_task": 2,
    "max_campaign_api_cost_usd": 0,
    "max_campaign_compute_seconds": 14400,
    "max_campaign_gpu_cost_usd": 0,
    "max_campaign_gpu_seconds": 0,
    "max_campaign_tasks": 100,
    "max_campaign_tokens": 200000,
    "max_campaign_wall_seconds": 43200,
    "max_command_output_bytes": 65536,
    "max_concurrent_agents": 3,
    "schema_version": 1
  },
  "resource_policy_sha256": "4503ad12ee8ad394fc581d892780b576536d403301a15918ccae26c79090bd8c",
  "accounting": "Owned-local process ledger does not measure manual/external worker/session tokens, compute or billing; those totals are unknown."
}
```

## Current Architecture

```json
{
  "data": "src/repixel/data: acquisition, manifests, degradation, synthetic, dataset and augmentation.",
  "training": "src/repixel/training: bounded injected engine, explicit pickle-free checkpoints, immutable local tracking and observed CPU reproducibility controls; frozen P0 composes all public data/training APIs.",
  "native": "Existing CPU buffer-layout validation only. Native neural/Vulkan inference and renderer remain future waves.",
  "governance": "Canonical report-bound state and three concurrent independent workers; no automated provider or recurring execution. Main-only reviewed publication."
}
```

## Critical Interfaces

```json
[
  "train_steps(model, optimizer, batches, *, config, start_step=0, stop_requested, on_step): config exactly device,precision,loss,batch_size,accumulation_steps,max_steps,max_wall_seconds. max_steps is absolute. CPU/fp32/mse only. Callback after committed updates; final result may contain an update omitted from callbacks.",
  "save_checkpoint(path,payload)->SHA256(body), not whole-file SHA. load_checkpoint(path,*,expected_config_hash,expected_manifest_hash)->payload has no restore side effects. Required config and full manifest hash uses canonical compact sorted UTF8 JSON, ensure_ascii=False, allow_nan=False, no newline.",
  "Checkpoint data_cursor={batch_index,sample_offset}; restore constructed model/optimizer/scheduler, reconstruct input cursor, then restore global Python/legacy NumPy/CPU Torch RNG. Save only at an optimizer boundary with no pending gradients.",
  "start_run({**engine_config,tracking_dir:local_path},provenance)->absolute run directory. append_event(run_id,{status:running}), then engine step callbacks. Save checkpoint before finish_run(run_id,{**engine_result,checkpoint_hash:digest}). A resumed child requires terminal parent, unchanged identities and exact parent actual step.",
  "Sample arrays CHW, batches NCHW. Render/output extents are [W,H], viewport origin [x,y], but crop/degradation sizes are [H,W] and crop origins [y,x]. Canonical content hash is sorted compact {dtype,shape} JSON + LF + C-order raw bytes.",
  "Runtime transforms retain original storage_refs and source provenance; transformed tensors are not silently rehashed as acquired source records. The injected loader owns safe filesystem resolution."
]
```

## Selected Contract

```json
{
  "name": "ReplicateResidual-SDR-v1",
  "source": "research/implementation_spec.md and configs/research/experiment_matrix.json",
  "plain": "Plain24-R: replication-padded Conv3->24/ReLU, Conv24->24/ReLU, Conv24->24/ReLU, Conv24->3s^2, PixelShuffle(s), add identical half-pixel bilinear RGB baseline. Params 13692 at2x and21504 at4x.",
  "residual": "Res16x3-R: linear Conv3->16 stem; three independent f+0.1*Conv16->16(ReLU(Conv16->16(f))) blocks; Conv16->3s^2 head; shuffle and add same baseline. No stem ReLU, normalization, dropout or post-add activation. Params16108/21328.",
  "initialization": "Each learned3x3 uses replication padding1, stride1,dilation1,groups1,bias. Non-head weights Normal(0,sqrt(2/(9*Cin))), biases0. Head weights/biases0. Initial prediction is exactly baseline; first update has zero trunk gradient, so verify head updates before expecting trunk gradients.",
  "geometry": "FP32 RGB linearSDR inputs0..1; predictions remain unclipped for loss/metrics. Native scales2or4. Bilinear input coordinate (output_index+0.5)/scale-0.5 with edge clamping and align_corners=False.",
  "temporal": "Backward jitter-free normalized UV; previous raw coordinates subtract previous jitter, output history never subtracts jitter twice. Positive axial depth meters and predicted previous-view depth are distinct. Validate every positive-weight interpolation tap and reset conservatively. HDR and useful game-quality evidence remain deferred."
}
```

## Carry Forward Instructions

```json
[
  "Read complete AGENTS.md and this concise handoff; inspect exact assigned registry scope and acceptance criteria plus linked full reports/source as needed.",
  "Keep optional Torch tests safe in the lightweight profile; genuine CPU-neural CI must execute them. Skips must identify the specific unavailable dependency or capability.",
  "Every assignment needs a genuinely distinct spawned worker and a report-bound independent review. Same-worker follow-ups are not extra agents; registration/dispatch is not acceptance.",
  "Current owner continuation authorizes bounded original-data CPU implementation checks for A021-A100. Historical research proposal-only text is retained; paid API, external datasets/weights, GPU jobs and expensive training remain unapproved.",
  "Do not claim useful image quality from tiny CPU plumbing checks. Keep hardware-unavailable results explicit and separate from measured CPU results. Preserve unknown external/session usage as unknown.",
  "Use detached worktrees, commit only scoped files, coordinate shared APIs before coding, and let the coordinator integrate/review on main. Run scoped meaningful tests and Ruff check+format before reporting."
]
```

## Performance Limitations

```json
[
  "No learned RePixel architecture, useful-quality checkpoint, complete neural inference pipeline, real GPU execution, real-time performance, renderer or game integration is accepted at Wave3.",
  "Local execution host is Debian13, Python3.12.16, Torch2.15.0+cpu. Ubuntu24.04 is the CI target. Exact reproducibility is same-environment only.",
  "AF_UNIX tensor FD sharing is denied in the local sandbox. The narrowly guarded tensor transport test remains active on capable CI hosts; actual two-worker NumPy IPC is locally tested.",
  "Checkpoint integrity is not authentication; caller validates approved protocol and source asset bytes. Custom RNGs, worker prefetch and partially accumulated gradients are not resumable.",
  "Temporal synthetic scenes use opaque analytic orthographic primitives with exposure1. They are not representative game footage or HDR evidence.",
  "Frozen P0 requires a clean git checkout and emits full source-bound evidence. Each invocation is exactly12 scalar updates; separate root/CI reproductions are separate invocations. Constant LR and momentum-zero SGD limit its coverage."
]
```

## Build And Test Status

```json
{
  "local_source_commit": "ead1e4910fdcd109a2d0b39816732f3280c454cd",
  "local_cpu": "340 tests and753 subtests passed in30.91s; one narrowly guarded AF_UNIX tensor-FD sharing skip; one inherited anyio pytest deprecation warning.",
  "governance": "145 tests passed with python3 -S in9.857s; all repository gates and111-file Ruff lint/format checks pass.",
  "P0": "Root independent reproduction:12 actual updates; exact model/optimizer/RNG/cursor and prediction agreement;4.035200045s supervisor wall;338976768bytes child peakRSS;957014bytes retained before cleanup,0after. Worker first invocation independently passed.",
  "hosted": "Prior accepted29 source06b18bb passed Ubuntu24.04 run46775810546:339 tests,753subtests,only optionaljsonschema skipped; actual Torch tensor multiprocessing ran. New A030 hostedCI is pending and cannot inherit that result.",
  "native": "Native buffer-layout source unchanged in this wave; earlier actual CMake/CTest2of2 evidence remains prior-source evidence. No new native/GPU processing or timings claimed.",
  "evidence": ".agents/reports/audits/continuation-30-checks.json"
}
```

## Failed Current Assignments

```json
[]
```

## Attempted Unsuccessfully

```json
[
  "An initial synthetic sequence draft changed source-manifest identity per frame; corrected before A024 acceptance and tested as one combined manifest.",
  "Local Torch tensor FD transport was blocked by AF_UNIX permissions; the explicit capability skip remained local, while actual hosted two-worker tensor transport later passed.",
  "Early continuation CI failed formatting; source was formatted with AST-equality evidence and the unchanged gates subsequently passed.",
  "A029 initial report used mappings where repository validators require lists; corrected in a report-only commit before acceptance, preserving identical tested implementation hashes."
]
```

## Repository Structure

```json
[
  "src/repixel/data",
  "src/repixel/training",
  "datasets",
  "configs",
  "tests",
  ".agents/orchestration",
  ".agents/reports",
  "runtime",
  "sdk"
]
```

## Project Maturity

```json
{
  "governance": "Narrow trusted-local tested prototype from accepted Wave1.",
  "data_and_cpu_training": "Narrow tested CPU plumbing prototype: full original-data acquisition/loading/training/checkpoint/lineage flow and negative controls pass; no useful neural quality or production-readiness claim.",
  "spatial_models": "Research accepted, complete learned model implementation pending Wave4.",
  "temporal_reconstruction": "Research and analytic fixtures only; reconstruction implementation pending Wave6.",
  "gpu_inference_and_renderer": "Not implemented at Wave3; no available-hardware performance claim."
}
```

## New Engineering Requirements

```json
[
  "Agree shared A033 shuffle/bilinear helper and model construction/config APIs before parallel A031/A032 integration.",
  "Keep dataset/source/config/protocol/checkpoint identities in composed training/inference and fair benchmarks.",
  "Expose every unavailable optional dependency or hardware capability; no implicit weights or fallback model substitution.",
  "The current A026 selected engine supports MSE only. S1 is a separately deferred L1 experiment; a MSE plumbing run must not be labeled S1 or used to claim its promotion screen passed."
]
```

## Unresolved Defects

```json
[]
```

## Risks And Technical Debt

```json
[
  "External/session usage is unmeasured and not represented by owned-local charges.",
  "Tracker verifies the full chain on every append: bounded linear work per operation, potentially quadratic total; absolute run IDs are not relocatable.",
  "Checkpoint and tracker checksums bind integrity, not an authenticated origin or truth of measurements.",
  "No representative game imagery, useful-quality model, real GPU execution or performance evidence."
]
```

## Lessons Learned

```json
[
  "Immutable acquisition source identity covers an entire generated temporal sequence; per-frame content identity is separate.",
  "A full manifest hash is not a hash of source_hashes, and checkpoint body identity is not whole-file SHA256.",
  "Actual platform capability checks must explain skips; a green conditional CI job alone is not proof its optional test stage ran.",
  "Configure CPU runtime before constructing run objects, then restore saved RNG after deterministic reconstruction on resume."
]
```

## Recommended Architectural Changes

```json
[
  "Compose accepted public modules through small explicit adapters instead of embedding hidden storage/tracking in the core training loop.",
  "Share exact interpolation/phase helpers across selected spatial models and keep initialization/protocol identity serialized.",
  "Future adapters must bind model architecture and full run configuration explicitly. A028 semantic configuration currently hashes only seven engine fields. If checkpoint config expands to a versioned full run configuration, record its separate hash among tracker source identities and document the two hash scopes; do not claim an engine-only hash identifies a model."
]
```

## Source Publication

Exact reviewed local file trees are published via GitHub Git Data API. Local worker SHA identities map to accessible public commits and verified per-file blobs in continuation-publications.json; no branch other than main is created.

## Planned Initial Dispatch Order

```json
[
  "A033",
  "A034",
  "A035"
]
```
