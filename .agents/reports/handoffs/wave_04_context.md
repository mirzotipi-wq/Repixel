# Wave 04 handoff

Status: **ready_for_review**. All ten assignments have report-bound independent acceptance. This prepared handoff still needs independent transition review before next-wave dispatch.

## Generated At

2026-12-02T02:26:48.481150+00:00

## Campaign Id

repixel-campaign-001

## Source State Revision

92

## Ready For Completion

True

## Blockers

```json
[]
```

## Completed

```json
[
  "A031",
  "A032",
  "A033",
  "A034",
  "A035",
  "A036",
  "A037",
  "A038",
  "A039",
  "A040"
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
    "id": "A041",
    "agent_id": "041",
    "title": "Residual dense SR candidate",
    "objective": "Implement a residual-dense candidate under the common experiment contract.",
    "scope": [
      "src/repixel/models/experimental/residual_dense.py",
      "configs/experiments/residual_dense.json",
      "tests/test_residual_dense.py",
      ".agents/reports/agents/041.json",
      ".agents/reports/agents/041.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040"
    ],
    "acceptance_criteria": [
      "Both scales pass forward/backward and checkpoint tests.",
      "Experiments declare parameter and training budgets before comparison."
    ]
  },
  {
    "id": "A042",
    "agent_id": "042",
    "title": "Lightweight attention candidate",
    "objective": "Implement attention with documented compute and memory costs.",
    "scope": [
      "src/repixel/models/experimental/attention.py",
      "configs/experiments/attention.json",
      "tests/test_attention_model.py",
      ".agents/reports/agents/042.json",
      ".agents/reports/agents/042.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040"
    ],
    "acceptance_criteria": [
      "Tests cover shape, gradients and a no-attention ablation.",
      "Measured overhead is distinct from theoretical operation estimates."
    ]
  },
  {
    "id": "A043",
    "agent_id": "043",
    "title": "Windowed transformer candidate",
    "objective": "Implement bounded window attention with explicit padding and memory limits.",
    "scope": [
      "src/repixel/models/experimental/window_transformer.py",
      "configs/experiments/window_transformer.json",
      "tests/test_window_transformer.py",
      ".agents/reports/agents/043.json",
      ".agents/reports/agents/043.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040"
    ],
    "acceptance_criteria": [
      "Odd image sizes and window boundaries pass gradient tests.",
      "Promotion requires comparative evidence under fixed training and parameter budgets."
    ]
  },
  {
    "id": "A044",
    "agent_id": "044",
    "title": "Multiscale feature fusion",
    "objective": "Implement aligned multiscale features and reconstruction fusion.",
    "scope": [
      "src/repixel/models/experimental/multiscale.py",
      "configs/experiments/multiscale.json",
      "tests/test_multiscale.py",
      ".agents/reports/agents/044.json",
      ".agents/reports/agents/044.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040"
    ],
    "acceptance_criteria": [
      "Both output scales preserve shape and pixel alignment at merges.",
      "Ablation configs isolate each branch contribution."
    ]
  },
  {
    "id": "A045",
    "agent_id": "045",
    "title": "Perceptual loss ablations",
    "objective": "Implement licensed optional perceptual losses with reproducible weights.",
    "scope": [
      "src/repixel/training/losses/perceptual.py",
      "configs/experiments/loss_ablation.json",
      "tests/test_perceptual_loss.py",
      ".agents/reports/agents/045.json",
      ".agents/reports/agents/045.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040"
    ],
    "acceptance_criteria": [
      "Losses have finite gradients and explicit normalization contracts.",
      "Fixed-budget ablations report perceptual and distortion tradeoffs."
    ]
  },
  {
    "id": "A046",
    "agent_id": "046",
    "title": "Edge-aware objectives and evaluation",
    "objective": "Implement edge losses and measurable edge-preservation evaluation.",
    "scope": [
      "src/repixel/training/losses/edge.py",
      "evaluation/edge_preservation.py",
      "tests/test_edge_loss.py",
      ".agents/reports/agents/046.json",
      ".agents/reports/agents/046.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040"
    ],
    "acceptance_criteria": [
      "Analytic fixtures verify edge magnitude, direction and border behavior.",
      "Quality gains are compared with distortion and artifact costs on identical data."
    ]
  },
  {
    "id": "A047",
    "agent_id": "047",
    "title": "Artifact detection and mitigation",
    "objective": "Measure ringing, checkerboards and smoothing and test targeted mitigations.",
    "scope": [
      "src/repixel/evaluation/artifacts.py",
      "configs/experiments/artifact_suppression.json",
      "tests/test_artifacts.py",
      ".agents/reports/agents/047.json",
      ".agents/reports/agents/047.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040"
    ],
    "acceptance_criteria": [
      "Positive and negative synthetic fixtures validate each detector.",
      "Mitigation reports retain source images and disclose quality losses."
    ]
  },
  {
    "id": "A048",
    "agent_id": "048",
    "title": "Bounded architecture search",
    "objective": "Compare architectures under explicit compute and quality constraints.",
    "scope": [
      "research/architecture_search.py",
      "configs/experiments/search_space.json",
      "tests/test_architecture_search.py",
      ".agents/reports/agents/048.json",
      ".agents/reports/agents/048.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040"
    ],
    "acceptance_criteria": [
      "Search has hard candidate and compute limits and records failed trials.",
      "Promotion requires measured quality and latency gate evidence."
    ]
  },
  {
    "id": "A049",
    "agent_id": "049",
    "title": "Architecture comparison and promotion",
    "objective": "Compare candidates with consistent splits, seeds, budgets and hardware accounting.",
    "scope": [
      "benchmarks/architecture_comparison.py",
      "evaluation/architecture_promotion.md",
      "tests/test_architecture_comparison.py",
      ".agents/reports/agents/049.json",
      ".agents/reports/agents/049.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040",
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048"
    ],
    "acceptance_criteria": [
      "Results disclose uncertainty and reject comparisons with budget or data mismatches.",
      "Promotion references reproducible evidence and preserves the previous model configuration."
    ]
  },
  {
    "id": "A050",
    "agent_id": "050",
    "title": "Advanced architecture evidence audit",
    "objective": "Independently review architecture claims and evidence-supported recommendations.",
    "scope": [
      ".agents/reports/audits/wave_05_architectures.md",
      "research/architecture_audit.json",
      ".agents/reports/agents/050.json",
      ".agents/reports/agents/050.md"
    ],
    "dependencies": [
      "A031",
      "A032",
      "A033",
      "A034",
      "A035",
      "A036",
      "A037",
      "A038",
      "A039",
      "A040",
      "A041",
      "A042",
      "A043",
      "A044",
      "A045",
      "A046",
      "A047",
      "A048",
      "A049"
    ],
    "acceptance_criteria": [
      "Candidates are classified as measured, unmeasured, rejected or recommended with reasons.",
      "Unsupported gains remain blocked and missing hardware/data prerequisites are explicit."
    ]
  }
]
```

