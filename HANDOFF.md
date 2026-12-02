# Milestone 50 handoff

**50/100 assignments accepted.** A001–A050 have independent report-bound acceptance. The fresh [milestone verification](docs/MILESTONE_50.md) verifies the existing ledger and executable workflows. It leaves the acceptance count, accepted reports, model selections and resource policy unchanged. A051–A100 remain pending.

## Start here

Read [AGENTS.md](AGENTS.md), [Project status](PROJECT_STATUS.md), canonical `.agents/state/project_state.json`, and the [Wave 5 concise handoff](.agents/reports/handoffs/wave_05_context.md). Inspect the exact registered next assignment and its context before implementation.

```bash
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
python3 -S scripts/validate_repository.py all
```

Canonical revision 126 records campaign status `running`, fifty accepted and fifty pending tasks, with zero active assignments. Existing report snapshots and reviews remain immutable. Do not recreate state, repeat accepted assignments to inflate progress, or treat historical planned dispatch counts as active workers.

## Next gate

All ten Wave 5 assignments are accepted. Its complete revision-126 archive and concise context are `ready_for_review`; **Wave 5 transition approval is still pending**. The previous `.agents/reports/waves/04_audit.json` authorized Wave 5, not Wave 6. No `.agents/reports/waves/05_audit.json` has been issued.

A separate reviewer must verify the frozen Wave 5 source/context bindings and next-wave requirements before temporal work begins. [NEXT_WAVE.md](NEXT_WAVE.md) lists the registered A051–A060 objectives. This verification did not allocate or start any of them.

## Preserve these implementation contracts

- Use finite CHW/NCHW FP32 linear-SDR RGB, native scales 2 and 4, exact stored-pair identity, and unclipped predictions for loss/evaluation. Preserve the frozen half-pixel bilinear baseline and source-disjoint manifests.
- Plain24-R and Res16x3-R remain the selected experimental factories. Four advanced families remain separate experimental identities; A049/A050 promoted no candidate or weights.
- Preserve full checkpoint/config/manifest/source identity and terminal parent history when resuming. Checkpoint BODY hashes and whole-file hashes have different meanings.
- A042 channel attention uses global pooling; existing CNN halo rules do not prove tile equivalence for it. Window-transformer alignment/window boundaries likewise need their own tiling evidence.
- A024 sequence fixtures provide normalized motion, predicted previous-frame depth and validity masks directly. Inspect their accepted schema; do not require invented camera-transform fields.
- Fixed-feature perceptual proxies and synthetic artifact screens remain diagnostics. Learned perceptual weights, representative quality, temporal stability and GPU performance are unestablished.

## Verification and retained evidence

The complete baseline passed **701 tests and 3,396 subtests**, with one Unix-socket capability skip and one optional JSON Schema dependency skip. Focused independent checks exercise actual training and image inference, reproduce the architecture comparison, and verify native and Python installation. See [the milestone report](docs/MILESTONE_50.md) and its linked source-bound receipts for exact commands and limits.

Historical evidence is preserved. The new architecture reproduction retains its raw outputs and model-state artifacts, with archive hashes, for later independent inspection. Fresh reports are supplements; they do not replace or retroactively rewrite accepted author evidence.

## Resources and publication

The original campaign clock is **2026-12-01 21:00:16.561446 UTC**. The reviewed policy allows 86,400 total wall seconds (ending 2026-12-02 21:00:16.561446 UTC), 28,800 cumulative owned-local command seconds and three concurrent assignment workers. Check the actual remaining budget before future allocation. A pause, restart or new request does not silently renew the campaign; any necessary policy change retains its separate reviewed process. Paid API/GPU allowances remain zero, and external data/weights require artifact-specific authorization.

`main` is the only branch. Use scoped detached worktrees, independently review changes and verify the combined tree before publication. Compare remote main before pushing so concurrent work is preserved. Checkpoint reviewed work regularly and retain the exact source/test/evidence relationship. The repository has no unattended external-agent provider service.
