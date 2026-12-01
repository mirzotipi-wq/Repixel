# Wave 2 independent research audit — A020

Reviewed source: `dc5b46f1941438b0429c457c1116e48c590916b3`. Independently spawned identity 020. Decision: **approve A011–A019 as research specifications only**. No final Wave 2 transition, implementation, acquisition or experiment is authorized by this audit.

## Traceable decisions

### A011 — approve

Half-pixel mapping, positive integer 2x/4x extents, replicated current borders and top-left crop agree. Box averaging is a declared synthetic acquisition model; alias examples do not claim inversion. Linear SDR input and unclamped predictions remain distinct.

Source `research/spatial_sampling.md` SHA256 `ec2235004a6395db7b0c53d699177603e58f3a5b02d3a72f812c78d2b5876123`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

### A012 — approve

Both layer sums reproduce parameters and MACs at both scales. Zero padding is valid as historical proposal; the selected A019 ReplicateResidual-SDR-v1 explicitly replaces it and renames candidates Plain24-R/Res16x3-R. Dense counts exclude padding and measured latency.

Source `research/cnn_residual.md` SHA256 `92e77d9ff7f370cd90346e2c43b31acfd088f0944ae6f7ffd0516a7a5ff53fca`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

### A013 — approve

Independent rerun reproduced 240 permutation values, 240 one-hot cases, inverse shuffle, replicated ICNR equivalence, deliberately unequal phase bias, bicubic overshoot and transpose overlap. Nonzero ICNR belongs to separate direct-output ablation; selected residual heads are zero.

Source `research/subpixel_upsampling.md` SHA256 `1ec80e90f5a4a0918f4fb4adacda5c40b6ffde3577330bf1869fb38375f63eee`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

### A014 — approve

Global spatial score allocation is quadratic, fixed-window arithmetic uses padded token count and channel attention retains Q/K/V maps. Three-resolution formulas and byte units reproduce; 48-channel proposal is deferred and is not substituted for selected CNNs.

Source `research/attention.md` SHA256 `63dce40ebcb54f6e8bafc79ea68bcc32be6c926f304f65ed2db2cd4f5c572558`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

### A015 — approve

Backward jitter-free UV plus sampling-offset definition derives raw previous lookup with J_current-J_previous and unjittered accumulated-history lookup without jitter. All positive-weight taps must be valid; exact last center is accepted. Previous-camera axial depth, not current depth, gates reuse.

Source `research/temporal_reconstruction.md` SHA256 `8d1df75ad9887ad794d73ebefac0631dd5987bbda2bfe6b1ea331e2c8143d13b`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

### A016 — approve

Original translation, disocclusion, brightness, phase-alias and ghost-decay fixtures rerun. Photometric/cycle consistency alone cannot prove correspondence. Separate geometry, correspondence, appearance and accepted-history masks avoid self-selected scoring; full survey claims stay abstract-only.

Source `research/flow_antialiasing.md` SHA256 `ce109884ef487dcdcf05405a0b36c226cb25da6e4fe082b6bfd4c7ea033267ed`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

### A017 — approve

Independently inverted finite/reversed perspective and viewport mappings; positive meter axial depth and previous-view prediction match A015. Canonical L=I/E preserves signed HDR without extra history rescaling; SDR remains separate and rejects out-of-range input. Invalid/infinite values do not establish finite-surface history.

Source `research/hdr_depth.md` SHA256 `f415774b0aae9fa60fa2da49365dd03e4b728da66f4945089b0cd3f7d6d18e17`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

### A018 — approve

Exact coverage binds seven manifests and 28 source records; 21 unselected categories and two named images remain blocked, with zero acquisitions. Software/paper licenses do not clear unrelated figures/data/weights. Mutable primary links and unresolved Vulkan rights are preserved.

Source `research/license_review.md` SHA256 `837a8ccfe2b1e7380695bbcfb4b3f2466041509ec606dca64de444119cb03257`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

### A019 — approve

