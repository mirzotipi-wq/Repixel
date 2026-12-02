# Bounded CPU training and reproducibility

## Available workflow

A021–A030 provide provenance-checked original data, aligned CPU datasets,
injected FP32 MSE training, pickle-free checkpoints, immutable experiment records,
CPU reproducibility controls and independently reproduced P0 integration. A031 and
A032 implement the selected native 2x/4x spatial models. The accepted A037 adapter
now composes those components into a bounded training command with exact resume.
There is no accepted useful-quality trained model, GPU training backend or
real-time graphics result. Original scalar and spatial fixtures establish the
tested numerical and recovery behavior. The current continuation permits these
bounded CPU checks; see [the continuation contract](docs/CONTINUATION_80.md).

## Spatial training command

The implementation is [training/train_spatial.py](training/train_spatial.py), with
a complete default recipe in [configs/training/spatial.json](configs/training/spatial.json).
It accepts `Plain24-R` or `Res16x3-R` at native scale 2 or 4. Model configurations
declare the complete fixed architecture, initialization, geometry, parameter count
and linear-SDR input contract; unsupported settings reject.

The default `spatial-mse-plumbing-v1` recipe uses CPU FP32, Adam with learning rate
0.001 and betas `[0.9, 0.999]`, MSE, batch size 1, accumulation 2, four absolute
optimizer steps and a 15-second cooperative engine limit. It uses seed 19,
deterministic execution and one Torch thread. The finite source order is ascending
sample ID over the train split; eight epochs and logical input batches of three
are declared separately from the engine microbatch size.

Supply an independently reviewed full config, combined split manifest, raw-data
root and expected hashes. This command never creates missing samples or acquires
data. Inputs are original A024-style identity pairs with embedded source manifests,
uncropped HR targets and exact A023 box-mean LR. Train samples must share shapes;
validation/test records remain in the combined manifest for identity and leakage
checks, but their arrays are not read for optimizer updates. Raw paths are opened
component by component beneath the supplied root, rejecting links and traversal.

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=src \
  python training/train_spatial.py \
  --config configs/training/spatial.json \
  --manifest approved-data/manifest.json --data-root approved-data \
  --tracking-dir run-artifacts \
  --expected-config-hash "$FULL_CONFIG_SHA" \
  --expected-manifest-hash "$MANIFEST_SHA" \
  --expected-protocol-hash "$PROTOCOL_SHA"
```

The three shell variables above represent the caller's reviewed identities; they
are not optional placeholders the program fills from a checkpoint. Config and
manifest hashes use sorted compact UTF-8 JSON, `ensure_ascii=False`,
`allow_nan=False`, with no trailing newline. The protocol hash identifies the
exact reviewed `research/implementation_spec.md` bytes. The complete config hash
binds model, optimizer, seed, data order and engine settings. The tracker's separate
seven-key engine hash has a narrower meaning; `source_hashes.run_config` binds the
full recipe. Exact executed code hashes and observed worktree dirtiness accompany
Git HEAD, which denotes checkout ancestry when files are uncommitted.

For a bounded original-fixture example, inspect the explicitly invoked
`original_fixture` helper and CLI test in
[tests/test_spatial_training.py](tests/test_spatial_training.py). Those tiny
nonconstant formulas are correctness fixtures, not a representative training set.

Resume uses the same complete config and manifest plus `--resume-checkpoint PATH`
and `--expected-checkpoint-hash BODY_SHA`. The checkpoint's body hash is distinct
from its whole-file SHA256. Loading verifies one bounded snapshot and requires the
exact terminal parent history. It restores validated CPU FP32 model tensors, Adam
moments/hyperparameters, the committed sample cursor and Python/NumPy/Torch RNG.
RNG restoration follows object construction. The absolute target remains unchanged;
resuming creates a new child invocation, preserving parent files.

Checkpoint files live under `TRACKING_ROOT/checkpoints/`; immutable event
directories contain only tracker records. A post-step hook records a committed
cursor even when cancellation prevents a later callback. Pending accumulation is
discarded and replayed after resume. Unknown optimizer state, nonfinite weights or
checkpoint-write failure cannot produce a claimed successful resumable result.

Runs beyond 32 steps, 60 engine seconds or 32 epochs require the explicit
`--allow-long-run` flag and remain subject to finite implementation ceilings and
separate campaign authorization. The flag grants no GPU or spending permission.
No long run was used for A037 acceptance. Limits are cooperative and do not bound
blocking kernels, callbacks or filesystem calls; process-global runtime controls
are not transactional, and parent history paths are not relocatable.

Independent A037 verification passed 17 tests and 45 subtests with 45 returned
optimizer updates across 29 invocations. At both architectures and scales, three
uninterrupted updates exactly matched one interrupted plus two resumed updates in
model, Adam state, global RNG, cursor and predictions. The checks include actual
head/trunk changes and failure boundaries. These source-bound results are retained
in [the author report](.agents/reports/agents/037.json) and
[independent review](.agents/reports/audits/review-A037-continuation.json).
This MSE recipe does not execute the deferred twelve-run Adam-L1 S1 study or establish
useful reconstruction quality.

## Configure reproducibility before constructing the run

The public API is:

```python
from repixel.training.reproducibility import configure_cpu