## Source State

```json
{
  "path": ".agents/reports/handoffs/wave_04_state.json",
  "revision": 92,
  "canonical_sha256": "3beb5e01d83c9a421cb2996517cee56d34a7dc914bafc1842187ab17729433e5",
  "file_sha256": "56dd0fa064b07dd133bc26333f26f687e6a63882e914531e800852de413c59bf"
}
```

## Source Commit

e04fde5484da1a41f9cc385c395b103acb988f8d

## Full Evidence

```json
{
  "path": ".agents/reports/handoffs/wave_04.json",
  "sha256": "80b8767432306133f5963af598d29c03f762ae094c88097fc2a469703eb76a85",
  "bytes": 333796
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
  "path": ".agents/reports/waves/04_audit.json",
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
    "id": "A031",
    "agent_id": "031",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A031.report",
    "report_sha256": "324bd9a26600236d5eb1ccf877e4f71c2c0895911073da5d5fb4a0be3ae9ee64",
    "execution_kind": "independent_agent",
    "summary": "Plain24-R native 2/4 CNNs: 13,692/21,504 parameters; strict configs, odd/tiny gradients and baseline identity. Preserve original report separately from the reviewed root enum-scale fix."
  },
  {
    "id": "A032",
    "agent_id": "032",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A032.report",
    "report_sha256": "ad241308a7c8d0efb74d160f1f9d7351280227d8790a959191c6f0ad5735b44e",
    "execution_kind": "independent_agent",
    "summary": "Res16x3-R: linear stem, three scaled residual blocks, native 2/4 heads; 16,108/21,328 parameters, strict configs and tested state/gradient paths."
  },
  {
    "id": "A033",
    "agent_id": "033",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A033.report",
    "report_sha256": "50dc49908b2c530446c7bcb5dffcf0ea642ac1f311896c35ffb9c2060b35c586",
    "execution_kind": "independent_agent",
    "summary": "Shared replication convolutions, half-pixel baseline and native shuffle. Zero head adds baseline once. Tiny CPU operator timings are not full-model performance."
  },
  {
    "id": "A034",
    "agent_id": "034",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A034.report",
    "report_sha256": "9a7dabb01c823e23de903e8350280c63b9440c0f9afd648655fc06bb82a94747",
    "execution_kind": "independent_agent",
    "summary": "Bounded NumPy bilinear, Keys bicubic(a=-0.5) and normalized Lanczos3; half-pixel clamped taps, FP64 passes, one FP32 narrowing, unclipped output."
  },
  {
    "id": "A035",
    "agent_id": "035",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A035.report",
    "report_sha256": "3aea2dbfa7a18cb598da6d36bb74fb843d04f2b532121ed595337c5c3df3764c",
    "execution_kind": "independent_agent",
    "summary": "Explicit CHW linear-SDR PSNR/SSIM: pooled FP64 MSE, Gaussian11 valid windows, identity infinity, tiny-window unavailability and no hidden dataset aggregation."
  },
  {
    "id": "A036",
    "agent_id": "036",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A036.report",
    "report_sha256": "ba3b06cfdb6ac587def2a7f1ad1cedd2d037001bec4e2f4d97c4282e71016a1b",
    "execution_kind": "independent_agent",
    "summary": "Local-only optional LPIPS adapter; empty approved-weight allowlist keeps real scoring unavailable. Dummy-provider scores prove plumbing only."
  },
  {
    "id": "A037",
    "agent_id": "037",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A037.report",
    "report_sha256": "bc601e27857a48e50c4fd2693884f436fe3f12db2ba02cbd074ae8fe22d0ce33",
    "execution_kind": "independent_agent",
    "summary": "CPU FP32 Adam/MSE training on approved originals; full identities, real updates and exact committed-boundary resume for both models/scales. No S1/quality claim."
  },
  {
    "id": "A038",
    "agent_id": "038",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A038.report",
    "report_sha256": "8119a4cabe564ac6121537a05dcbf8c3eb01fb155739724fb8ac65f8ff39d01e",
    "execution_kind": "independent_agent",
    "summary": "Checkpoint-backed CPU inference binds decoded BODY identity, validates weights, preserves RNG and tiles with halos 4/8; nonzero-head and real A037 compositions tested."
  },
  {
    "id": "A039",
    "agent_id": "039",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A039.report",
    "report_sha256": "9afa9b40ae6cce3f1014e6b29689bf311a15e49f213e3ff7df83221e2ab4a031",
    "execution_kind": "independent_agent",
    "summary": "Fixed original-image benchmark: two models/three baselines at native2/4, two updates/model-scale,20 measured rows/100 raw timing samples. Full records and independent reproduction retained; no superiority or cross-family latency claim."
  },
  {
    "id": "A040",
    "agent_id": "040",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A040.report",
    "report_sha256": "928e7ab9b99caa9f3f2122e0abd23a7344ce39e952161ff8571f4b8c3b0d46c1",
    "execution_kind": "independent_agent",
    "summary": "Independent clean-source spatial end-to-end audit: four train calls/eight updates, eight full/tiled CLI outputs and two refusals; 20 independent metric records/216 scalar probes. Root integrated538tests/2081subs passed; narrow tested CPU prototype, not quality/GPU/production."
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
  "spatial": "Fixed cnn/residual/upsampling modules and complete configs/models/spatial_{cnn,residual}.json. default_config(4) produces coherent native4x settings.",
  "integration": "training/train_spatial.py and src/repixel/inference/spatial.py accept only Plain24-R/Res16x3-R. Wave5 needs explicitly reviewed adapters, not silent factory extension.",
  "references": "Older data/training APIs: .agents/reports/handoffs/wave_03_context.json and wave_03.json. Full archive retains detailed evidence; native neural/GPU/temporal/rendering remain unestablished.",
  "software_vulkan_readiness": "Private authenticated Debian lavapipe enumerates one CPU llvmpipe device only; no logical device/shader dispatch yet. Exact ICD/env/dependency hashes: .agents/reports/benchmarks/environment-software-vulkan.json; root audit software-vulkan-preparation-review.json. No physicalGPU claim."
}
```