Explicit replication revision, zero residual heads, native 4x shape, CHW-to-NCHW boundary, source-disjoint manifests and canonical exposure resolve topic differences. P0 is a 90-second/12-update proposal with injected scalar model, prerequisites A021-A029, and execution by A030; no A030 self-cycle or Wave4 model dependency. All execution remains gated.

Source `research/implementation_spec.md` SHA256 `04efea33d8d20a7719a8198a6e8749ec74074e10f6232111ab5c0b52ff0c5dad`. All report, reference/config and prior-review hashes are recorded in `research/review_findings.json`.

## Reproduced evidence

All nine reviewed embedded Python programs exited 0 in isolated subprocesses using the existing CPU environment. A013 took approximately 5.93 seconds here; this is verifier wall time, not model latency. All nine reports have exactly 30 fields, pass formal and runtime validation, and exactly match their Markdown renderings.

PASS: 246 independent rational, candidate, raw/history jitter, depth/exposure, P0 and maturity checks; no training

The independent program is retained verbatim with its SHA256 in the structured findings. It recomputes mappings and candidate counts, inverts depth from surface values, proves canonical exposure identity, checks P0 scalar recurrence analytically, verifies no A030 self-dependency, and confirms implementation maturity stays zero. Its P0 recurrence calculation is not optimizer training.

## Source and license review

The register matches all seven source manifests and 28 exact reference records; this audit adds canonical SHA256 for each source record. Twenty-one categories and two named external images remain blocked. No acquired asset is present. A018 dependency inventory remains a separate 22-pin boundary, not a binary/transitive rights certification.

