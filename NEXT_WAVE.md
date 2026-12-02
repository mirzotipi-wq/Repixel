# Next implementation wave

## Entry gate

**40/100 assignments are independently accepted**, including all ten Wave 4 assignments. The twenty distinct A021–A040 continuation workers are all accepted. A041–A050 remain pending while the full Wave 4 handoff and its next-wave contexts are prepared and independently reviewed. Read [Handoff](HANDOFF.md), canonical state and the [continuation record](docs/CONTINUATION_80.md).

Wave 5 requires the accepted A031–A040 dependencies, a full source-bound Wave 4 archive and state snapshot, a complete concise handoff, verified A041–A050 context packages under unchanged limits, and remaining authorized resources. The future `.agents/reports/waves/04_audit.json` must record independent approval bound to that evidence. No Wave 4 transition approval is asserted here; this plan does not start assignments.

## A041–A050: advanced spatial candidates and evidence

The following objectives and acceptance criteria are the actual registered Wave 5 entries.

| Assignment | Registered objective | Acceptance criteria |
| --- | --- | --- |
| A041: Residual dense SR candidate | Implement a residual-dense candidate under the common experiment contract. | Both scales pass forward/backward and checkpoint tests. Experiments declare parameter and training budgets before comparison. |
| A042: Lightweight attention candidate | Implement attention with documented compute and memory costs. | Tests cover shape, gradients and a no-attention ablation. Measured overhead is distinct from theoretical operation estimates. |
| A043: Windowed transformer candidate | Implement bounded window attention with explicit padding and memory limits. | Odd image sizes and window boundaries pass gradient tests. Promotion requires comparative evidence under fixed training and parameter budgets. |
| A044: Multiscale feature fusion | Implement aligned multiscale features and reconstruction fusion. | Both output scales preserve shape and pixel alignment at merges. Ablation configs isolate each branch contribution. |
| A045: Perceptual loss ablations | Implement licensed optional perceptual losses with reproducible weights. | Losses have finite gradients and explicit normalization contracts. Fixed-budget ablations report perceptual and distortion tradeoffs. |
| A046: Edge-aware objectives and evaluation | Implement edge losses and measurable edge-preservation evaluation. | Analytic fixtures verify edge magnitude, direction and border behavior. Quality gains are compared with distortion and artifact costs on identical data. |
| A047: Artifact detection and mitigation | Measure ringing, checkerboards and smoothing and test targeted mitigations. | Positive and negative synthetic fixtures validate each detector. Mitigation reports retain source images and disclose quality losses. |
| A048: Bounded architecture search | Compare architectures under explicit compute and quality constraints. | Search has hard candidate and compute limits and records failed trials. Promotion requires measured quality and latency gate evidence. |
| A049: Architecture comparison and promotion | Compare candidates with consistent splits, seeds, budgets and hardware accounting. | Results disclose uncertainty and reject comparisons with budget or data mismatches. Promotion references reproducible evidence and preserves the previous model configuration. |
| A050: Advanced architecture evidence audit | Independently review architecture claims and evidence-supported recommendations. | Candidates are classified as measured, unmeasured, rejected or recommended with reasons. Unsupported gains remain blocked and missing hardware/data prerequisites are explicit. |

The [registry](.agents/config/agent_registry.yaml) remains authoritative for scopes and dependencies. A041–A048 depend on the accepted Wave 4 assignments; A049 additionally requires A041–A048, and A050 additionally requires A041–A049. Coordinate shared APIs before editing and preserve existing model configurations until any evidence-backed change is independently accepted.

## Accepted evidence and comparison limits

The [Wave 4 local checks](.agents/reports/audits/continuation-40-checks.json) and [A040 end-to-end receipt](.agents/reports/audits/a040-root-end-to-end.json) establish the bounded original-data CPU path through training, checkpoint loading, full/tiled inference, baselines and independently checked metrics. They do not establish useful reconstruction quality or justify promoting an advanced candidate.

Predeclare candidate counts, seeds, parameter/update/compute budgets, fixed train/validation/test identities and comparison settings. Preserve failed trials and rejected comparisons. The A039 protocol evaluates only two analytic test patterns per scale; its checkerboard LR is spatially constant. Neural and interpolation public-API timing boundaries differ, and five timing samples cannot establish representative tail latency. Any broader quality or latency claim requires its own compatible evidence.

## Frozen numerical contract

Use `ReplicateResidual-SDR-v1` in `research/implementation_spec.md`. Stored samples are CHW FP32 linear SDR RGB; batches are NCHW. Native scales are 2 and 4. Inputs lie in [0,1], while predictions remain unclipped for loss and evaluation. Paired LR is the float64 nonoverlapping mean of stored FP32 HR, cast to FP32, with explicit bottom/right crop metadata.

The two accepted baseline models use replication padding before every learned 3x3 convolution and add the same half-pixel bilinear RGB baseline. Plain24-R has 13,692/21,504 parameters at 2x/4x; Res16x3-R has 16,108/21,328. Non-head weights use the frozen normal initialization and zero biases; residual head weights and biases start at zero. Initial output must equal the baseline. The first head update precedes meaningful trunk gradients, so a test must not falsely require nonzero trunk gradients at initialization.

Original synthetic CPU checks establish implementation behavior only. Useful reconstruction quality, representative held-out scenes, temporal stability, hardware acceleration and real-time claims need their own measured evidence. Optional metric weights, external data and paid/GPU work remain subject to their explicit authorization and provenance gates.

## Authorization and resources

The original campaign clock began at **2026-12-01 21:00:16.561446 UTC**. The reviewed continuation retains **43,200 total wall seconds**, **14,400 owned-local command seconds**, three concurrent workers and unchanged context caps. Wave acceptance, a new worker or a pause does not renew these allowances; check canonical state before dispatch. Paid API/GPU allowances remain zero, external data/weights require artifact-specific authorization, and long or expensive training is outside this bounded continuation. Missing perceptual weights or hardware capabilities remain explicit unavailable prerequisites. External/session resource use remains unknown.