## Critical Interfaces

```json
[
  "cnn/residual: Plain24R(scale)/Res16x3R(scale), default_config(scale), build_model(config), to_config(). Complete schema_version/architecture/protocol/scale/parameter_count/settings; built-in int 2/4, fresh JSON, CPU FP32 allocation; mismatches reject.",
  "upsampling: make_conv3x3(Cin,Cout,zero_init=False), bilinear_baseline(rgb,scale), pixel_shuffle(features,scale), ResidualReconstructionHead(Cin,scale). head(features,rgb) already includes final conv, one shuffle and baseline addition.",
  "baselines: upscale(CHW_f32,scale=s,mode=bilinear|bicubic|lanczos3), protocol_metadata(scale=s,mode=...). Preserve actual versions/settings; NumPy FP64 bilinear and Torch FP32 need numerical tolerance.",
  "spatial_metrics: ImageContract/SDR_CONTRACT; evaluate_spatial(ref,pred,reference_contract=...,prediction_contract=...,crop_border=0,include_ssim=True); measure_psnr/measure_ssim. Results under metrics. Pooled RGB SSE/count, peak1; zero MSE='infinity'. SSIM Gaussian11/sigma1.5/population/valid windows; side<11=null/unavailable. Dataset aggregation is explicit.",
  "perceptual: LocalLPIPSWeights(path,provenance), perceptual_availability(weights=None), measure_lpips(...,reference_contract=...,prediction_contract=...,weights=None,crop_border=0,overshoot='reject'). Empty allowlist => unavailable/null; no acquisition. Evaluator is not an A045 differentiable loss; clipping changes protocol.",
  "A037 default_config(scale,architecture); run_training(config,manifest,*,data_root,tracking_dir,expected_config_hash,expected_manifest_hash,expected_protocol_hash,resume_checkpoint=None,expected_checkpoint_hash=None,allow_long_run=False,stop_requested=None,on_step=None). Recipe spatial-mse-plumbing-v1 binds model/engine/Adam/seed/data/protocol. Preserve actual returned progress and checkpoint_error.",
  "A038 load_spatial_checkpoint(path,*,expected_config,expected_manifest,expected_protocol_hash,expected_checkpoint_hash,device='cpu')->predictor. predict(rgb,*,layout,scale,color_profile,exposure,input_manifest,expected_input_manifest_hash,sample_ids,tile_size=None)->(tensor,record). Separate trusted input identity; CHW/NCHW explicit; tile None/int/(H,W). load_raw_input reads manifested CHW bytes; write_prediction creates a new directory.",
  "A027 identity is BODY SHA, not file SHA. Config/manifest hash=sorted compact UTF8 JSON, ensure_ascii=False,allow_nan=False,no LF; content hash={dtype,shape} canonical JSON+LF+raw C bytes. A037 tracker hashes seven engine keys; source_hashes.run_config binds full recipe. Checkpoint source_hashes is manifest-only.",
  "Resume retains absolute max_steps/terminal parent, reconstructs objects/cursor before restoring global RNG, and saves only committed boundaries. A037 changes process globals; A038 preserves RNG and applies no training state. See Wave3 references for detailed lower-level APIs.",
  "A039 benchmarks/spatial.py default_protocol,make_fixture(directory,scale,protocol),run_benchmark(new_output_dir,expected_protocol_hash),comparison_status. Frozen protocol cdfc1645decd0ba8990179440fa9ff82feef721849dd5756f51d2bebece620b9:LR12x16,2train/1validation/2test per scale,seed39,two Adam/MSE updates each model/scale=8total,20rows,1warmup+5samples. UUID/UTC/CPU identity,fullplan/configs/manifests/checkpoints/rawoutputs. Five-samplep95=max; neural/baseline API costs incomparable. CheckerboardLR constant; no ranking/S1. Fresh lineage changes BODY hashes,not fixed numerical output identities."
]
```

