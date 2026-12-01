# Wave 02 handoff

Status: **ready_for_review**. All ten research assignments are independently accepted. This is research exit readiness, not permission to ignore the live resource cap or the separate transition review.

## Generated At

2026-12-01T21:58:30.578460+00:00

## Campaign Id

repixel-campaign-001

## Source State Revision

44

## Ready For Completion

True

## Blockers

```json
[]
```

## Full Evidence

```json
{
  "path": ".agents/reports/handoffs/wave_02.json",
  "sha256": "aca1fd1586dfc9a913fbe290e06c8c502fb5e62221dc06040bc07bb361b6c1d0",
  "bytes": 153181
}
```

## Source State

```json
{
  "path": ".agents/reports/handoffs/wave_02_state.json",
  "revision": 44,
  "canonical_sha256": "83f96c5ee7187644263c0ca0168aa2d97f8e8476eb2582216b55e3f3c4ad5ccc",
  "file_sha256": "08adab6b204ed61f8b3737d1c2de43973d8e6c6ced7b74676f89e8978eca8d1d"
}
```

## Transition Review Requirement

```json
{
  "path": ".agents/reports/waves/02_audit.json",
  "field": "transition_review",
  "required_status": "approved",
  "must_bind": [
    "full archive",
    "complete concise handoff",
    "all A021-A030 context hashes"
  ],
  "additional_gate": "Live campaign must have authorized remaining budget; exhaustion is not cured by resume or new state."
}
```

## Tasks

```json
[
  {
    "id": "A011",
    "agent_id": "011",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A011.report",
    "report_sha256": "b855d965053f0a14c650425c40d119b55d906562d4a6c25fad0a56015430f054",
    "execution_kind": "independent_agent",
    "summary": "Exact 2x/4x half-pixel coordinates, spatial edge replication, crop origin, linear-sRGB SDR and explicit block-average synthetic degradation; rational/float fixtures checked."
  },
  {
    "id": "A012",
    "agent_id": "012",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A012.report",
    "report_sha256": "9999161de9c86771b05e09ddf94b5678289d10dba7f04d129824907a43b7bbdb",
    "execution_kind": "independent_agent",
    "summary": "Two original small native-scale candidates: Plain24 (13692/21504 parameters) and Res16x3 (16108/21328). Counted layers, MACs and named tensors; no model instantiated or trained."
  },
  {
    "id": "A013",
    "agent_id": "013",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A013.report",
    "report_sha256": "81a9e80fedf75bb8d366ddeecbad9a375b21953d3861be8f50ba3be7c205c701",
    "execution_kind": "independent_agent",
    "summary": "Exact pixel-shuffle mapping, ICNR conv-then-nearest identity and artifact controls; 240 index values and 240 one-hot CPU checks. Far-edge prose error corrected before acceptance with extra assertions."
  },
  {
    "id": "A014",
    "agent_id": "014",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A014.report",
    "report_sha256": "0aa8dedf4b58a62c57d0ffdce6c134f0676e4f4084c6bc8561799f9810e29b57",
    "execution_kind": "independent_agent",
    "summary": "Three-resolution attention MAC/storage estimates and finite comparison proposals. Materialized global attention excluded; window/channel feature storage can exceed caps. No latency or quality measurement."
  },
  {
    "id": "A015",
    "agent_id": "015",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A015.report",
    "report_sha256": "becc1f5b8da2272a87ada80cf6eb4eee569950635abaa99cf7ef31a25069f0ef",
    "execution_kind": "independent_agent",
    "summary": "Backward jitter-free normalized UV motion; separate raw/current/unjittered-history equations, per-tap validity, previous-view axial depth, exposure normalization and conservative resets; 32 rational checks."
  },
  {
    "id": "A016",
    "agent_id": "016",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A016.report",
    "report_sha256": "e8438a68223f4114d5cc404ab3d0849e3238437c90492a28c2492576a47221e7",
    "execution_kind": "independent_agent",
    "summary": "Engine vectors versus image-flow assumptions, occlusion/brightness/ambiguity counterexamples and fixed-mask aliasing/flicker/ghosting protocols; eight scalar fixture groups."
  },
  {
    "id": "A017",
    "agent_id": "017",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A017.report",
    "report_sha256": "66bc3e9ba62fd3cc18cc69e56e99073767e9307ef3bb432d22e356049fd390a5",
    "execution_kind": "independent_agent",
    "summary": "Depth, exposure and HDR equations and original numerical fixtures; consult accepted hdr_depth specification for exact finite/infinite/reversed-depth and negative-color policy."
  },
  {
    "id": "A018",
    "agent_id": "018",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A018.report",
    "report_sha256": "660efb529be931d6bac74ea2887ff2e5243fe808432a0aee7fabeef779b24663",
    "execution_kind": "independent_agent",
    "summary": "Artifact-specific primary-source license evidence and bounded reading/incorporation decisions; external acquisition remains subject to exact approved artifact/version/hash and attribution."
  },
  {
    "id": "A019",
    "agent_id": "019",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A019.report",
    "report_sha256": "1cb9bb669c05b075ffb9b80f937644815c9eba716d06ed7cb072ffa2a8c33ee8",
    "execution_kind": "independent_agent",
    "summary": "One reconciled implementation contract and finite experiment matrix; governs conflicting exploratory choices and maps prerequisites to A021-A030. Proposed experiments are not execution authorization."
  },
  {
    "id": "A020",
    "agent_id": "020",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A020.report",
    "report_sha256": "23bc43efdd7ea93c31171526d86095f1f45dc4b18fca16833724ab4c7baa1636",
    "execution_kind": "independent_agent",
    "summary": "Independent traceable review of every research specification, derivations, primary sources, license boundaries and reproducibility. See review_findings.json for exact dispositions and remaining limitations."
  }
]
```

