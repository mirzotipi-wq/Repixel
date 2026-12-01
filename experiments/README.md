# Local experiment evidence

`repixel.training.tracking` records local evidence for the selected CPU FP32 MSE
training contract. It uses only the Python standard library and does not start
training, acquire assets, contact a service, or authorize an experiment. The
protocol and experiment gates remain in
[`research/implementation_spec.md`](../research/implementation_spec.md) and
[`configs/research/experiment_matrix.json`](../configs/research/experiment_matrix.json).

## Public API and configuration

The frozen calls are:

```python
run_id = start_run(config, provenance)
event_id = append_event(run_id, event)
finish_run(run_id, result)
```

`read_run(run_id)` is an additional read helper. It verifies the entire stored
history and returns detached `{"metadata": ..., "events": [...]}` dictionaries.
`finish_run` returns `None`; it appends exactly one terminal event on success.
Invalid input, corrupt evidence, unsafe filesystem objects and bounded lock
timeouts raise `TrackingError`, a `ValueError` subclass.

The configuration contains exactly the seven A026 engine keys: `device="cpu"`,
`precision="fp32"`, `loss="mse"`, positive integer `batch_size` and
`accumulation_steps`, nonnegative integer `max_steps`, and finite nonnegative
`max_wall_seconds`. The step target is absolute across resume; the engine wall
budget applies to one invocation. Configuration integers are bounded by
`2**63-1`, and booleans do not count as integers.

The tracker accepts one additional storage option, `tracking_dir`. It defaults
to `experiments/runs` relative to the current working directory. Pass an explicit
directory for production composition and temporary directories in tests:

```python
run_id = start_run({**engine_config, "tracking_dir": storage_directory}, provenance)
```

`tracking_dir` is removed before the immutable semantic configuration is stored
or hashed. Pass the original seven-key `engine_config` to A026 and A027.
Canonical configuration hashing is SHA256 of UTF-8
`json.dumps(config, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
allow_nan=False)`, matching A027's configuration hash. No model or optimizer is
serialized by the tracker.

The returned `run_id` is an **absolute local directory path** ending in
`run-<32 lowercase hexadecimal digits>`. Save it unchanged: it is a persistent
locator that works after restarting Python, with no process-global registry.
Its identity is bound into the metadata and events, so moving the directory to
another absolute path is unsupported. The tracker opens only the selected run
directory, its stored parent run during resume, and the Linux boot-ID source used
for clock identity. Source-hash names are labels, not paths opened by the tracker.

## Required provenance

All provenance is explicit. Hash fields are lowercase 64-character SHA256 values;
the source commit is a full lowercase 40- or 64-character Git identity.

| Field | Meaning |
| --- | --- |
| `experiment_id` | Named experiment or explicitly labeled unit fixture |
| `protocol_id` | Named protocol governing the data, loss and measurements |
| `protocol_hash` | Digest of the selected, frozen protocol content |
| `source_commit` | Full source revision, supplied by the caller |
| `source_hashes` | Nonempty mapping of code/source labels to actual digests, including dirty source content when relevant |
| `manifest_hash` | Hash of the actual accepted A022 manifest used by the run |
| `license_register_sha256` | Digest of the applicable source/license register |
| `environment` | Nonempty JSON mapping describing the actual execution environment |
| `seed` | Explicit nonnegative integer seed |
| `start_step` | Initial completed-step count; defaults to zero for a new run and is mandatory for resume |
| `parent_run_id` | Terminal parent run directory, or `null` for a new run |
| `parent_checkpoint_hash` | A027 checksum returned when saving the parent checkpoint, or `null` for a new run |

The last two fields default to `null` for initial runs, which must start at zero.
Resume requires all three lineage fields together. The parent must be readable,
valid and terminal, and its actual completed count and terminal checkpoint hash
must match the child's `start_step` and `parent_checkpoint_hash`. Exact resume
also requires unchanged semantic configuration, experiment, protocol, source
commit/hashes, manifest, license register and seed. Environment information is
recorded afresh and is not an assertion of equivalent hardware or determinism.

Use **A027's returned checksum**, which covers its canonical checkpoint body,
for `checkpoint_hash` and `parent_checkpoint_hash`. It is not the SHA256 of the
whole checkpoint file including A027's magic and checksum lines. The tracker
records and compares this supplied identity; A027 separately loads and verifies
the actual checkpoint. If a separate whole-file hash is needed, keep it in the
surrounding artifact evidence rather than substituting it for A027's checksum.

