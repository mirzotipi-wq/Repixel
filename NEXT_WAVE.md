# Next wave: temporal reconstruction

**50/100 assignments accepted.** A001–A050 are complete with independent report-bound acceptance. A049's matched comparison and A050's architecture audit are accepted; neither promoted a model. The complete [Wave 5 handoff](.agents/reports/handoffs/wave_05_context.md) is ready for review. A051–A100 remain pending.

## Transition required before implementation

The existing `.agents/reports/waves/04_audit.json` approved entry to Wave 5. Entry to Wave 6 requires its own independently reviewed Wave 5 transition. No `.agents/reports/waves/05_audit.json` exists at this milestone, and the fresh verification does not supply that approval or start temporal work.

Review the frozen revision-126 archive, its concise context/source hashes and the next assignment contexts. Preserve the current selected model configuration: the original-data comparison supports no useful-quality or performance promotion. Inspect current resource availability before allocating work.

## A051–A060: registered objectives

| Assignment | Objective | Acceptance evidence required |
| --- | --- | --- |
| A051: Temporal state and accumulation | Implement temporal state lifecycle and previous-frame accumulation. | Tests cover initialization, reset, resize, cuts and invalid history. Confidence is recorded and incompatible frame history cannot be reused silently. |
| A052: Motion-vector reprojection | Implement reprojection with documented units, direction and sample coordinates. | Known integer and subpixel translations verify outputs. Invalid vectors, borders and out-of-bounds history have tests. |
| A053: Optional flow adapter | Provide licensed optional flow and confidence when engine vectors are absent. | Synthetic translation tests measure error or explicitly report unavailable capability. No implicit weight downloads occur and low-confidence flow is rejected. |
| A054: Depth-aware history rejection | Implement motion/depth rejection for newly visible surfaces. | Occlusion fixtures verify accepted and rejected history masks. Thresholds state units and missing or invalid depth behavior. |
| A055: Ghosting suppression and clipping | Implement history clipping or confidence weighting against stale trails. | Moving contrast fixtures quantify ghosting changes with fixed settings. Tests disclose detail-loss and flicker tradeoffs. |
| A056: Jitter and temporal anti-aliasing | Implement deterministic jitter and jitter-aware temporal anti-aliasing. | Tests verify bounds, repeatability and correct jitter removal from reprojection. Static and moving edge cases measure aliasing and stability. |
| A057: Temporal neural prototype | Fuse current features, valid history and depth in a trainable prototype. | 2x forward/backward tests cover no history, disocclusion and finite output. Training/inference state contracts are documented without production claims. |
| A058: Motion sequences and artifact metrics | Build sequence fixtures and flicker, ghosting and stability metrics. | Metrics detect injected flicker/trails and preserve stable controls. Protocols record masks, motion, frame rate and preprocessing. |
| A059: Bounded temporal training and inference | Integrate sequence training and inference using approved temporal components. | CPU smoke runs perform actual updates and checkpoint resumption. Scene cuts, resize and invalid history trigger tested resets. |
| A060: Temporal correctness and maturity audit | Review temporal artifacts and unresolved reconstruction limitations independently. | Actual tests cover motion, disocclusion, jitter and exposure failures. Production readiness remains blocked without representative quality/stability evidence. |

The [registry](.agents/config/agent_registry.yaml) defines the exact file scopes and dependencies. Those requirements, the accepted research contracts and independent transition review govern implementation. Pending reports are not execution evidence.

## Numerical and fixture contracts

Use `ReplicateResidual-SDR-v1` in [the implementation specification](research/implementation_spec.md). Stored images are CHW FP32 linear SDR RGB; batches are NCHW, scales are native 2 and 4, inputs lie in [0,1], and predictions remain unclipped. Paired LR is the float64 nonoverlapping mean of stored FP32 HR, cast to FP32 with explicit bottom/right crop metadata.

The existing analytic sequences provide normalized motion, predicted previous-frame depth and validity masks. Read the accepted fixture schema and actual arrays before writing reprojection/rejection adapters. Camera-transform fields must not be assumed. New history contracts need explicit reset, resize, scene-cut, exposure, invalid-depth/vector and confidence behavior.

The two selected spatial models use replication padding and the same half-pixel bilinear residual baseline. Their initialized zero residual head means the first head update precedes meaningful trunk gradients. Channel attention's global pooling and window-transformer boundaries require separate temporal/tiling analysis; existing CNN halos cannot be assumed to cover them.

## Evidence and resource limits

The [milestone verification](docs/MILESTONE_50.md) establishes executable original-data CPU paths and preserved acceptance. Representative image quality, learned perceptual metrics, temporal stability, physical-GPU support and real-time behavior still need their own evidence.

The original campaign began at **2026-12-01 21:00:16.561446 UTC**. The reviewed renewal retains **86,400 total wall seconds**, **28,800 owned-local command seconds**, three concurrent assignment workers and unchanged context caps. These replace the historical 43,200/14,400-second limits without resetting the original clock or accounting. Inspect canonical policy and remaining time before dispatch; acceptance or a pause does not renew allowances. API/GPU allowances remain zero, and external data/weights require artifact-specific authorization.