## Completed

```json
[
  "A011",
  "A012",
  "A013",
  "A014",
  "A015",
  "A016",
  "A017",
  "A018",
  "A019",
  "A020"
]
```

## Partially Completed

```json
[]
```

## Failed Current Assignments

```json
[]
```

## Attempted Unsuccessfully

```json
[
  "A013 displayed final coordinate example was wrong although nearby operator fixtures passed; corrected before acceptance, original report retained.",
  "A014 draft table and both-scale profiling count were corrected on independent feedback. Root supplementary selectors produced two false failures; corrected harness and exact arithmetic passed.",
  "Runtime A015/A016 were created before canonical A012/A013 acceptance freed slots. Capacity rejection caused immediate pause, then canonical starts after review; timings and pre-pause work preserved.",
  "Some primary-source URLs returned403/503 or timed out; each report states inspected scope, alternate primary source or unresolved access. No full-paper reading inferred from abstracts."
]
```

## Current Architecture

```json
{
  "campaign": ".agents/orchestration: canonical StateStore + CLI, dependency/scope scheduler, report/review gates, explicit trusted local adapter, bounded context and handoffs.",
  "accounting": "Pinned JSON resource policy; durable reservations and settlements in canonical state. Local compute means summed elapsed owned-command time including cleanup. Manual/external worker usage remains unmeasured.",
  "recovery": "Pause/terminate persist cancellation for owned foreground runners; leases and boot/PID-start identities support explicit conservative orphan recovery without signaling saved PIDs.",
  "improvement": ".agents/improvement proposes evidence-based strategy/prompt changes with source/policy hashes and rollback records; no activation, provider, recursion or model-weight API.",
  "graphics": "src/repixel contains namespace/version only. C++17 static SDK validates CPU buffer layouts/capacities and reports neural/Vulkan capabilities false. No pixel processing.",
  "documentation": "Read ARCHITECTURE, DEVELOPMENT, SECURITY, PROJECT_STATUS and the source-linked audits for full contracts.",
  "research": "research/*.md plus references/*.json; A019 implementation_spec and experiment_matrix resolve exploratory alternatives. Embedded original arithmetic/operator snippets are evidence, not an application backend."
}
```

## Repository Structure

```json
[
  ".agents/config, orchestration, schemas, prompts, intelligence, improvement, state, reports, tests",
  ".github/workflows: Python/governance, native, manual dependency audit, manual release",
  "src/repixel: package namespace; runtime/src and sdk/include: buffer-only C ABI",
  "tests: reference/packaging/security/integration and native contracts; scripts: reports/scope/repository/audit validators",
  "requirements: exact base/build/dev/CPU Torch/audit profiles; third_party: license inventory; root docs: mission/architecture/status/continuation",
  "research: seven topic specifications, artifact license register, integrated experiment contract and independent review findings; configs/research: finite experiment matrix"
]
```

