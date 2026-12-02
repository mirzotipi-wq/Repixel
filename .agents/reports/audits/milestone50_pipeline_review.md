# Independent pipeline verification at 50 accepted assignments

Reviewer: `/root/pipeline_audit` (a genuinely spawned independent worker).
Executable source: `c660d06c9a0e08ad46d1e0e28620d0a4a8fcddf7`.

The current CPU spatial research workflow reproduced successfully. The assignment
count and canonical acceptance history were not changed by this review. No model
is promoted, and no new assignment is claimed.

## Fresh execution

| Segment | Observed work | Result |
| --- | --- | --- |
| A040 data/training/checkpoint/inference/evaluation tests | 9 tests and 258 subtests; four training invocations and eight actual optimizer updates | All passed; no skipped tests |
| Inference CLI within A040 | Eight successful calls covering two architectures, native 2x/4x and full/halo-tiled paths; two expected refusals | Correct hashes, provenance, geometry, coverage and output consistency |
| Independent A040 arithmetic | 20 metric rows and 216 scalar interpolation probes | Matched the tested numerical contracts |
| Fresh A049 comparison | 28 trials across seven families, two scales and two seeds; 48 actual optimizer updates | Completed with preserved selected configurations |
| Historical A049 comparison | 175 non-timing fields, including complete configurations, states, losses, predictions, metrics and dataset identities | All reproduced exactly in the observed pinned CPU environment |
| Saved A049 evidence | 20 input arrays, 56 predictions and 24 model states | Every artifact verified |
| Independent A049 arithmetic and saved-state replay | 5,760 scalar box means, 56 image metric rows, 168 channel SSIM values, 48 learned output replays and eight scalar bilinear outputs | Learned output replays were byte-identical; metric differences stayed below their declared floating-point tolerances |

Total new optimizer work for this independent review: **56 updates**, consisting
of eight A040 updates and 48 A049 updates. All subsequent receipt, archive,
scalar-metric and saved-state verifications performed **zero optimizer updates**.
These counts are separate from the coordinator's broader regression run.

## Durable reproduction

The complete regenerated A049 experiment is retained in
`milestone50_pipeline_artifacts.tar.gz`: 136 regular files, 4,470,065 uncompressed
bytes and 1,883,956 compressed bytes. The receipt binds the archive and every
member by byte count and SHA256. It includes the exact environment, commands,
source hashes, test outcomes, independent arithmetic and original verifier code.

With the pinned CPU development environment installed, run from the checkout:

```bash
.venv/bin/python .agents/reports/audits/milestone50_pipeline_verify.py
```

This uses a fresh temporary directory beneath ignored `build/`, checks archive
paths and sizes before writing regular files, loads pickle-free model states,
replays the outputs, recomputes independent arithmetic, and removes only its own
temporary directory. It performs no training or acquisition. A custom temporary
parent may be supplied with `--scratch-parent`.

## Findings and limits

No blocking runtime defect was found in the reproduced paths. The README's old
48/100 status is a documentation discrepancy for the coordinator to reconcile.
The historical A050 verifier expects the historical 49-accepted preacceptance
state; this review does not relabel a modified historical script as a current
A050 execution. Instead, it reproduces and retains current A049 evidence directly.

The first reviewer-only arithmetic script attempted to subtract two Python lists
returned for SSIM channels. That verifier invocation failed before completion,
performed zero optimizer updates, and its traceback is preserved in the receipt.
Explicit array conversion fixed the reviewer script; subsequent checks passed.
No implementation, data, result, accepted evidence or campaign policy was changed.

The regenerated numerical evidence supports the original limit: every trained 2x
candidate has worse held-out pooled PSNR than the bilinear control in this tiny
study, while all 4x differences remain below 0.001 dB. It establishes functioning
CPU research plumbing, not representative quality, neural superiority, temporal
reconstruction, GPU execution, renderer integration or production readiness.
A040 per-test temporary files were cleaned only after all assertions completed;
its observed identities and detailed checks remain in the receipt. The regenerated
A049 arrays and state archives are retained for future zero-update verification.
