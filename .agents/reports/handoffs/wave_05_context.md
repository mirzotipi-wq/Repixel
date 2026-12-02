# Wave 05 handoff

Status: **ready_for_review**. All ten assignments accepted; independent transition approval still required.

## Generated At

2026-12-02T04:43:42.945198+00:00

## Campaign Id

repixel-campaign-001

## Source State Revision

126

## Ready For Completion

True

## Blockers

```json
[]
```

## Completed

```json
[
  "A041",
  "A042",
  "A043",
  "A044",
  "A045",
  "A046",
  "A047",
  "A048",
  "A049",
  "A050"
]
```

## Partially Completed

```json
[]
```

## Next Wave Plan Requires Review

True

## Source Bindings

```json
[
  {
    "path": ".agents/reports/handoffs/wave_05.json",
    "sha256": "539ea856b36eb3bfd46a4b7db85f415837b0f498d404dfde543776a2b68c72e0",
    "bytes": 258499
  },
  {
    "path": ".agents/reports/handoffs/wave_05.md",
    "sha256": "cbe65fee199eed0ed056c5108b69a8434f7ef7fdea3ce72c557d856eb54bdd07",
    "bytes": 252170
  },
  {
    "path": ".agents/reports/handoffs/wave_05_state.json",
    "sha256": "19863a86e8a31c45e59d69c30a7bba66a7ed96b47da408e6dfc2a174508882d6",
    "bytes": 6216465
  }
]
```

## Tasks

```json
[
  {
    "id": "A041",
    "agent_id": "041",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A041.report",
    "title": "Residual dense SR candidate",
    "report_sha256": "f08b9b40615910cbf2d0381d099503da6c830af232137dd4a6c0969e064e142b",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A041/review"
  },
  {
    "id": "A042",
    "agent_id": "042",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A042.report",
    "title": "Lightweight attention candidate",
    "report_sha256": "145b61902ad507604f4ad85f33d3112283bb89fbb80892977566ed6975347983",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A042/review"
  },
  {
    "id": "A043",
    "agent_id": "043",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A043.report",
    "title": "Windowed transformer candidate",
    "report_sha256": "723050b679055105557f50a7067636eacf17580aa09cfa71ce8d36ac8f1f1579",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A043/review"
  },
  {
    "id": "A044",
    "agent_id": "044",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A044.report",
    "title": "Multiscale feature fusion",
    "report_sha256": "8b5061991b9da7f1028fd49a0104fb08d1f31e2b7b0d3f116aebe8ca4ee844e4",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A044/review"
  },
  {
    "id": "A045",
    "agent_id": "045",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A045.report",
    "title": "Perceptual loss ablations",
    "report_sha256": "84935b7b08a2e202cc80ae46066d69198561998be0aa4c5d51a5f79dde5c24c7",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A045/review"
  },
  {
    "id": "A046",
    "agent_id": "046",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A046.report",
    "title": "Edge-aware objectives and evaluation",
    "report_sha256": "069d1843526b4dba7fcabd7dc06ec91cd6abaac259177129a29f87795ac35471",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A046/review"
  },
  {
    "id": "A047",
    "agent_id": "047",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A047.report",
    "title": "Artifact detection and mitigation",
    "report_sha256": "b91e829eb7daf88043ec462d7b1822adaa7398a27e838e41c9baf76486791c59",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A047/review"
  },
  {
    "id": "A048",
    "agent_id": "048",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A048.report",
    "title": "Bounded architecture search",
    "report_sha256": "71e77d48882fde05d6abd2c3d81d0bc0f05046569a6936d78226a4a76ab12ba5",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A048/review"
  },
  {
    "id": "A049",
    "agent_id": "049",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A049.report",
    "title": "Architecture comparison and promotion",
    "report_sha256": "cbf7751bde8dda764a689c687c26426865e141303b025a421b8a556970b5aa81",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A049/review"
  },
  {
    "id": "A050",
    "agent_id": "050",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A050.report",
    "title": "Advanced architecture evidence audit",
    "report_sha256": "1cf2ff189a5267a9344f0ef4965d79f9362be77de737d644162661a0c82bcf03",
    "acceptance_review": ".agents/reports/handoffs/wave_05_state.json#tasks/A050/review"
  }
]
```