## Build And Test Status

```json
{
  "foundation": {
    "combined_python": {
      "tests": 173,
      "subtests": 221,
      "passed": true,
      "evidence": ".agents/reports/audits/coordinator-foundation-verification.json"
    },
    "independent_stdlib": {
      "tests": 145,
      "passed": true
    },
    "independent_native": {
      "ctest_passed": 2,
      "ctest_total": 2,
      "contract_checks": 41,
      "evidence": ".agents/reports/agents/010.json"
    },
    "lint_format_repository": "Passed;55 Python files formatted.",
    "advisory": "Actual online22-pin snapshot has no known advisories; strict completeness rechecked. Not a binary or vulnerability-free certification.",
    "hosted": "Python/governance succeeds at0926b522166272ee331b3d0cd47f84b6c8ce6433. Native succeeds atbe3c03f with unchanged native source. Optional neural/shader stages were skipped. Exact jobs: audits/hosted-ci-checkpoints.json."
  },
  "research": "Each report contains actual executed arithmetic or coverage checks and independent accepting review. A013 tiny CPU Torch operator fixtures passed; no training/model/quality/latency benchmark ran.",
  "hosted": "Foundation PR checkpoint7eaccc passed Ubuntu Python/governance and native workflows; neural and shader stages skipped. Exact current subsequent jobs: audits/hosted-ci-checkpoints.json."
}
```

## Project Maturity

```json
{
  "source": ".agents/state/capability_matrix.json",
  "source_sha256": "5b311d5af9b1eed30858c41e3991119f3b2da170484820e6951aa21e315a3b70",
  "ratings": [
    {
      "id": "campaign_state_and_reviews",
      "level": 4,
      "maturity": "Tested prototype"
    },
    {
      "id": "dependency_and_scope_scheduling",
      "level": 4,
      "maturity": "Tested prototype"
    },
    {
      "id": "bounded_context_and_handoffs",
      "level": 4,
      "maturity": "Tested prototype"
    },
    {
      "id": "owned_local_execution",
      "level": 4,
      "maturity": "Tested prototype"
    },
    {
      "id": "workflow_improvement_proposals",
      "level": 4,
      "maturity": "Tested prototype"
    },
    {
      "id": "linux_ci",
      "level": 4,
      "maturity": "Tested prototype"
    },
    {
      "id": "native_cpu_buffer_sdk",
      "level": 4,
      "maturity": "Tested prototype"
    },
    {
      "id": "dataset_pipeline",
      "level": 0,
      "maturity": "Not implemented"
    },
    {
      "id": "training_pipeline",
      "level": 0,
      "maturity": "Not implemented"
    },
    {
      "id": "spatial_neural_reconstruction",
      "level": 0,
      "maturity": "Not implemented"
    },
    {
      "id": "temporal_reconstruction",
      "level": 0,
      "maturity": "Not implemented"
    },
    {
      "id": "gpu_and_vulkan_inference",
      "level": 0,
      "maturity": "Not implemented"
    },
    {
      "id": "renderer_and_engine_integration",
      "level": 0,
      "maturity": "Not implemented"
    },
    {
      "id": "unattended_external_agent_service",
      "level": 0,
      "maturity": "Not implemented"
    }
  ],
  "rule": "Narrow engineering interfaces are tested prototypes; accepted research may be level1 only. Data/training/graphics backends remain unimplemented; no quality or hardware benchmark evidence."
}
```

## New Engineering Requirements

```json
[
  "Read A019 reconciled contract before coding; do not select incompatible A012/A013 padding or unrelated fixture protocols by library default.",
  "Freeze common sample schema, synthetic generator/source hashes, splits, metrics, loss/output conventions and finite owned budgets before runs.",
  "Treat current-source tests, arithmetic estimates, tiny operator checks, model correctness, quality and hardware performance as distinct evidence."
]
```

## Resolved Defects

```json
[
  "RSR013001 corrected coordinate example and unequal-compute comparison wording; authored evidence retained.",
  "Earlier foundation findings remain resolved in Wave1 records; research does not undo their protected gates."
]
```

## Unresolved Defects

```json
[]
```

## Performance And Resource Limits

