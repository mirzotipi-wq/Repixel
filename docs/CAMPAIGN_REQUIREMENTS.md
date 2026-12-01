# RePixel campaign requirements

This concise transcription preserves the uploaded user mandate after the initial local workspace disappeared. It records requirements, not implemented capabilities.

## Mission

Build an open-source, vendor-independent neural graphics upscaling engine, progressively developing ML architectures, training, spatial super-resolution, temporal reconstruction, inference and rendering. DLSS, FSR and XeSS are long-term comparison targets; superiority must never be claimed without valid measurements.

Linux exclusively, Ubuntu 24.04 primary development/CI target. No Windows/macOS runners or unnecessary platform matrices. Use Python, PyTorch, C++, Vulkan and appropriate minimal Linux dependencies. Preserve existing work and reproducibility. No fabricated tests, benchmarks, training, independent agents or placeholder completion. No secrets, uncontrolled recursion or unlimited spending.

## 100 assignments in ten sequential waves

Each wave has ten distinct engineering identities. Use actual independent agents where supported and honestly labeled sequential assignments otherwise. Each identity has a specialization, responsibilities, permitted write scope, measurable objective and acceptance criteria. Isolate changes with worktrees; integrate reviewed changes into the main development branch after quality gates pass. Coordinate overlapping critical files and adapt next tasks to previous evidence.

1. **Foundation:** repository, Linux environment, dependencies, orchestration, tests, architecture, objectives and capability matrix.
2. **Research:** SR, CNNs/residual/subpixel/attention, spatial/temporal reconstruction, motion vectors, depth, anti-aliasing, optical flow, HDR and actionable specs; review licenses.
3. **Data/training:** acquisition and licensing manifests, HR/LR pairs, synthetic renders, degradation, augmentation, PyTorch loaders, mixed precision, checkpoints, tracking, resumption, reproducibility and memory-aware configurations.
4. **Spatial SR:** lightweight CNN/residual models, features/reconstruction/efficient native 2x/4x upsampling; bicubic/Lanczos baselines; PSNR/SSIM/perceptual evaluation; real training/inference.
5. **Advanced experiments:** residual dense, attention and lightweight transformer architectures, multiscale fusion, perceptual loss, edge preservation, artifact suppression and architecture optimization. Equal datasets/budgets; promote only measured improvements.
6. **Temporal:** accumulation, motion reprojection, optical flow, history rejection, disocclusion, ghosting suppression, stability, jitter, depth-aware reconstruction and TAA; synthetic motion/evaluation. No premature production claims.
7. **Runtime:** C++ integration, ONNX, Vulkan compute, memory/tensors, FP32/FP16, appropriate quantization/fusion, asynchronous execution, shader optimization, capability detection and CPU fallback; no proprietary GPU requirement.
8. **Integration:** Vulkan demo, SDK C/C++ interfaces, render targets, motion/depth contracts, exposure/HDR, synchronization, dynamic resolution, debug views and quality modes; interactive Linux native/conventional/neural comparison.
9. **Optimization:** latency, utilization, VRAM/bandwidth, quality/temporal regressions, synchronization, precision, shaders, CPU overhead and edge cases. Measure available hardware only; distinguish theory/simulation/measurement.
10. **Independent audit:** architecture, debt, incomplete work, assumptions, security, performance and maturity; generate the next campaign from actual remaining work.

## Persistent system

Maintain .agents/config (system, registry, gates, limits), orchestration (orchestrator, scheduler, dispatcher, dependency graph, context, conflicts, budgets, waves), intelligence (knowledge, ADRs, failures, successes, lessons, research), improvement (evaluation, strategy proposals, prompts, regressions, history), state (project, tasks, agents, waves, capabilities), reports (agents, waves, audits, benchmarks, handoffs), prompt templates, schemas and tests.