environment = configure_cpu(2026, threads=1, deterministic=True)
```

Call it before constructing the model, optimizer, shuffled data or stochastic
transforms. It seeds Python's global `random`, NumPy's legacy global RNG and
PyTorch's default **CPU** generator. It sets and reads back Torch intra-op and
inter-op thread counts, enables deterministic algorithms with errors rather than
warnings for known unsupported operations, and returns a JSON-compatible record.
`deterministic=False` explicitly disables that enforcement and is recorded.
Integer seeds must be in `0..2**32-1`, and integer thread requests in `1..64`.
The practical thread cap rejects oversized requests before runtime imports or
mutation; choose a count compatible with the recorded CPU affinity and run budget.
Booleans are rejected as seeds/thread counts.

Imports remain lazy. Importing this module works with the standard library alone;
calling it without NumPy or optional PyTorch raises a clear dependency error
before seeds/settings change. The CPU generator is seeded directly: this function
does not seed GPUs, initialize their runtime, choose a device or start training.

PyTorch allows setting inter-op threads only once, before inter-op work. Repeating
`configure_cpu` with the same **actual** inter-op count works because it skips that
setter. An attempted incompatible change after initialization raises with a
new-process instruction before changing other controls or RNGs. Always configure
early. Configuration is process-global and is not transactional: a successful
initial inter-op change cannot be rolled back after a later runtime failure.
Do not configure concurrently with another training thread.

### Process startup and truthful environment records

Launch a fresh process with startup controls, for example:

```bash
PYTHONHASHSEED=2026 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python -m pytest tests/test_reproducibility.py -q -s
```

`PYTHONHASHSEED` takes effect when Python starts. Changing `os.environ` later does
not change this interpreter's hash secret. The function leaves it untouched and
records the observed variable, the interpreter's hash-randomization flag, and
`effective_seed=null`: the environment value alone cannot prove the effective
startup seed. Likewise, recorded OpenMP/MKL/OpenBLAS variables are observations;
set them before runtime imports. Torch's two thread counts do not constrain all
NumPy BLAS pools or every OS thread.

The record includes actual requested/read-back settings, CPU initial seed,
Python/NumPy/Torch versions, OS/kernel/architecture/distribution, CPU/affinity
counts and CUDA build metadata. GPU runtime availability is deliberately not
probed. It records no memory, step or wall limit as enforced: those remain the
engine's and process supervisor's responsibility. Attach the returned record to
A028's `provenance["environment"]`; preserve source, config, protocol and manifest
hashes alongside it. See [experiment tracking](experiments/README.md).

### Scope of reproducibility

A fixed global seed does not seed independent `numpy.random.default_rng()` or
`torch.Generator` instances. Supply their seeds explicitly and retain their states
when they affect a run. Keep dataset order, source/split manifests and software
versions fixed. A025's loader worker seeding must also be explicit; the conservative
CPU preset uses zero worker processes. Parallel reductions, unsupported operators,
uninitialized memory and version/hardware changes remain possible differences.
Deterministic enforcement covers operations supported by the installed runtime;
it is not a cross-platform or cross-version bitwise guarantee.

The focused test starts **two fresh CPU processes**, each with seed 2026 and one
Torch intra/inter-op thread. Each constructs an original scalar phase model with
Torch-random initialization, Python-random backgrounds and NumPy-random phase
amplitudes, then performs four real SGD updates through A026. It compares initial
and final parameters, every committed parameter value and every loss with
`atol=1e-8, rtol=0`, and requires actual nonzero parameter change, matching data
hashes and four callback/update records. These eight updates are an A029 unit
fixture, not P0. A separate process checks repeated configuration, different-seed
streams, locked inter-op rejection, hash-startup semantics, strict deterministic
flags and CPU-only seeding. Process timeouts bound the checks. See the exact local
results in [.agents/reports/agents/029.json](.agents/reports/agents/029.json).

## Runnable CPU preset and disabled GPU proposals

[`configs/training/resource_presets.json`](configs/training/resource_presets.json)
selects `cpu_smoke` by default. It contains an exact seven-key A026 configuration:
CPU, FP32, MSE, batch size 1, accumulation 1, four absolute steps and 45 seconds
per engine invocation. Its reproducibility settings select seed 2026 and one
thread; its startup environment fixes hash/BLAS/OpenMP settings. The focused
training test executes this preset now.

```python
import json
from pathlib import Path
from repixel.training.reproducibility import configure_cpu