```json
[
  "Pinned campaign maximum3600 wall seconds from its original anchor (2026-12-01T21:00:16.561446UTC), three concurrent assignments, two attempts per task, zero paid API/GPU budgets. Read live state; never extend/reset automatically.",
  "Local command ledger meters only owned run-local commands. Session/external token, compute and billing totals are unknown. Zero ledger spending is not zero total cost.",
  "No trained model, real images/weights acquired, inference engine, Vulkan shader, renderer, GPU measurement or real-time evidence. Paper results and calculated MAC/storage are not repository benchmarks.",
  "Most candidate protocols exceed what remains in this session. Experiment definitions do not reserve budget; each run requires preflight and stops at the stricter remaining cap."
]
```

## Dependency Relationships

```json
{
  "common_wave3_dependencies": [
    "A011",
    "A012",
    "A013",
    "A014",
    "A015",
    "A016",
    "A017",
    "A018",
    "A019",
    "A020"
  ],
  "within_wave3": "A021-A028 require all accepted A011-A020; A029 additionally requires021-028; A030 additionally requires021-029.",
  "scopes": "Registry exact write scopes and isolated worktrees; coordinator owns shared state/integration.",
  "main_branch": "Review branch only; direct main update was blocked by automatic approval review and requires explicit authorization."
}
```

## Risks And Technical Debt

```json
[
  "Synthetic fixtures establish narrow correctness, not natural-image or game quality; split by source/scene to prevent leakage.",
  "Motion from geometry does not imply visible or photometrically reusable history; depth/ID/masks and explicit exposure are required.",
  "A014 estimates omit allocator/backend workspaces; preflight and observed peaks are needed. Materialized global attention is disqualified.",
  "Source availability and licenses are dated observations. A paper license does not license associated code/data/weights, and current URL access does not identify a redistributable artifact.",
  "No provider automation or unattended campaign continuation. A separately reviewed policy migration is needed after exhaustion; changing files or creating another campaign is not a legitimate reset."
]
```

## Lessons Learned

```json
[
  "Check displayed examples independently from nearby tests.",
  "Reconcile shared coordinate/color/border contracts before implementing parallel modules.",
  "Accept completed workers before spawning successors so canonical and actual capacity agree.",
  "Keep errors and corrected evidence together; publication checkpoints protect against workspace loss."
]
```

## Recommended Architectural Changes

```json
[
  "Prioritize original CPU data/training/checkpoint plumbing and small spatial candidates; defer attention, estimated flow, HDR and hardware claims to explicit later experiments.",
  "Use the integrated A019 precedence rules and source-bound manifests; do not silently modify accepted research reports."
]
```

## Next Wave Plan Requires Review

True

## Prioritized Next Assignments

