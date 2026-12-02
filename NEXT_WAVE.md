# Next implementation wave

## Entry gate

The active owner continuation covers A021–A100, executed by distinct workers in dependency order. A021–A030 and A033–A035 are accepted at this checkpoint; A031, A032 and A036 are active. The source-bound Wave 3 transition is independently approved. Read [Handoff](HANDOFF.md), canonical state and the [continuation record](docs/CONTINUATION_80.md). The original twenty-assignment resource pause is historical; the reviewed migration preserves its clock and history.

Wave 4 requires all A021–A030 accepted, a full source-bound Wave 3 archive, an independently reviewed complete concise handoff, verified next-wave contexts under unchanged limits, and remaining authorized resources. It is not started by this document.

## A031–A040: spatial models and evaluation

| Assignment | Implement | Required evidence |
| --- | --- | --- |
| A031 | Plain24-R native 2x/4x CNN | Finite forward/backward, odd shapes, exact parameter counts and serialized configuration |
| A032 | Res16x3-R residual feature model | Shape-preserving residual blocks, real gradients and recorded architecture settings |
| A033 | Shuffle and reconstruction helpers | Exact phase/channel ordering and borders; actual bounded CPU timings; GPU unavailable explicitly |
| A034 | Classical interpolation baselines | Fixed reference versions, shared input/output geometry and explicit preprocessing |
| A035 | Spatial PSNR/SSIM protocol | Identity/perturbation fixtures, edge cases, domains, denominators and comparable evidence |
| A036 | Optional perceptual evaluation | Explicit dependency/weight provenance; no implicit model download; unavailable result when unsupported |
| A037 | Bounded spatial training composition | Genuine CPU updates and checkpoint/resume; long experiments require separate opt-in |
| A038 | Checkpoint-backed spatial inference | Actual accepted checkpoint loading, tile/border behavior and explicit unsupported/corrupt input errors |
| A039 | Fair spatial benchmark | Shared split/checkpoint/protocol identities, measured quality and CPU timing with sample counts |
| A040 | Independent end-to-end audit | Clean-checkout actual training/inference/evaluation and accurate maturity limits |

The exact scopes, dependencies and acceptance criteria remain in `.agents/config/agent_registry.yaml`. Critical shared APIs must be agreed before parallel editing; a worker does not silently widen another worker's scope.

## Frozen numerical contract

Use `ReplicateResidual-SDR-v1` in `research/implementation_spec.md`. Stored samples are CHW FP32 linear SDR RGB; batches are NCHW. Native scales are 2 and 4. Inputs lie in [0,1], while predictions remain unclipped for loss and evaluation. Paired LR is the float64 nonoverlapping mean of stored FP32 HR, cast to FP32, with explicit bottom/right crop metadata.

Both selected neural candidates use replication padding before every learned 3x3 convolution and add the same half-pixel bilinear RGB baseline. Plain24-R has 13,692/21,504 parameters at 2x/4x; Res16x3-R has 16,108/21,328. Non-head weights use the frozen normal initialization and zero biases; residual head weights and biases start at zero. Initial output must equal the baseline. The first head update precedes meaningful trunk gradients, so a test must not falsely require nonzero trunk gradients at initialization.

Original synthetic CPU checks establish implementation behavior only. Useful reconstruction quality, representative held-out scenes, temporal stability, hardware acceleration and real-time claims need their own measured evidence. Optional metric weights, external data and paid/GPU work remain subject to their explicit authorization and provenance gates.