Provide start/inspect/pause/resume/audit CLIs, durable scheduling/execution records, recovery, checkpoints, structured communication, focused bounded contexts, dependency-aware parallelism, timeouts, retries, token/API/compute limits, graceful interruption and human termination. Expensive training requires manual authorization; hosted standard runners are not assumed to have GPUs. Execution adapters must reflect actual available capabilities.

Every agent produces Markdown and JSON covering identity/specialization, objective, initial state, received context, investigations/research, decisions/alternatives, tools, created/modified files, implementation/reasoning, commands/tests/actual results, benchmark methodology/results, encountered problems/failed approaches, limitations/debt, next tasks/detailed handoff/acceptance, commit references and completion evidence. Completion requires evidence.

Every wave handoff includes completed/partial/failed work, architecture/tree/build/test state, maturity, discoveries, defects, limits, dependencies, risks/debt, lessons, recommended architecture and prioritized next-ten assignments with exact instructions/tests/acceptance. The next wave consumes this handoff before development.

## Controlled improvement

Inspect repository/results, identify weaknesses, refine assignments, dispatch, implement, test/benchmark, independently review, update knowledge/instructions and generate the next wave. Improve prompts, decomposition, context, methodology, tests, priorities, architecture decisions, scheduling, reviews, docs, resources and benchmarking using measured failures/successes.

Changes to orchestration policy require version control, independent review and passing tests before activation. Preserve previous strategies for rollback. Never weaken gates for apparent completion. This improves engineering workflow and does not pretend to modify the assistant's underlying model weights.

## Evidence, CI and documentation

Keep README, AGENTS, ARCHITECTURE, ROADMAP, CHANGELOG, PROJECT_STATUS, DEVELOPMENT, RESEARCH, BENCHMARKS, TRAINING, KNOWN_ISSUES, TECHNICAL_DEBT, LESSONS_LEARNED, NEXT_WAVE, HANDOFF, CONTRIBUTING and SECURITY synchronized with source. Maintain ADRs and continuation context that a fresh session can use without chat memory.

Use meaningful modular source/config/data/model/training/inference/runtime/shader/renderer/SDK/benchmark/evaluation/example/research/script/test/docs/third-party structure. No empty files, artificial volume or meaningless scaffolding.

Ubuntu-only CI covers relevant Python/native/integration/static/format/security/model-shape/CPU-inference/small-deterministic-training/shader/docs/reports/orchestration/packaging/regression checks. Use path filters, cache, concurrency cancellation and timeouts. Keep costly GPU training/hardware benchmarks separate and manually authorized. No commit-triggered recursive agent execution.

Gates require builds/tests, preserved functionality, approved dependencies, no secrets, truthful docs, reproducible quality/performance evidence, justified architecture and met criteria. Failures block affected promotion or remain explicitly unresolved.

Versioned benchmarks track PSNR, SSIM, perceptual quality, temporal consistency, ghosting, flickering, latency, throughput, GPU memory, parameter count, model bytes, training duration and computational cost. Compare interpolation and suitably licensed neural baselines with reproducible protocols.

Per-subsystem maturity: 0 unimplemented; 1 researched; 2 experimental; 3 functional prototype; 4 tested prototype; 5 pre-alpha; 6 alpha; 7 beta; 8 release candidate; 9 production. Documentation and code volume do not establish maturity.

Long-term deliverables include 2x/4x SR, temporal/motion-aware reconstruction, real-time vendor-independent Vulkan inference on Linux AMD/Intel/NVIDIA, quality modes, efficient models, lawful datasets, recipes/checkpoints, SDK, interactive demos and engine integration. Frame generation follows sufficient core quality/stability.

## Execution and continuation

Inspect first; implement real software, tests, docs, orchestration, reporting, improvement and CI; initialize and execute the campaign in dependency order. Do not stop at a plan. If limits prevent all assignments finishing, persist completed work, pending assignments, blockers and exact continuation. End each session with factual completed work, verified results, changes and unresolved issues.