```json
[
  {
    "id": "A021",
    "agent_id": "021",
    "title": "Manifest-driven dataset acquisition",
    "scope": [
      "src/repixel/data/acquisition.py",
      "datasets/README.md",
      "tests/test_data_acquisition.py",
      ".agents/reports/agents/021.json",
      ".agents/reports/agents/021.md"
    ],
    "acceptance_criteria": [
      "Dry-run validation performs no network activity and downloads require opt-in.",
      "Tests reject checksum failures, unsafe archive paths and missing license metadata."
    ],
    "instructions": "Implement manifest-only dry run by default and explicit opt-in bounded acquisition; preserve A018 blocked decisions. No current remote dataset/weight approval.",
    "required_verification": "No-network dry run; checksum/length/redirect and unsafe archive rejection; no output escape or overwrite.",
    "additional_dependencies": []
  },
  {
    "id": "A022",
    "agent_id": "022",
    "title": "Dataset licensing and split manifests",
    "scope": [
      "datasets/manifests",
      "src/repixel/data/manifests.py",
      "tests/test_data_manifests.py",
      ".agents/reports/agents/022.json",
      ".agents/reports/agents/022.md"
    ],
    "acceptance_criteria": [
      "Every artifact requires source, license, attribution, checksum and split identity.",
      "Deterministic tests detect duplicate content and split leakage."
    ],
    "instructions": "Require source/license/attribution/sha256/split/scene identity; original procedural data first, source manifests immutable.",
    "required_verification": "Reject duplicate bytes and shared scene/source identities across splits; deterministic serialization and corrupt metadata.",
    "additional_dependencies": []
  },
  {
    "id": "A023",
    "agent_id": "023",
    "title": "Paired images and degradation models",
    "scope": [
      "src/repixel/data/degradation.py",
      "configs/data/degradation.json",
      "tests/test_degradation.py",
      ".agents/reports/agents/023.json",
      ".agents/reports/agents/023.md"
    ],
    "acceptance_criteria": [
      "2x and 4x fixtures preserve alignment and valid dimensions under explicit seeds.",
      "Samples record source, seed and degradation parameters."
    ],
    "instructions": "Implement A019 exact 2x/4x linear-light paired degradation and crop metadata; optional noise/blur must have named frozen parameters.",
    "required_verification": "Constants, impulses, odd/singleton shapes, checkerboards and exact HR/LR phase; fixed seeds and provenance.",
    "additional_dependencies": []
  },
  {
    "id": "A024",
    "agent_id": "024",
    "title": "Synthetic spatial and motion sequences",
    "scope": [
      "src/repixel/data/synthetic.py",
      "datasets/synthetic/README.md",
      "tests/test_synthetic_data.py",
      ".agents/reports/agents/024.json",
      ".agents/reports/agents/024.md"
    ],
    "acceptance_criteria": [
      "Fixtures cover textures, edges, occlusions and translating objects with exact ground truth.",
      "Seeded generation is reproducible and makes no equivalence claim to real game footage."
    ],
    "instructions": "Build bounded original spatial patterns and analytic temporal scenes with ground-truth visibility, IDs, UV backward vectors, depth and jitter.",
    "required_verification": "Exact translations, disocclusion, exposure and reset fixtures; deterministic hashes; no equivalence claim to real game footage.",
    "additional_dependencies": []
  },
  {
    "id": "A025",
    "agent_id": "025",
    "title": "Aligned augmentation and PyTorch loaders",
    "scope": [
      "src/repixel/data/dataset.py",
      "src/repixel/data/augmentation.py",
      "tests/test_dataset_loader.py",
      ".agents/reports/agents/025.json",
      ".agents/reports/agents/025.md"
    ],
    "acceptance_criteria": [
      "Transforms maintain HR/LR alignment and correctly transform motion vectors.",
      "CPU tests cover worker seeds, batches, corrupt inputs and missing optional dependencies."
    ],
    "instructions": "Use A019 common sample contract and aligned flips/rotations/crops; transform vector components and paired metadata together; optional CPU Torch only.",
    "required_verification": "Paired alignment at both scales, vector sign/axis transforms, worker seeds, invalid/corrupt samples and missing dependency behavior.",
    "additional_dependencies": []
  },
  {
    "id": "A026",
    "agent_id": "026",
    "title": "Training loop and precision modes",
    "scope": [
      "src/repixel/training/engine.py",
      "configs/training/base.json",
      "tests/test_training_engine.py",
      ".agents/reports/agents/026.json",
      ".agents/reports/agents/026.md"
    ],
    "acceptance_criteria": [
      "CPU smoke training performs real optimizer updates with finite loss.",
      "Batch and accumulation sizes are configurable and unsupported precision fails clearly."
    ],
    "instructions": "Implement bounded CPU training with real finite optimizer updates, accumulation/precision checks and explicit cancellation; no expensive/GPU run without authorization.",
    "required_verification": "Parameters actually change; nonfinite/shape/precision failure; accumulation equivalence and strict step/wall caps.",
    "additional_dependencies": []
  },
  {
    "id": "A027",
    "agent_id": "027",
    "title": "Atomic checkpoints and exact resumption",
    "scope": [
      "src/repixel/training/checkpoint.py",
      "tests/test_checkpoint.py",
      ".agents/reports/agents/027.json",
      ".agents/reports/agents/027.md"
    ],
    "acceptance_criteria": [
      "Interrupted writes retain the last valid checkpoint and corrupted files are rejected.",
      "Resumed CPU training matches an uninterrupted deterministic control within declared tolerance."
    ],
    "instructions": "Atomic versioned checkpoints include model/optimizer/scheduler/RNG/config/progress and provenance; treat untrusted pickle as unsafe.",
    "required_verification": "Interrupted write preserves old checkpoint; corruption/version mismatch rejects; deterministic interrupted versus uninterrupted control.",
    "additional_dependencies": []
  },
  {
    "id": "A028",
    "agent_id": "028",
    "title": "Local experiment evidence and lineage",
    "scope": [
      "src/repixel/training/tracking.py",
      "experiments/README.md",
      "tests/test_tracking.py",
      ".agents/reports/agents/028.json",
      ".agents/reports/agents/028.md"
    ],
    "acceptance_criteria": [
      "Records separate planned, running, failed and completed runs with actual step counts.",
      "Resume preserves lineage and immutable earlier measurements."
    ],
    "instructions": "Append local immutable run lineage with planned/running/failed/completed states, actual steps, source/data/config hashes and measured timing.",
    "required_verification": "Interrupted/resumed histories retain earlier measurements; unknown usage never becomes zero; malformed or fabricated completion rejects.",
    "additional_dependencies": []
  },
  {
    "id": "A029",
    "agent_id": "029",
    "title": "Training seeds and memory presets",
    "scope": [
      "src/repixel/training/reproducibility.py",
      "configs/training/resource_presets.json",
      "tests/test_reproducibility.py",
      "TRAINING.md",
      ".agents/reports/agents/029.json",
      ".agents/reports/agents/029.md"
    ],
    "acceptance_criteria": [
      "Two seeded CPU runs agree within declared tolerances and nondeterminism is disclosed.",
      "Memory estimates are labeled and expensive GPU training requires authorization."
    ],
    "instructions": "Integrate accepted A021-A028 through seeded controls and conservative memory presets; GPU figures stay labeled estimates.",
    "required_verification": "Two actual CPU seeded runs agree within declared tolerance; remaining resources preflight; preserve nondeterminism and failed runs.",
    "additional_dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028"
    ]
  },
  {
    "id": "A030",
    "agent_id": "030",
    "title": "Dataset and training acceptance audit",
    "scope": [
      ".agents/reports/audits/wave_03_data_training.md",
      "tests/test_training_integration.py",
      ".agents/reports/agents/030.json",
      ".agents/reports/agents/030.md"
    ],
    "acceptance_criteria": [
      "Synthetic end-to-end CPU training creates a valid checkpoint and traceable run record.",
      "License gaps, leakage and unverified hardware claims block acceptance."
    ],
    "instructions": "Independently audit a clean integrated checkout and license/split contracts; run small original-data CPU training, checkpoint, tracking and resumption.",
    "required_verification": "Actual optimizer steps, accepted checkpoint and lineage; leakage/license gaps/nonfinite outcomes block promotion; no GPU/quality extrapolation.",
    "additional_dependencies": [
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029"
    ]
  }
]
```

