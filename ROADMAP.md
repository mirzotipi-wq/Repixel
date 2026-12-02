# Roadmap and promotion criteria

RePixel's long-term objective is a Linux, vendor-independent neural reconstruction engine. The campaign contains 100 planned assignments in ten sequential waves; the registry is not an execution record. Current accepted work is established by campaign state, reports, reviews, and commit history. See [Project status](PROJECT_STATUS.md).

The original ten-wave plan is retained below as a dependency framework. Each handoff must adapt the next assignments to observed requirements and unresolved defects. A wave is not complete just because all its reports exist.

| Wave | Intended outcome | Evidence needed before promotion |
| --- | --- | --- |
| 1 — Foundation, 001–010 | Persistent, bounded, reviewable engineering workflow; Linux setup; honest capability boundaries | Integrated lifecycle and recovery tests, scope/resource checks, Ubuntu-only CI configuration, independent security and foundation review, accepted handoff |
| 2 — Research, 011–020 | Executable specifications for sampling, networks, temporal inputs, color/HDR, and evaluation | Primary-source citations, explicit conventions and assumptions, license review, implementation-ready decisions and failure cases |
| 3 — Data and training, 021–030 | Licensed data manifests, pair generation, loaders, checkpoints, resumable experiments | Deterministic fixtures, provenance, bounded CPU smoke checks, actual resume tests, approved training recipes |
| 4 — Spatial reconstruction, 031–040 | First real 2x/4x model and comparable interpolation baselines | Trained checkpoint, held-out evaluation, shape and boundary tests, actual inference path and documented failure cases |
| 5 — Architecture experiments, 041–050 | Evidence-based improvements to the spatial model | Equal-data/equal-budget comparisons, raw results, resource measurements, rejected as well as accepted candidates |
| 6 — Temporal reconstruction, 051–060 | Defined history, motion, depth, jitter, and rejection behavior | Controlled sequence tests, temporal artifact measures, reset/disocclusion cases, rendered-scene validation when available |
| 7 — Runtime, 061–070 | Tested Linux inference execution with explicit capabilities and fallback | Actual model execution, numerical parity, resource handling, measured hardware results; export or shader compilation alone is insufficient |
| 8 — Integration, 071–080 | SDK and renderer integration with observable frame behavior | C/C++ client checks, input/synchronization contracts, actual rendered evidence and supported-device scope |
| 9 — Robustness and performance, 081–090 | Measured latency, resource use, stability, and targeted optimizations | Versioned protocols, raw timing distributions, held-out regression gates, available-hardware measurements |
| 10 — Independent audit, 091–100 | Evidence-based maturity assessment and justified next campaign | Independent findings, unresolved blockers, claim-to-artifact traceability, prioritized follow-up assignments |

## Immediate priority

A001–A050 are independently accepted. The complete CPU data/training/spatial pipeline and advanced architecture evidence have been freshly verified; see [the 50-assignment milestone](docs/MILESTONE_50.md). The architecture study supports no model promotion.

The next step is independent review of the complete Wave 5 handoff, followed by the registered temporal assignments A051–A060 once the transition and resource gates permit. Their priorities are history lifecycle, motion-vector reprojection, depth-aware rejection, ghosting/jitter behavior, a bounded temporal prototype and independent correctness review. See [Next wave](NEXT_WAVE.md) for exact objectives and evidence requirements. Runtime, renderer integration, robustness and final audits remain later waves.

## Scope beyond the current campaign

Vendor support is a long-term compatibility objective, not a claim that AMD, Intel, or NVIDIA devices were tested. Real-time performance requires end-to-end measurement on named hardware and workloads. Frame generation is deferred until core upscaling quality and temporal stability justify a separate research subsystem.

Completing a campaign measures completion of its accepted assignments. Production readiness requires the subsystem-specific evidence defined in [Project status](PROJECT_STATUS.md), including operational and compatibility validation beyond a single development session.