## Prioritized Next Assignments

```json
[
  {
    "id": "A051",
    "agent_id": "051",
    "title": "Temporal state and accumulation",
    "objective": "Implement temporal state lifecycle and previous-frame accumulation.",
    "scope": [
      "src/repixel/temporal/state.py",
      "src/repixel/temporal/accumulation.py",
      "tests/test_temporal_state.py",
      ".agents/reports/agents/051.json",
      ".agents/reports/agents/051.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050"
    ],
    "acceptance_criteria": [
      "Tests cover initialization, reset, resize, cuts and invalid history.",
      "Confidence is recorded and incompatible frame history cannot be reused silently."
    ]
  },
  {
    "id": "A052",
    "agent_id": "052",
    "title": "Motion-vector reprojection",
    "objective": "Implement reprojection with documented units, direction and sample coordinates.",
    "scope": [
      "src/repixel/temporal/reprojection.py",
      "tests/test_reprojection.py",
      ".agents/reports/agents/052.json",
      ".agents/reports/agents/052.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050"
    ],
    "acceptance_criteria": [
      "Known integer and subpixel translations verify outputs.",
      "Invalid vectors, borders and out-of-bounds history have tests."
    ]
  },
  {
    "id": "A053",
    "agent_id": "053",
    "title": "Optional flow adapter",
    "objective": "Provide licensed optional flow and confidence when engine vectors are absent.",
    "scope": [
      "src/repixel/temporal/optical_flow.py",
      "tests/test_optical_flow.py",
      "research/flow_integration.md",
      ".agents/reports/agents/053.json",
      ".agents/reports/agents/053.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050"
    ],
    "acceptance_criteria": [
      "Synthetic translation tests measure error or explicitly report unavailable capability.",
      "No implicit weight downloads occur and low-confidence flow is rejected."
    ]
  },
  {
    "id": "A054",
    "agent_id": "054",
    "title": "Depth-aware history rejection",
    "objective": "Implement motion/depth rejection for newly visible surfaces.",
    "scope": [
      "src/repixel/temporal/rejection.py",
      "tests/test_history_rejection.py",
      ".agents/reports/agents/054.json",
      ".agents/reports/agents/054.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050"
    ],
    "acceptance_criteria": [
      "Occlusion fixtures verify accepted and rejected history masks.",
      "Thresholds state units and missing or invalid depth behavior."
    ]
  },
  {
    "id": "A055",
    "agent_id": "055",
    "title": "Ghosting suppression and clipping",
    "objective": "Implement history clipping or confidence weighting against stale trails.",
    "scope": [
      "src/repixel/temporal/ghosting.py",
      "tests/test_ghosting.py",
      ".agents/reports/agents/055.json",
      ".agents/reports/agents/055.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050"
    ],
    "acceptance_criteria": [
      "Moving contrast fixtures quantify ghosting changes with fixed settings.",
      "Tests disclose detail-loss and flicker tradeoffs."
    ]
  },
  {
    "id": "A056",
    "agent_id": "056",
    "title": "Jitter and temporal anti-aliasing",
    "objective": "Implement deterministic jitter and jitter-aware temporal anti-aliasing.",
    "scope": [
      "src/repixel/temporal/jitter.py",
      "src/repixel/temporal/antialiasing.py",
      "tests/test_temporal_jitter.py",
      ".agents/reports/agents/056.json",
      ".agents/reports/agents/056.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050"
    ],
    "acceptance_criteria": [
      "Tests verify bounds, repeatability and correct jitter removal from reprojection.",
      "Static and moving edge cases measure aliasing and stability."
    ]
  },
  {
    "id": "A057",
    "agent_id": "057",
    "title": "Temporal neural prototype",
    "objective": "Fuse current features, valid history and depth in a trainable prototype.",
    "scope": [
      "src/repixel/models/temporal/reconstruction.py",
      "configs/models/temporal.json",
      "tests/test_temporal_model.py",
      ".agents/reports/agents/057.json",
      ".agents/reports/agents/057.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050"
    ],
    "acceptance_criteria": [
      "2x forward/backward tests cover no history, disocclusion and finite output.",
      "Training/inference state contracts are documented without production claims."
    ]
  },
  {
    "id": "A058",
    "agent_id": "058",
    "title": "Motion sequences and artifact metrics",
    "objective": "Build sequence fixtures and flicker, ghosting and stability metrics.",
    "scope": [
      "src/repixel/evaluation/temporal_metrics.py",
      "benchmarks/temporal_sequences.py",
      "tests/test_temporal_metrics.py",
      ".agents/reports/agents/058.json",
      ".agents/reports/agents/058.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050"
    ],
    "acceptance_criteria": [
      "Metrics detect injected flicker/trails and preserve stable controls.",
      "Protocols record masks, motion, frame rate and preprocessing."
    ]
  },
  {
    "id": "A059",
    "agent_id": "059",
    "title": "Bounded temporal training and inference",
    "objective": "Integrate sequence training and inference using approved temporal components.",
    "scope": [
      "training/train_temporal.py",
      "inference/temporal.py",
      "tests/test_temporal_integration.py",
      ".agents/reports/agents/059.json",
      ".agents/reports/agents/059.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050",
      "A051",
      "A052",
      "A053",
      "A054",
      "A055",
      "A056",
      "A057",
      "A058"
    ],
    "acceptance_criteria": [
      "CPU smoke runs perform actual updates and checkpoint resumption.",
      "Scene cuts, resize and invalid history trigger tested resets."
    ]
  },
  {
    "id": "A060",
    "agent_id": "060",
    "title": "Temporal correctness and maturity audit",
    "objective": "Review temporal artifacts and unresolved reconstruction limitations independently.",
    "scope": [
      ".agents/reports/audits/wave_06_temporal.md",
      "evaluation/temporal_limitations.md",
      ".agents/reports/agents/060.json",
      ".agents/reports/agents/060.md"
    ],
    "dependencies": [
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049",
      "A050",
      "A051",
      "A052",
      "A053",
      "A054",
      "A055",
      "A056",
      "A057",
      "A058",
      "A059"
    ],
    "acceptance_criteria": [
      "Actual tests cover motion, disocclusion, jitter and exposure failures.",
      "Production readiness remains blocked without representative quality/stability evidence."
    ]
  }
]
```