## Carry Forward Instructions

```json
[
  "Consume complete concise handoff and verify its transition hash; inspect linked full evidence and A019/A018 for task-specific requirements.",
  "Resource exhaustion blocks dispatch even when dependencies and research review pass.",
  "Preserve exact report/review/source hashes, actual command exits and failures; no fabricated agent/training/benchmark counts."
]
```

## Context Selection

Full concise handoff and complete AGENTS.md included. Full archive and research contracts are hash-linked references for targeted inspection; no included source is truncated and no context caps increase.

## Selected Contract

```json
{
  "name": "ReplicateResidual-SDR-v1",
  "spec_path": "research/implementation_spec.md",
  "spec_sha256": "04efea33d8d20a7719a8198a6e8749ec74074e10f6232111ab5c0b52ff0c5dad",
  "matrix_path": "configs/research/experiment_matrix.json",
  "matrix_sha256": "a9617975efee67663790d1e935ea43118a63505cff59b9df50463d21d342ae4d",
  "spatial": "Plain24-R and Res16x3-R use replication padding, zero residual heads, half-pixel bilinear baseline and exact native2x/4x shuffle; linearSDR RGB inputs0..1, predictions unclamped; storedCHW samples and NCHW batches; float64 blockmean from storedFP32HR.",
  "temporal": "Backward normalized jitter-free UV; raw previous sample subtracts previous jitter, accumulated output history does not; positive axial depth meters, canonical L=I/E; per-tap validity and conservative extent resets; HDR disabled.",
  "first_experiment": "P0 original scalar phase model,16procedural examples,8/4/4split,three four-update trajectories,12updates,90seconds aggregate,1GiBRSS,32MiBartifacts; ownerA030 after021-029; proposal only, active_stage_count0."
}
```