Independent primary spot-checks: [ONNX Resize](https://onnx.ai/onnx/operators/onnx__Resize.html) confirms the half-pixel equation; [FSR2 license](https://github.com/GPUOpen-Effects/FidelityFX-FSR2/blob/master/LICENSE.txt) retains a 2.2 software header and notice conditions. These do not extend rights to other artifacts. The AMD 2.3.3 manual was opened; two literal searches did not match and are explicitly retained as non-evidence. No inaccessible full paper is represented as inspected.

## Next ten owners and gating

- **A021** — `src/repixel/data/acquisition.py`: validate_acquisition(record) -> normalized record; acquire(record, destination, *, opt_in=False) -> local path. Record contains artifact_id, source_uri, license_id, attribution, sha256, byte_size, split_id, allowed_use_decision. Validate before any network; opt_in=False never downloads. All external entries blocked; synthetic local fixtures exercise checksum/path rejection.
- **A022** — `src/repixel/data/manifests.py`: validate_manifest(document) -> document; content_digest(payload: bytes, *, dtype: str, shape: tuple[int,...]) -> sha256. Own SampleRecord-v1 metadata validation, canonical hashing and disjoint source_id/content checks. Stdlib-only digest receives already canonical array payload bytes plus explicit dtype/shape, validates byte length, constructs the sorted compact JSON header, LF and payload, then hashes. No NumPy array import or array conversion is assumed. Reject absent rights, duplicate content across splits and unknown schema.
- **A023** — `src/repixel/data/degradation.py`: make_pair(hr, *, scale, source_id, seed, crop_origin=(0,0)) -> (lr, cropped_hr, degradation_metadata). NumPy CHW float32 input; float64 s-by-s mean, cast float32. Top-left trim bottom/right and record sizes. No blur/noise for selected protocol; any new kernel gets a new protocol ID.
- **A024** — `src/repixel/data/synthetic.py`: generate_spatial(spec) -> (hr, provenance); generate_sequence(spec) -> ordered frame records. Own original formula/seed generation. Return CHW unbatched arrays and metadata. Emit exact vector/visibility/depth arrays only for declared temporal fixtures; no external asset loading. No manifest module imports assumed.
- **A025** — `src/repixel/data/dataset.py and augmentation.py`: PairDataset(records, *, load_array, transform=None); collate_samples(samples) -> batch mapping; transform_sample(sample, transform_spec) -> sample. Dependency-injected loading; return lr/hr tensors and metadata. Batch NCHW only identical dimensions/scale/profile; retain one metadata record/member. Default identity augmentation; crop origins scale exactly; temporal flip changes vector x/y signs, transpose swaps axes/dimensions/jitter. Reject unsupported temporal rotations.
- **A026** — `src/repixel/training/engine.py`: train_steps(model, optimizer, batches, *, config, start_step=0, stop_requested, on_step) -> result. Receive model/optimizer/iterable as arguments; do not import a future model or instantiate A027/A028. CPU FP32 only selected stage; explicit loss and effective batch; check stop/time/nonfinite every step. Return completed_steps, status, stop_reason, losses. Tests inject original one-scalar phase model.
- **A027** — `src/repixel/training/checkpoint.py`: save_checkpoint(path, payload) -> digest; load_checkpoint(path, *, expected_config_hash, expected_manifest_hash) -> payload. Atomic replace with prior valid file preserved; own explicit version/checksum validation. Payload includes model, optimizer, scheduler or null, Python/NumPy/Torch RNG, data cursor, completed steps, config/protocol/source hashes and parent run/checkpoint. Reject unknown/corrupt data; local trusted files only, no arbitrary acquired checkpoints.
- **A028** — `src/repixel/training/tracking.py`: start_run(config, provenance) -> run_id; append_event(run_id, event) -> event_id; finish_run(run_id, result). Append immutable planned/running/completed/failed/interrupted events, UTC and monotonic durations, actual steps, stop reason and all hashes. Preserve resume parentage and earlier events. Tracking never initializes training, downloads, or paid services.
- **A029** — `src/repixel/training/reproducibility.py`: configure_cpu(seed, *, threads=1, deterministic=True) -> environment_record. Wire accepted modules only after A021-A028 acceptance; set Python/NumPy/Torch seeds, intra/inter threads once before work. GPU presets estimates only and disabled. Two seeded CPU runs and resumed control must meet stated equality.
- **A030** — `tests/test_training_integration.py`: Integration adapter composes public contracts above; no assumed hidden imports. Clean-checkout audit executes selected stage only after resource gate. Verify manifested originals, actual updates, checkpoint/resume, append-only lineage, optional-dependency failure and no network. Report Debian local separately from Ubuntu24.04 CI; do not promote quality.

P0 has 12 updates across three four-step trajectories, a 90-second inclusive ceiling, 1 GiB RSS and 32 MiB retained artifacts. It is an original scalar plumbing fixture. A030 may execute it only after accepted A021–A029, reviewed Wave2 transition and a live resource reservation; it does not depend on its own acceptance or a Wave4 model. The historical 22:00:16 nominal policy endpoint is not permission to work past the coordinator’s 22:00 hard stop. No reset, replacement campaign or cap increase is approved.

## Limitations and preserved failures

- Approval is for the nine source-bound research deliverables, not the final Wave2 transition bundle, which does not yet exist in this base.
- All embedded examples are arithmetic or tiny CPU operator checks. No model training, benchmark, renderer, temporal runtime or GPU execution occurred.
- Primary-source reinspection is a targeted spot-check, not a new full-paper review of all 28 references. Abstract-only source limits in A014/A015/A016 remain binding.
- Upstream mutable links are not immutable artifact pins. No acquisition or reuse clearance is issued; external artifact categories remain blocked.
- Full foundation regression/native/hosted CI was not rerun; it is outside this research audit.
- Campaign resources, unknown external worker tokens/billing and hard stop remain unchanged. P0 cannot run until implementations, independent reviews, transition and resource reservation exist.

Earlier source failures remain unchanged, including A013 integration corrections, A014 shared-global harness failure, A018 absent-at-author-base manifest, inaccessible papers and unresolved rights. Reproduced verifiers had no failure. Initial combined output in this audit was truncated; targeted sections and structured projections were subsequently read rather than treating that output as complete.

Full/concise/context transition artifacts must be created from accepted combined state and independently reviewed before any next-wave dispatch. This identity may perform that separate explicitly assigned continuation without counting as another worker.
