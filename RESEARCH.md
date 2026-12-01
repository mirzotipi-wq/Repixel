# Research agenda and evidence rules

## Current research status

This foundation does not contain a completed literature review, a selected trained architecture, or a validated neural-quality result. The [campaign requirements](docs/CAMPAIGN_REQUIREMENTS.md) define research objectives; the registered research assignments are plans. This document turns those objectives into questions and decision criteria. It does not present proposed experiments as performed research.

Before beginning the research wave, consume the accepted foundation handoff and verify its blockers. Research may refine later assignments when a discovered requirement changes the original plan. Record such changes with rationale, review, and traceability to the affected task.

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