## Selected Contract

```json
{
  "domain": "ReplicateResidual-SDR-v1; linear_srgb_d65_sdr_v1, RGB/sRGB-D65/exposure1. Samples/metrics CHW, models NCHW FP32; finite input/reference [0,1], unclipped predictions.",
  "learned": "Plain: 3 Conv/ReLU trunk stages. Residual: linear stem, 3*(f+0.1*Conv(ReLU(Conv(f)))), head. Every learned3x3 replicate-pad1, stride/dilation/groups1, bias; non-head Gaussian sqrt(2/(9*Cin)), biases/head zero. Initial trunk gradients zero until head update.",
  "geometry": "Native2/4, one shuffle; bilinear (j+0.5)/s-0.5/clamped taps. Tiling halo4 Plain/8 residual, global LR core offsets times scale; verify nonzero heads and global borders/phase.",
  "data": "A024 originals/A023 exact FP64 box means from stored FP32 HR. Source-disjoint splits, metadata.source_manifest, uncropped identity pairs; no runtime fixture fallback. Earlier motion/HDR details remain in research/implementation_spec.md."
}
```

## Carry Forward Instructions

```json
[
  "Read complete AGENTS/concise handoff and exact registry scope. Required content must fit unchanged 32768-byte/8000-estimated-token caps without truncation; full archive retains detail.",
  "Campaign created 2026-12-01T20:03:06.097869Z; original budget clock 2026-12-01T21:00:16.561446Z. Retain 43200 total wall/14400 owned-local seconds, 3 concurrent workers, 100 tasks, max2 attempts, 1800s assignment timeout, 200000 nominal tokens. API/GPU allowances 0; no clock/counter reset.",
  "Existing continuation authorizes bounded original-data CPU work, not external assets/weights, paid API, GPU or expensive training. Recheck live budget. External/session usage remains unknown; zero local ledger does not mean zero actual use.",
  "New assignments need distinct workers and independent report-bound acceptance. Detached scoped worktrees, main-only publication. Dispatch/authored completion/acceptance differ; same-worker fixes/reviews/preparation add no worker or attempt.",
  "Current reports require all30 fields and all23 list-valued schema arrays, including benchmark fields; verify full schema, renderer and exact scope. Optional skips mean unavailable, not neural passes.",
  "Wave5 needs separate architecture identities, finite budgets, checkpoint/gradient evidence and controlled comparisons. Do not weaken A037/A038 two-model factories, claim MSE as deferred Adam/L1 S1, or activate unapproved perceptual artifacts."
]
```