## Resource Policy

```json
{
  "agent_timeout_seconds": 1800,
  "max_attempts_per_task": 2,
  "max_campaign_api_cost_usd": 0,
  "max_campaign_compute_seconds": 28800,
  "max_campaign_gpu_cost_usd": 0,
  "max_campaign_gpu_seconds": 0,
  "max_campaign_tasks": 100,
  "max_campaign_tokens": 200000,
  "max_campaign_wall_seconds": 86400,
  "max_command_output_bytes": 65536,
  "max_concurrent_agents": 3,
  "schema_version": 1
}
```

## Original Clock

```json
{
  "boot_id": "ed8d93f0-b0b7-4b1d-9455-c2a1b6567e02",
  "monotonic_seconds": 4291.572965538,
  "wall_seconds": 1796158816.5614464
}
```

## Resource Accounting

Manual/external session usage unknown; existing owned-local accounting remains unchanged.

## Carry Forward Instructions

```json
[
  "Read AGENTS.md and assigned registry scope. Root owns canonical state and integration; detached worktrees only, main-only publication.",
  "All source-bound evidence retains original source and environment; report all actual tests, skips and limitations. Never equate acceptance with quality or production maturity.",
  "No paid APIs, external model/data downloads or GPU jobs. Use bounded original-data CPU and explicitly identified software-driver tests.",
  "Submit all report schema fields as their declared types; render Markdown with scripts/report_assignment.py; independent review is required.",
  "Maintain current clock, attempts and accounting; no unreviewed policy changes. Context caps remain32768bytes/8000estimatedtokens."
]
```

