# Next work and wave-entry rules

## Resume from evidence

Read [Handoff](HANDOFF.md), [Project status](PROJECT_STATUS.md), the latest versioned handoff under `.agents/reports/handoffs/`, and the task's assigned scope before editing. Inspect the canonical state with `status` and `audit`. A registry row is a plan, a worker report is an attestation, and an independently accepted report is a prerequisite for promotion.

While the recovered foundation is under integration, finish its actual remaining tasks before starting wave 2. Do not automatically spawn the next ten identities or repeat already accepted work. The coordinator must use current state to determine what remains.

## Foundation continuation order

1. Recover and integrate the reviewed registry, policy, schemas, prompts, context builder, and wave manager. Verify bounded context, safe repository paths, and prior-handoff consumption.
2. Integrate the native CPU buffer contract and Ubuntu 24.04 workflows. Verify package and native commands and document actual outcomes; a CI file alone is not an executed CI run.
3. Evaluate actual reports and produce reversible workflow proposals. Preserve previous policy and require independent review/tests before any activation.
4. Run adversarial and security reviews through public interfaces, including forged evidence, malformed state, path boundaries, interrupted work, and resource-limit bypass.
5. Resolve K001/K002 from [Known issues](KNOWN_ISSUES.md) through the durable integration path. Test policy loading, retry limits, reservation persistence, failure settlement, and restart.
6. Run the merged lifecycle and recovery checks, reconcile reports/reviews, and independently audit wave 1. Generate a handoff only when its prerequisites are satisfied; retain blocked work explicitly.

This is an integration order, not a report that those steps have run. Respect declared scopes and update assignments through the coordinator when a discovered gap requires extra work.

## Proposed wave 2 instructions after foundation acceptance

The registry's approved task definition remains authoritative. Refine these instructions using actual foundation findings before dispatch:

| Assignment | Focused instruction | Acceptance evidence |
| --- | --- | --- |
| 011 — Spatial sampling | Specify 2x/4x pixel centers, dimensions, borders, alignment, and color-domain assumptions | Primary-source references and worked deterministic cases, including odd dimensions |
| 012 — CNN/residual candidates | Define at least two small candidates with complete tensor shapes and counted parameters | Reproducible architecture specification, explicit compute assumptions, and fixed comparison budget |
| 013 — Upsampling operators | Compare resize-convolution and subpixel designs and enumerate artifact failure cases | Shape derivations, initialization assumptions, and a testable operator comparison plan |
| 014 — Attention | Assess candidate attention mechanisms under declared resolution and memory limits | Complexity estimates labeled as estimates and a bounded experiment with rejection criteria |
| 015 — Temporal reconstruction | Define history lifecycle and motion-vector reprojection conventions | Direction/unit/coordinate tests and explicit reset, cut, and disocclusion cases |
| 016 — Motion and flow | Separate supplied renderer motion from estimated optical flow and state validity limits | Interface requirements, occlusion/invalid-vector handling, and evaluable alignment fixtures |
| 017 — Depth, exposure, and HDR | Specify depth linearization, scene-linear color, exposure normalization, and invalid-input behavior | Near/far and reversed-depth equations; HDR test vectors covering highlights, negative handling, and exposure changes |
| 018 — License review | Inspect proposed paper, code, dataset, and model licenses before incorporation | Source/license evidence and allowed-use decisions for every artifact; ambiguous uses remain blocked |
| 019 — Experiment integration | Turn research into prioritized spatial and temporal experiments | Each hypothesis has controls, metrics, stopping criteria, and dataset/hardware prerequisites mapped to the next wave |
| 020 — Research integration review | Reconcile conventions across the nine investigations and challenge unsupported claims | Independent issue list, decision records, implementation prerequisites, and the next ten scoped assignments |

These preparatory instructions were checked against the recovered A003 registry. Recheck them if an accepted registry revision changes responsibilities; never silently reinterpret another worker's assignment.

## Wave 2 exit criteria

Each completed research assignment needs its own actual report, inspected primary sources, concrete specifications, explicit limitations, and independent acceptance. Cross-cutting conventions must agree before training code is written. Dataset acquisition and trained-quality claims remain blocked until their own license and experimental evidence exist.

The next training wave should receive exact data conventions, baseline choices, experiment budgets, checkpoint requirements, and open risks. A literature summary alone is insufficient as a training handoff.
