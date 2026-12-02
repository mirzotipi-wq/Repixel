# Milestone 70 continuation handoff

**53/100 assignments accepted.** Exactly A001–A053 have independent report-bound acceptance. The [Wave 5 transition](.agents/reports/waves/05_audit.json) is approved. The current target is A001–A070; no acceptance requirement is relaxed.

## Current work

A054 depth rejection, A055 clipping and A058 temporal metrics are active. A056 jitter/TAA and A057 neural temporal fusion follow their interfaces. A059 integrates the accepted components into real bounded training/inference and checkpoint continuation. A060 independently audits the temporal workflow. Wave 7 cannot start until that wave is accepted and its complete handoff is separately reviewed.

Read AGENTS.md, PROJECT_STATUS.md, canonical `.agents/state/project_state.json`, the latest wave context and the registered assignment context. Do not initialize replacement campaign state or count allocations as completed work.

```bash
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
python3 -S scripts/validate_repository.py all
```

## Numerical contracts

Keep finite FP32 linear-SDR CHW/NCHW, native scales 2/4 and unclipped predictions. Temporal fixtures use their distinct analytic point-sampling protocol; they are not exact box-mean spatial pairs. Backward vectors are jitter-free normalized current-to-previous UV. Current reconstruction replicates borders; history requires every active bilinear tap in bounds and valid. A052 preserves separate tap depth/ID/age; A054 must compare predicted previous-view depth with each active historical tap before any averaging.

A051 owns immutable HistoryState and compatible-frame resets. Explicit None/missing auxiliary fields must force rejection/fallback. No invented camera-transform requirement replaces the supported supplied-motion/depth path. Exposure1 is the accepted SDR boundary; other exposure is rejected. Original global translation flow is optional and limited; its confidence is not a calibrated probability.

## Evidence and publication

The clean initial source passed 709 tests/3,414 subtests with two explicit skips. Fresh assignment reviews are separate source-bound evidence. Software Vulkan is a CPU device and currently has enumeration evidence only. Neither CPU smoke training nor completion percentages establish useful neural quality or real-time performance. The prior architecture comparison still supports no model promotion.

Main is the only repository branch. Use scoped detached worktrees, independent reviews and combined verification. Publication uses the linked GitHub account with exact reviewed tree checks and a lease on current main; preserve concurrent work.

## Resources

The original campaign clock and accounting remain unchanged. The existing deadline is 2026-12-02 21:00:16.561446 UTC; reviewed allowances are 86,400 total wall seconds, 28,800 cumulative owned-local command seconds, and three concurrent assignments. API/GPU allowances remain zero. Check resources before allocation. No request or pause silently resets the clock.