## Bounds And Limits

```json
[
  "A037 ordinary run <=32 steps/60s/32epochs; explicit allow_long_run is not extra authorization. Limits:64 records,1MiB manifest,4MiB/array,32MiB data; sorted train split, fixed-shape original pairs, zero workers/no augmentation. Stops are cooperative.",
  "A038:16 samples,1048576 LR pixels,4194304 output pixels,65536 LR pixels/call,262144 summed halo pixels,1024 tiles. Explicit little-endian raw FP32; no PNG/NPY/cast/color conversion/fallback. Caller serializes mutations.",
  "Small synthetic tests/resume prove plumbing, not representative quality, S1 promotion, real LPIPS, GPU/real-time/production readiness. Timings and equality claims remain source/environment-specific."
]
```

## Build And Test Status

```json
{
  "baseline": "Public39 b12f7095064f7dbd2e160a7943e19ea91bb9941e/tree d1d44aeffcf45c0ae66160f7be16af0f60df41c7:Ubuntu24.04 CI46793039268 green,529neural tests1823subtests1optional-jsonschema skip,145governance;396reference134optional skips1091subtests;141formatted. ExcludesA040. Independent clean278e4f80fd981b723a2739fa2da565ff194345c4 with frozenA040 test passed538tests2081subs1AF_UNIX sandboxskip,145gov,145formatted; actualrootreceipts linked below.",
  "evidence": ".agents/reports/audits/continuation-hosted-ci.json,continuation-publications.json,continuation-40-checks.json,a040-root-end-to-end.json,a039-root-benchmark.json and peer reviews. Local versus hosted and original versus metadata-corrected benchmark sources remain distinct.",
  "unavailable": "LPIPS allowlist empty; recorded missing torchvision/lpips/tqdm. Dummy0.375 is not LPIPS. Older P0/toolchain/capability receipts stay in Wave3; none rerun here."
}
```

## History And Source Map

```json
{
  "A029": "Preserve original nonconforming snapshots and original attempt/history/resources. Reviewed current-projection repair enforced23 arrays; see .agents/reports/audits/a029-format-migration-review.json.",
  "A031": "Original f68c49515945a8cd4910aca54ca9434ee5f0ba32/report maps to public8913a9eb99b71981f4a3dee32cffcfaa61a4e119. Separate root enum fix c029302a2da3c9169890d1351720b057e1348529 maps to90c79f...; same-worker independent receipt .agents/reports/audits/a031-config-correction-review.json. Original report unchanged.",
  "publication": "continuation-publications.json binds exact worker/correction blobs to public main. Do not move older receipts to later source."
}
```

## Wave5 Implementation Guidance

```json
[
  "A041–A044 expose complete JSON default_config/build_model/to_config with distinct architecture/variant names, native2/4 and shared linear-SDR input/output conventions. Predeclare finite parameter/update/input limits; include ablation variants explicitly. No silent changes to selected factories.",
  "A045 optional learned perceptual weights remain unavailable. Any original fixed-feature diagnostic objective must identify its own formulas/weights/license/normalization and be labeled a proxy, never LPIPS or learned perceptual-quality evidence. Fixed-budget losses/edge/artifact studies keep identical inputs and disclose distortion costs.",
  "A048 bounded search must record failures and actual work, preserve prior selected configs, and avoid promotion without reproducible matching data/budgets plus measured quality/latency evidence. Tiny correctness runs are separate named plumbing protocols, not deferred S1/A1/O1 studies."
]
```