## State transitions and engine integration

| Operation | Appended state | Evidence rule |
| --- | --- | --- |
| `start_run` | `planned` | Creation records intent; execution has not started |
| `append_event(run_id, {"status": "running"})` | `running` | May occur once, immediately before calling the engine |
| `append_event(run_id, dict(engine_step))` | `running` | Actual step must strictly advance within the absolute target |
| `finish_run` with a completed engine result | `completed` | Requires a running run, exact target, `max_steps` reason and consistent losses/counts |
| `finish_run` with failed or interrupted result | `failed` / `interrupted` | Preserves actual updates even when the last callback did not happen |
| Explicit blocked result before execution | `blocked` | Zero new steps and zero engine elapsed time; measured execution duration stays `null` |

`append_event` also accepts a complete terminal result; `finish_run` is the
clearer terminal adapter. Terminal records cannot be appended to, reopened,
replaced or silently relabeled. A stopped run needs a new child run to resume.
The configured zero-step target can complete after an explicit running event;
that record explicitly reports zero optimizer updates.

Use the engine's actual returned result, including when it reports a failure:

```python
from repixel.training.engine import train_steps
from repixel.training.tracking import start_run, append_event, finish_run

# engine_config, provenance, model, optimizer, batches, storage_directory and
# stop_requested are prepared and validated by the composition owner.
run_id = start_run({**engine_config, "tracking_dir": storage_directory}, provenance)
append_event(run_id, {"status": "running"})
result = train_steps(
    model,
    optimizer,
    batches,
    config=engine_config,
    start_step=provenance.get("start_step", 0),
    stop_requested=stop_requested,
    on_step=lambda event: append_event(run_id, dict(event)),
)
# When retaining a checkpoint, save its explicit A027 payload here and add:
# result = {**result, "checkpoint_hash": returned_checkpoint_digest}
finish_run(run_id, result)
```

This is an integration pattern, not a claim that an experiment was executed.
Invalid engine configuration/model/dependency errors can raise before the engine
returns; the composition owner must record the known failure accurately rather
than convert an exception into success. An unstarted blocked/failed/interrupted
result has `completed_steps=start_step`, `steps_this_run=0`, `losses=[]`, an
explicit `stop_reason`, and `elapsed_seconds=0`.

Step events have exactly `completed_steps`, `loss`, `samples`,
`accumulation_steps`, and `elapsed_seconds`, with optional `status="running"`.
Terminal results have `status`, `completed_steps`, `steps_this_run`,
`stop_reason`, `losses`, and `elapsed_seconds`. Optional result fields are A026's
`error_type`, `error`, and `optimizer_state_uncertain`, plus `checkpoint_hash`
and `metrics_with_domains_and_denominators`.

`completed_steps` is absolute; `steps_this_run` equals that count minus the
stored `start_step`. There must be one finite nonnegative MSE loss for every
reported update in this invocation. Recorded callback losses must agree exactly
with their corresponding final loss entries. The tracker rejects decreasing
counts or elapsed times, excess steps, missing/inconsistent losses, success with
error/uncertain-optimizer evidence, and incomplete runs labeled completed.

The final result may report more steps than the last callback. A026 counts a
returned optimizer update before its following timeout/nonfinite/callback check,
so its final result is authoritative for that update count. The tracker keeps
the result's status and all losses; it never converts an interrupted run into a
completed run merely because its absolute count reached the target.

Save the parent checkpoint **before** terminal tracking and add its checksum to
that terminal result. Then create the child with its actual parent, checkpoint
and count. Earlier measurements and checkpoint records remain unchanged.

## Timing, measurements and unknown usage

Each record has UTC `recorded_at`, a monotonic nanosecond sample, a Linux boot
identity and a writer-process identity. `started_at` comes from the first running
record; `ended_at` is present only for terminal states. `wall_seconds` is measured
monotonically from running registration, including tracker/callback time, and is
distinct from the engine's own supplied `data.elapsed_seconds`.