presets = json.loads(Path("configs/training/resource_presets.json").read_text())
preset = presets["presets"][presets["default"]]
environment = configure_cpu(**preset["reproducibility"])
engine_config = preset["engine_config"]
# Pass only engine_config to train_steps; construct approved data/model separately.
```

The 1 GiB CPU RSS ceiling is a planning constraint, **not enforcement**. Peak RSS
is unmeasured and stays `null`. Reserve remaining campaign resources before work,
retain finite step/wall budgets and a cancellation callback, and use an external
process supervisor for hard time/memory enforcement. A026's wall checks are
cooperative: an individual operation can overrun the deadline. A preset neither
authorizes a larger experiment nor resets any campaign allowance.

All GPU entries are disabled, require explicit authorization and have no runnable
engine configuration. A026 accepts only CPU FP32. Their capacity labels describe
hypothetical devices, not detected or tested hardware:

| GPU proposal | VRAM capacity | Planning working budget | LR patch / batch | Illustrative tensor bytes |
| --- | ---: | ---: | --- | ---: |
| `gpu_4gib_proposal` | 4 GiB | 2 GiB | 64×64 / 1 | 5,584,128 |
| `gpu_8gib_proposal` | 8 GiB | 4 GiB | 128×128 / 2 | 42,284,288 |
| `gpu_12gib_proposal` | 12 GiB | 6 GiB | 192×192 / 2 | 94,713,088 |
| `gpu_24gib_proposal` | 24 GiB | 12 GiB | 256×256 / 4 | 335,885,568 |

Every figure in the last column is **estimated and unmeasured**. It assumes the
prospective 4× Res16x3-R's 21,328 parameters from the accepted research, FP32
weights/gradients/two Adam moments, eight live LR 16-channel activation buffers
and four live HR RGB buffers. For LR side `p` and batch `b`, the arithmetic is
`16*21328 + 4*b*p**2*(8*16 + 4*3*4**2)` bytes. The activation counts are a planning
assumption, not an observed autograd graph. See [the model research](research/cnn_residual.md)
and [the reconciled protocol](research/implementation_spec.md).

Total peak VRAM and measured peak VRAM remain `null`. Backend workspaces, actual
tensor lifetimes/copies, allocator fragmentation/caching, context/library memory,
display use and other processes are omitted. These estimates do not establish
that a workload fits. GPU implementation, source/license approval, a finite
authorized profiling run and observed peak memory are prerequisites to enabling
a GPU recipe. Expensive training, GPU jobs and paid APIs require authorization;
no preset or CI test starts them automatically.

## Data, checkpoint and evidence contracts

Before acquiring data or weights, create the approved source/license manifest
with source URL/version, license reference, attribution, intended use,
redistribution limits and checksums. Original code's Apache-2.0 license supplies
no missing external rights. Keep related images, frames and derived crops within
one source-disjoint split; record generator/formula, seeds and transformations.
See [data manifests](datasets/manifests/README.md) and [dataset acquisition](datasets/README.md).

A run must record data/split/degradation, architecture/initialization, objective,
optimizer/schedule, batch/accumulation, precision, stop rules, environment,
checkpoint lineage and held-out evaluation protocol. A decreasing training loss
is evidence of optimization only. Useful image-quality, hardware and latency
claims require their own accepted evaluation; see [benchmarks](BENCHMARKS.md).

A027 checkpoints contain the full configuration and manifest with canonical JSON
hashes, model/optimizer/scheduler state, global Python/NumPy/CPU Torch RNG states,
absolute completed steps, source/protocol hashes, lineage and the next-sample
cursor `{batch_index, sample_offset}`. The format is bounded, typed JSON plus
numeric bytes; it does not use pickle. Loading validates but does not mutate the
model or restore RNGs automatically. Consult the exact payload in
[`checkpoint.py`](src/repixel/training/checkpoint.py).

For resume, configure the CPU runtime first, reconstruct model/optimizer/data,
load validated states, then restore the saved RNG states immediately before
continuing at the saved cursor and absolute step count. Calling `configure_cpu`
after RNG restoration would overwrite checkpoint progress. Save at a committed
optimizer boundary with no pending gradients. Custom generators and prefetch
queues need caller-owned state; they are not captured by A027.

A028 starts with `start_run({**engine_config, "tracking_dir": path}, provenance)`.
Append `{"status": "running"}` immediately before training, forward actual A026
callback mappings, save a checkpoint before the terminal event, attach the
returned checkpoint checksum to the engine result, and call `finish_run` with
that actual result. A resumed run is a new child preserving its parent's immutable
history. Never relabel a failed/interrupted result as completed or substitute
zero for unmeasured memory, compute or billing.

## Focused verification

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest tests/test_reproducibility.py -q -s
PYTHONPATH=src python -S -m unittest discover -s tests -p test_reproducibility.py -v
python -m ruff check src/repixel/training/reproducibility.py tests/test_reproducibility.py
python -m ruff format --check src/repixel/training/reproducibility.py tests/test_reproducibility.py
```

The standard-library invocation runs import/config/preset checks and explicitly
skips the two runtime tests. The Ubuntu 24.04 CPU-neural CI profile installs Torch
and executes both; the ordinary lightweight profile collects them without Torch.
Local Linux execution is not evidence of a local Ubuntu host or GPU execution.
