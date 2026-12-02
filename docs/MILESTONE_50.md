# Verified 50-assignment milestone

## Outcome and source boundary

RePixel has **50 independently accepted assignments out of 100**, A001–A050. Those acceptances already existed on public main at `c660d06c9a0e08ad46d1e0e28620d0a4a8fcddf7`; this follow-up verifies the end-to-end implementation and evidence, corrects stale summaries, and adds a progress-consistency regression gate. It does not manufacture additional acceptances or count review workers as completed assignments.

The canonical state remains revision 126. A051–A100 are pending, with no active assignments. The Wave 5 handoff is complete and ready for independent transition review; entry to Wave 6 is still unapproved. The source-bound records below preserve earlier results separately from this fresh verification.

## What was actually checked

| Boundary | Fresh observed result | Retained evidence |
| --- | --- | --- |
| Complete CPU regression | **701 tests and 3,396 subtests passed** in 75.91 seconds; Ruff lint and formatting passed | [Integrated receipt](../.agents/reports/audits/milestone50_integrated.json) |
| Governance and acceptance | **145 standard-library tests**, **2,372 independent integrity checks**, 50 matching accepted reports, 51 report snapshots and 21 completion-artifact hashes | [Acceptance audit](../.agents/reports/audits/milestone50_acceptance_audit.json) |
| Data → training → checkpoint → image inference | **9 focused tests and 258 subtests**; four training invocations, eight real optimizer updates, eight successful full/tiled CLI calls, two expected refusals and 20 independently checked metric rows | [Pipeline review](../.agents/reports/audits/milestone50_pipeline_review.md), [complete receipt](../.agents/reports/audits/milestone50_pipeline_receipt.json) |
| Architecture experiment reproduction | **28 trials and 48 real optimizer updates**; 175 retained non-timing fields reproduced exactly | [Pipeline receipt](../.agents/reports/audits/milestone50_pipeline_receipt.json) |
| Saved artifacts and numerical replay | **20 inputs, 56 predictions and 24 model states** verified; 48 learned outputs replayed byte-for-byte; 5,760 independent box means and 56 independently checked metric rows | [Retained artifacts](../.agents/reports/audits/milestone50_pipeline_artifacts.tar.gz), [zero-training verifier](../.agents/reports/audits/milestone50_pipeline_verify.py) |
| Native SDK | Release build and installation; **2 CTests**, including 41 C++ contract checks; relocated installation used successfully by separate C and C++ consumers | [Native/package receipt](../.agents/reports/audits/milestone50_native_packaging.json), [raw log](../.agents/reports/audits/milestone50_native_packaging.log) |
| Python distribution | **5 tests and 6 subtests**; source distribution → wheel → isolated installed imports of all 25 modules; ten functional installed-core cases at 2×/4× | [Native/package receipt](../.agents/reports/audits/milestone50_native_packaging.json) |
| Existing hosted CI | All three Ubuntu 24.04 Python jobs passed on `c660d06` | [GitHub run 46812099584](https://github.com/mirzotipi-wq/Repixel/actions/runs/46812099584) |

These runs overlap in scope; their test counts are not summed into a larger invented suite. The pipeline review performed **56 actual optimizer updates**: eight for the spatial integration check and 48 for the architecture study. The complete regression suite has separate optimizer work. Saved-artifact verification and installed-wheel smoke performed zero optimizer updates.

The local environment was Debian 13, Python 3.12.16, CPU-only PyTorch 2.15.0+cpu, NumPy 2.3.5 and Pillow 13.0.0. Native checks used GCC 14.2 and CMake 4.5.1. These local results are distinct from Ubuntu hosted CI. Exact environment and command boundaries are retained in each receipt.

Two complete-suite skips remain explicit: the local sandbox denies Unix sockets needed for Torch tensor file-descriptor sharing, and the optional JSON Schema validator was absent from the isolated pinned environment. Neither skipped check is reported as passed. The authoritative standard-library state/report gates did run.

## Reproduce the workflows

Install the pinned CPU environment from [the README](../README.md#run-the-complete-cpu-example). The following commands start no pending campaign assignments and acquire no external dataset or pretrained weights.

### Execute the bounded spatial example

From the repository root, choose an output directory that does not exist:

```bash
PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python benchmarks/spatial.py \
  --output-dir outputs/spatial-demo-001 \
  --expected-protocol-hash cdfc1645decd0ba8990179440fa9ff82feef721849dd5756f51d2bebece620b9
```

The benchmark creates original source manifests and LR/HR pairs, trains both selected architectures at both scales, saves and loads checkpoints, reconstructs held-out inputs, evaluates neural and interpolation outputs, and retains raw artifacts plus `result.json`. This is eight real optimizer updates. The protocol refuses overwrite and records incomplete/failed progress explicitly.

Checkpoint recovery is tested separately by `tests/test_spatial_training.py`, `tests/test_checkpoint.py` and the complete regression suite. The example alone does not claim to exercise every recovery or negative case.

### Recheck the retained architecture experiment without training

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python .agents/reports/audits/milestone50_pipeline_verify.py
```

The verifier validates the archive and its 136 regular-file identities, extracts into a bounded temporary directory, loads pickle-free model states, reproduces all 48 learned predictions, and checks independent acquisition/interpolation/metric arithmetic. Temporary extraction is cleaned up. Its result explicitly reports `optimizer_updates_performed: 0` and the blocked promotion decision. The archived model states are diagnostic evidence, not released trained weights or a replacement checkpoint format.

The archive contains 4,470,065 uncompressed bytes in a 1,883,956-byte compressed file. The receipt binds the archive and each member by SHA-256. The original A049 author evidence remains unchanged. The new retained reproduction removes dependence on the former task-local raw artifact directory for this verification path.

### Check current acceptance and progress summaries

```bash
python -S scripts/validate_repository.py all
python -S scripts/validate_repository.py progress
python .agents/orchestration/orchestrator.py audit --state-dir .agents/state
```

The new progress gate derives acceptance from the canonical state and the existing report/review audit. It checks one explicit current count in README, PROJECT_STATUS, HANDOFF and NEXT_WAVE. A number typed into a document cannot substitute for an accepted report. The gate reads state without changing it or creating a lock file. Its regressions cover stale totals, invalid reviews, missing/forged report evidence, malformed state and mutation avoidance.

## Corrections in this follow-up

The public README and NEXT_WAVE text were still describing 48 accepted assignments and active A049/A050 work. The capability matrix still described the initial foundation, marking implemented data/training/spatial paths as absent. Current summaries, the capability assessment, architecture map, roadmap and changelog now describe the verified 50-assignment state. Historical source-specific reports, policy migrations and accepted snapshots remain intact.

The milestone adds durable reproduction evidence and a check against future progress drift. It does not alter selected model factories, accepted neural implementations, optimizer behavior, campaign state or the resource policy. Three actual independent audit/reproduction workers were used; this is distinct from any earlier planned eighty-worker campaign.

## Quality and remaining work

The repeated tiny architecture study supports **no model promotion**. Every trained 2× candidate worsened held-out pooled PSNR relative to bilinear. The 4× differences stayed below 0.001 dB. The experiment used two updates and two analytic held-out image families; it establishes numerical reproducibility rather than natural-image quality, statistical superiority or deployment performance.

Useful trained reconstruction quality, learned perceptual evaluation with approved weights, temporal reconstruction, GPU inference, renderer/game integration and representative hardware performance remain unestablished. Native code currently validates buffers without processing pixels. The next registered work is the temporal wave, after its separate transition review and current resource check. See [Next wave](../NEXT_WAVE.md) and [Roadmap](../ROADMAP.md).