Same-process `process_cpu_seconds` measures process CPU elapsed over that
interval. It includes other work in the same process and is not isolated task
accounting; overlapping runs must not be summed as independent compute. A new
writer process makes whole-run CPU usage unknown. A changed boot/monotonic clock
identity makes whole-run wall duration unknown. Such values stay `null` with a
specific reason, and the original raw clock evidence remains available. The
tracker never substitutes wall-clock subtraction or zero for missing usage.

`peak_rss_bytes` and `external_usage` are always `null` with reasons: no run-local
RSS instrumentation, provider tokens, external compute or billing are measured.
An absent checkpoint digest also has an explicit reason. These records cannot
establish that outside usage or spending was zero.

The original engine data remains in each event's `data` mapping. Automatic
`training_mse_pre_update` metrics include the absolute step and the linear RGB
domain. Their target-element denominator stays `null` with a reason because
A026 supplies sample counts, not target element counts. The terminal metric
repeats its last pre-update loss; the complete per-invocation loss series remains
in `data.losses` and must not be mistaken for post-training evaluation.

Optional additional metrics form a list of objects with `name`, `value`,
`domain`, and `denominator`. A missing value or denominator requires
`missing_reason`. JSON nonfinite numbers are forbidden. The explicit string
`"infinity"` can represent exact-zero-MSE PSNR; empty-mask measurements use
`null` and their reason. The caller is responsible for the stated evaluation
domain, masks, units and denominators.

## Storage, corruption and limits

Each run has immutable `run.json` metadata and contiguous `00000000.json`,
`00000001.json`, ... events. Each file is an envelope containing `payload` and
its canonical SHA256. The first event points to the metadata digest; subsequent
events contain the preceding event digest and metadata digest. The event ID is
`run-<uuid>/<eight-digit-sequence>`. All result-schema fields are present at the
event payload's top level; code/config/manifest/protocol identities are copied
from immutable metadata and checked during reads.

Cooperating readers/writers use a per-run Linux `flock`, with a five-second
maximum lock wait. Files are written to a private temporary, flushed and
`fsync`ed, atomically hard-linked to a new sequence name without replacement,
then the temporary is unlinked and the directory is `fsync`ed. Earlier files are
never rewritten. Failed publication preserves them; a crash may leave a private
temporary or a detectable incomplete record. Corruption, truncation, checksum
mismatches, duplicate JSON keys, missing events and inconsistent stored states
fail closed. There is no automatic truncation, repair, deletion or promotion.

Paths containing `..`, symlink components, nonregular evidence files and
multiply-linked evidence files are rejected. Directory traversal and file access
use descriptor-relative Linux operations. Use a trusted, private local
directory: this is not an adversarial multiuser store or a network-filesystem
coordination service. A malicious writer with filesystem access can rewrite an
entire chain; checksums detect corruption and inconsistent claims, not the
truth of a deliberately fabricated but internally consistent engine result.

Limits are 256 KiB per encoded record, 16 MiB of committed JSON per run, 4,096
events, 24 nested JSON levels and 32,768 JSON values per supplied tree. Directory
entry counts are bounded, and caps reject new records before publication rather
than drop earlier evidence. The complete existing chain is checked on each
operation; this deliberately favors small bounded research runs over throughput.
Choose a protocol that fits these bounds. Run directories and lifetime totals
across separate runs need a caller-owned retention/storage budget.

A process that disappears can leave its run explicitly `running`; there is no
watchdog or automatic successful completion. Retain its evidence. Append an
accurate failed/interrupted terminal result only when the actual completed count
is known; otherwise the unresolved running evidence remains unresolved. Resolve
damaged history through an independently reviewed recovery decision, preserving
the original bytes. The tracker does not provide a recovery bypass.

## Focused verification

```bash
python -m pytest tests/test_tracking.py -q -ra
PYTHONPATH=src python -S -m unittest discover -s tests -p test_tracking.py -v
python -m ruff check src/repixel/training/tracking.py tests/test_tracking.py
python -m ruff format --check src/repixel/training/tracking.py tests/test_tracking.py
```

The standard-library fixtures cover state transitions, append-only history,
exact resume identities, unknown measurements, path safety, damaged files,
publication interruption, record limits, competing finalizers, bounded locks
and use from another Python process. One optional CPU PyTorch fixture performs
one real scalar update and advances an injected engine clock past its deadline;
the missing callback still produces a truthful interrupted tracker result.
These are plumbing checks, not P0 acceptance, model quality or GPU evidence.