## Current Architecture

```json
{
  "spatial": "Selected Plain24-R/Res16x3-R CPU training and full/tiled inference remain unchanged. Four additional experimental model families and bounded original-data studies are independently accepted; diagnostic comparisons do not promote a model.",
  "temporal": "Wave6 implements the already accepted research contracts with original analytic temporal fixtures. See research/temporal_reconstruction.md, research/implementation_spec.md, src/repixel/data/synthetic.py and the source-bound session_d483_interface_plan.json.",
  "native": "Existing native runtime validates image layouts; separate later assignments implement actual operators and dispatch. Task-local CPU software Vulkan readiness is separately recorded, not physical GPU capability."
}
```

## Critical Interfaces

```json
[
  "Canonical motion is backward_uv=u_previous-u_current in normalized jitter-free UV, on current raw samples. Pixel vectors require an explicit producer-dimension adapter. Histories live on the unjittered output grid.",
  "For output-center UV u: current raw index=R*u-J-0.5; choose auxiliary fields at clamped nearest current raw sample. Previous output history index=O_previous*(u+backward_uv)-0.5 with no second jitter. Raw previous-frame lookup is a distinct formula.",
  "Every positive-weight history tap must be in bounds, valid, finite and compatible. Zero-weight out-of-bounds neighbors at exact centers do not invalidate support. No history clamping or partial-support renormalization.",
  "Compare old axial depth with predicted previous-view depth z_pred_prev_m, both meters, threshold=max(0.001m,0.01*predicted). Never substitute current depth. Missing required depth or geometry explicitly falls back to current-only reconstruction.",
  "A051 owns bounded snapshot history/state validation/lifecycle and pure accumulation; A052 owns HistoryWarp and per-tap geometry; A054 applies identity/depth rejection; A056 composes the deterministic TAA reference. Coordinate exact signatures before import; do not duplicate competing state types.",
  "A057 is a stateless trainable CPU FP32 2x fusion model consuming aligned valid history, depth and masks. A059 owns external recurrent state, sequence training/inference and checkpoint cursor/replay semantics. Avoid hidden persistent state inside the neural module.",
  "Existing temporal fixtures use analytic point sampling under SyntheticTemporal-LinearSDR-v1, unlike spatial exact-box-mean pairs. Temporal training needs its own named recipe, original sequence provenance and source-disjoint splits; never relabel the spatial adapter.",
  "Reset incompatible sequence, cuts, frame gaps, render/output/viewport changes, projection discontinuity and color-profile changes. Preserve valid jitter transitions. Malformed input must not partially mutate history; invalid history contributes no NaN through zero-weight arithmetic.",
  "Same-environment actual optimizer updates and uninterrupted/resumed final-state equality are required for temporal training. Existing safe pickle-free checkpoint primitives may be reused with complete config, data, source and sequence-state identities. No implicit weight download or useful-quality claim.",
  "FrameRecord-v1 is an unbatched dict with frame_schema_id/protocol_id, reset_reason str or null, viewport origin/size and projection dict. Surface ID zero is valid. Existing backward_uv + z_pred_prev_m + explicit masks are a supported equivalent correspondence path; do not invent mandatory camera_cut, motion_valid, transform or device/context fields absent from generated frames. Extents/jitter are W,H/x,y; arrays remain C,H,W."
]
```

## Implementation Order

```json
[
  "First A051/A052/A053; coordinate state and reprojection APIs immediately.",
  "Then A054/A055/A058; next A056/A057; integrate A059 after its real components pass; finish independent A060 audit.",
  "These within-wave batches are planning guidance. Every assignment needs actual dispatch, scoped source/test/report evidence and distinct review; the next wave requires separate transition approval."
]
```

## Review And Environment References

```json
[
  ".agents/reports/audits/session_d483_interface_plan.json",
  ".agents/reports/audits/session_d483_baseline48.json",
  ".agents/reports/benchmarks/session_d483_environment.json",
  ".agents/reports/dispatch/session_d483_80.json"
]
```
