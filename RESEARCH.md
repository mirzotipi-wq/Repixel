# Research agenda and evidence rules

## Final session checkpoint — 2026-12-01

**20/100 assignments accepted; campaign paused for the pinned wall-budget boundary.** A019 integrated specification is accepted. A020 independent research audit is accepted. Wave2 handoff transition is **approved; dispatch remains blocked by resources**. No Wave3 task started. Read the [session closeout](.agents/reports/handoffs/wave_02_closeout.md) for actual counts, evidence and continuation gates. Earlier dated18-assignment paragraphs below describe their historical checkpoint and are superseded by this notice. [PR #1](https://github.com/mirzotipi-wq/Repixel/pull/1) is merged into `main`, the only repository branch. The reviewed work and its commit history are preserved. See the [main integration record](docs/MAIN_INTEGRATION.md).

## Accepted research checkpoint — 2026-12-01

At source `c3655bdf38b5228547e72258d1b494facad8ef0a` / state revision 39, A011–A017 topic studies and A018's license coverage are accepted after the independently accepted foundation. They provide sourced specifications and worked checks; they do not provide a trained architecture or validated reconstruction quality. A019 must integrate their experiment and implementation requirements, and A020 must independently audit the combined research before Wave 2 completion. Use canonical state and the later closeout for updated acceptance.

## Research index

| Accepted assignment | Topic note | Supporting register |
| --- | --- | --- |
| A011 | [Spatial sampling](research/spatial_sampling.md) | [Primary sources](research/references/spatial_sampling.json) |
| A012 | [CNN and residual candidates](research/cnn_residual.md) | [Primary sources](research/references/cnn_residual.json) |
| A013 | [Subpixel and resize operators](research/subpixel_upsampling.md) | [Primary sources](research/references/subpixel_upsampling.json) |
| A014 | [Attention feasibility](research/attention.md) | [Primary sources](research/references/attention.json) |
| A015 | [Temporal history and reprojection](research/temporal_reconstruction.md) | [Primary sources](research/references/temporal_reconstruction.json) |
| A016 | [Flow and antialiasing](research/flow_antialiasing.md) | [Primary sources](research/references/flow_antialiasing.json) |
| A017 | [Depth, exposure and HDR](research/hdr_depth.md) | [Primary sources](research/references/hdr_depth.json) |
| A018 | [License review](research/license_review.md) | [Artifact license register](research/license_register.json) |

The topic notes, their source registers, assignment reports and independent reviews define the accepted research scope. Tiny CPU PixelShuffle/indexing checks validate worked tensor conventions only. No model training, dataset acquisition, production reconstruction, Vulkan execution, or useful quality result follows from those checks.

The [Wave 1 closeout](.agents/reports/handoffs/wave_01_closeout.md) preserves the approved foundation context. [Next wave](NEXT_WAVE.md) describes implementation candidates after A019/A020, reviewed Wave 2 handoff hashes, and resource gates. The following questions remain an experiment agenda; the studies constrain them but do not substitute for measurements.

## Initial questions

| Question | Bounded investigation | Decision artifact |
| --- | --- | --- |
| What exactly is a 2x or 4x reconstruction input/output pair? | Specify pixel centers, dimensions, crop alignment, border behavior, channel order, dtype, and valid range; work through odd dimensions and a one-pixel input | A shared sampling specification and deterministic fixtures |
| Which color domain will each operation use? | Compare proposed SDR, linear-light, and HDR/exposure conventions against primary sources and renderer requirements; define conversion ownership | A color/exposure contract with reversible examples and invalid-input cases |
| What is the first useful spatial baseline? | Specify conventional interpolation baselines and a small residual CNN candidate with complete tensor shapes, parameter counts, and fixed budgets | A reproducible comparison plan; no architecture promotion before measurements |
| Which upsampling operator should a first model use? | Compare resize-convolution and subpixel candidates under the same training data, budget, and artifact checks | Shape tests, an artifact fixture set, and a decision based on measured quality/cost |
| Is attention justified for a constrained model? | Estimate activation storage and operations for named shapes, then identify the minimum experiment that could disprove an advantage | Explicit assumptions, baseline, and rejection criteria |
| What is the temporal input convention? | Define motion-vector direction, units, coordinate origins, jitter handling, depth, exposure, and frame-reset semantics | A renderer-facing contract and sign/scale tests before accumulation code |
| How should history be rejected? | Design synthetic sequences with known motion, occlusion, cuts, and exposure changes; separate reprojection accuracy from reconstruction quality | Controlled failure cases and temporal evaluation protocol |
| What can be exported and executed portably? | Inventory candidate operators and required precision; test export and backend parity only once an actual model exists | Operator/support matrix tied to tested versions and hardware |
| Which quality/cost tradeoff should be promoted? | Predeclare datasets, image metrics, temporal checks, latency boundaries, and acceptable regressions | A decision rule that cannot be revised just because one candidate loses |

The table is an experiment agenda. Estimates must label their assumptions and must not be reported as executed GPU work or measured quality.

## Source and license discipline

Use primary papers, official implementation repositories, official API specifications, and official tool documentation for technical claims. For each source, record title, authors or organization, publication/version date, stable URL or identifier, retrieval date, the specific claim used, and any limitations relevant to RePixel. Distinguish a paper's reported result from a result reproduced here.

Review the license of any code, model weights, dataset, or figures before incorporating them. A paper's availability does not settle the license of its code or checkpoints. Record whether a source is cited only, used to derive an independently implemented idea, or actually copied or adapted. External assets remain governed by their own terms.

Do not add unverified citations from memory. If source access is unavailable, keep the question open and document that limitation instead of declaring the research complete.

## Required research output

A useful research note contains the precise problem, conventions, inspected primary sources, mathematical or algorithmic reasoning, candidate alternatives, resource assumptions, failure cases, and a concrete experiment or implementation specification. Include the scope of any conclusion: synthetic, single-image, sequence, specific model, specific dataset, or specific device.

For architecture candidates, enumerate every stage's input/output shape, nonlinearities, normalization, upsampling rule, and precision assumptions. For temporal work, draw the coordinate transformation and state lifecycle before implementing heuristics. For runtime work, name synchronization and ownership responsibilities; a compiled shader alone is not an end-to-end reconstruction system.

## Promotion to implementation

The reviewer must be able to answer: What decision does this evidence justify? What remains unknown? Which implementation test can fail if the interpretation is wrong? What resource and license constraints apply?

Close a research assignment only when its specified evidence exists and independent review accepts it. Research completion is subsystem maturity level 1; it does not establish a tested prototype. Subsequent implementation and benchmarks follow [Training](TRAINING.md) and [Benchmarks](BENCHMARKS.md).

## Integrated research and review

[A019 implementation specification](research/implementation_spec.md) and [experiment matrix](configs/research/experiment_matrix.json) define the selected contract and deferred experiments. [A020 independent audit](.agents/reports/audits/wave_02_research.md) and [findings](research/review_findings.json) bind exact reviewed sources.
