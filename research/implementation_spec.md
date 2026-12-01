# Research-to-implementation priority contract (A019)

**Research/configuration only. No experiment is executed or authorized by this document.** The accepted A011–A018 source files, reference manifests, author reports and independent review records are SHA256-bound in [experiment_matrix.json](../configs/research/experiment_matrix.json). Base commit: `c3655bdf38b5228547e72258d1b494facad8ef0a`. This original synthesis uses those accepted local sources; it makes no new external empirical claim. A020 must independently accept this contract before any Wave3 transition.

## One selected contract and order

The priority is **P0**, one tiny original CPU plumbing experiment after implementations and reviews exist. **S1**, the later Plain24/Res16x3 spatial comparison, is a separate deferred decision. T1 temporal correctness, O1 operator ablations, A1 attention and H1 signed HDR are deferred. Their finite ceilings describe separate proposals; they are not a combined allocation or execution queue. No trained-model, perceptual quality, GPU, latency or renderer capability follows from this plan.

The pinned campaign wall ends **2026-12-01 22:00 UTC**. Even a short P0 execution cannot start until all required Wave3 implementations, independent acceptance, transition context and resource reservation exist. Remaining time may be insufficient for that work. The coordinator must leave Wave3 pending when it cannot fit, preserving the existing campaign's clock, usage, reservations and evidence. This plan never resets or replaces a campaign, raises caps, reserves resources or authorizes GPU/paid API use. No downloads, installs, runtime code or state changes belong to A019.

## ReplicateResidual-SDR-v1

This named protocol resolves the A012/A013 padding conflict explicitly. It adopts **replication padding before every learned 3x3 convolution**, followed by a padding-zero convolution, stride/dilation1, groups1 and bias. This is a deliberate change from A012's zero padding; the candidate names are therefore Plain24-R and Res16x3-R. Their parameter counts and dense convolution MAC arithmetic remain unchanged; padding copies/memory and measured behavior do change. Border accuracy must be measured, not inferred from counts. A013's interpolation boundary and convolution boundary are separately selected here; temporal support never inherits replication.

Plain24-R is Conv3→24/ReLU, Conv24→24/ReLU, Conv24→24/ReLU, Conv24→3s², shuffle(s). Res16x3-R has a linear Conv3→16 stem, three independent blocks `f + 0.1*Conv16→16(ReLU(Conv16→16(f)))`, then Conv16→3s² and shuffle(s). There is no stem ReLU in Res16x3-R, no activation after block adds, no normalization/dropout, and no hidden projection or weight sharing. Both add the same bilinear RGB baseline. Non-head weights are zero-mean Gaussian with std `sqrt(2/(9*C_in))`; all biases zero. **Final head weights and biases are zero**, so initial output is the bilinear baseline. Nonzero ICNR is an alternative direct-output experiment, not simultaneously claimed here. Zero initial trunk gradients are expected on the first step; verify head update before demanding nonzero trunk gradient.

| Candidate | 2x parameters | 4x parameters | 2x conv MAC/LR pixel | 4x conv MAC/LR pixel |
| --- | ---: | ---: | ---: | ---: |
| Plain24-R | 13,692 | 21,504 | 13,608 | 21,384 |
| Res16x3-R | 16,108 | 21,328 | 15,984 | 21,168 |

Dense MAC counts exclude pad copies, bias, ReLU, skip/interpolation/shuffle and allocations. They do not predict latency. Scale-specific trunks/heads are independently initialized; a native4x head has48 channels and one shuffle4, never two sequential2x models. All model comparisons use equal updates and paired examples, not an equal-compute claim. The unselected A01448-channel control and A01332-channel direct-output control must never silently replace these candidates.

### Geometry and color

Input tensors are NCHW float32 RGB `[N,3,H,W]`; output exactly `[N,3,sH,sW]`, `s∈{2,4}`, positive dimensions. Disk/generator samples are **CHW** and only A025 adds the batch dimension. Row/y increases down, column/x increases right. Integer array indices are centers, while edge coordinates center at index+1/2. Output center j maps to LR array coordinate `(j+0.5)/s-0.5`; bilinear weights use floor/fraction and clamp each current-image tap to its nearest edge. No align-corners, implicit rescale, antialias-on-enlargement or reflect/zero substitution. Singleton and odd LR dimensions remain valid. Pixel shuffle is exactly `Y[n,c,sy+a,sx+b]=Z[n,c*s*s+a*s+b,y,x]`.

Generate HR first. Top-left crop to `(s*floor(H0/s),s*floor(W0/s))`, recording only bottom/right discarded pixels, and reject zero retained extent. LR is each nonoverlapping s×s HR block's arithmetic mean, accumulated float64 from the stored float32 HR target then narrowed float32. Paired LR crop origin `(y,x)` maps to HR `(sy,sx)`; arbitrary HR crop offsets must be divisible by s. This exact box acquisition is a named synthetic model, not ideal filtering or an inverse reconstruction guarantee. Blur/noise/augmentation are absent in P0/S1 unless a newly reviewed protocol declares them.

Selected SDR is linear-light RGB with sRGB primaries/D65, finite input `[0,1]`, exposure1, opaque and no alpha. Synthetic quantities have no undeclared physical-radiance interpretation. Reject unknown color metadata, encoded-sRGB/PQ/HLG, out-of-range SDR or nonfinite input. Predictions may exceed `[0,1]`: retain values for linear loss/metrics and report excursions. Do not silently clamp or tone-map. Signed HDR is an explicit disabled extension: A017's finite negative/above-one values are preserved only in SignedLinearSRGB-CanonicalL-v1 after its separate gate.

### Temporal and HDR extension contract

A015/A016's selected motion is **backward jitter-free normalized UV**, `d=u_prev^0-u_cur^0`, located on the current raw grid. It describes a material/surface correspondence across the recorded pair, not velocity. Zero motion with valid flag is stationary; missing motion is invalid. Forward vectors cannot be inverted by negating at the same pixel. With raw extents R and jitter J in each frame's raw-pixel sampling units, current raw p maps to `q_raw=R_prev*((p+0.5+J_cur)/R_cur+d)-J_prev-0.5`. At unjittered output UV u, accumulated output history uses `q_history=O_prev*(u+d)-0.5`, with **no second jitter correction**. Current reconstruction uses `R_cur*u-J_cur-0.5`. Jitter range is `[-0.5,0.5)`; adapter signs need fixed-point verification.

Read motion, IDs, masks and depths together from nearest current sample `clamp(floor(x_current+0.5))`, ties toward the larger index. No bilinear vector/depth mixing across surfaces. Every nonzero-weight history tap must be in bounds, finite, valid, positive-age, same surface and depth-compatible. Exact last centers with zero-weight outside neighbors are valid without reading those neighbors; any positive-weight outside tap rejects the whole history. No history clamping, wrapping or renormalization of a partial valid footprint. Keep geometry-valid, correspondence-valid, photometric-compatible and accepted-history masks separate; confidence is not a calibrated probability.

Use positive **axial view depth in meters**. Compare history tap `z_prev` with the same current surface's **predicted previous-view depth** `z_pred_prev`, never current depth or Euclidean range: `abs(z_prev-z_pred_prev)<=max(0.001m,0.01*z_pred_prev)`. Both must be finite positive; missing predicted depth means spatial fallback. Depth conversion must carry A017 projection type, near/far/infinite flag, units, forward-axis sign, NDC interval, viewport endpoints and projection reversal. Undo viewport mapping once before projection reversal; sky/infinite endpoints have invalid finite-surface history. Unknown projection metadata rejects the adapter/frame. IDs prevent depth-only acceptance of unrelated coplanar objects.

Canonical exposure is `I=E*L`, so **L=I/E**, E finite positive. Canonical history stores L; do not apply E_current/E_previous again. Emit either canonical L or explicitly tagged E_current*L. The initial SDR stage fixes E1. Signed-HDR negatives/highlights are preserved only in its disabled profile; all overflow/nonfinite results reject the frame. Exposure-only changes do not require reset under valid normalization; unknown convention or reference-scale changes do.

Valid history takes age `n=min(min(nonzero_tap_ages)+1,8)` and weight `(n-1)/n`. Invalid/reactive/reset history has weight0 and age1. Reject nonfinite current color rather than seed history. Reset on first frame, cut/teleport, explicit reset, sequence/batch identity, missing frame/transform, any render/output/viewport size or origin change, scale/aspect/FOV/projection discontinuity, history-format/color-profile/reference-scale change and device/context recreation. Each batch member has isolated history. Ordinary continuous motion and valid jitter changes do not reset. Dynamic-resolution retention, neighborhood clipping, inferred optical flow and transparent multilayer reconstruction remain deferred.

## Shared sample, schema and module boundaries

The matrix freezes **SampleRecord-v1**, **FrameRecord-v1**, result fields, and exact proposed public signatures for every A021–A030 owner. Each required field names its type/meaning; downstream modules must reject missing/mismatched protocol, source, color, scale or hash metadata. Canonical array hashing includes dtype and shape plus bytes, so reshaped or reinterpreted buffers cannot collide by payload-only agreement. A022 owns schema validation and provenance, A023 pair generation, A024 original fixtures, and A025 conversion/batching. Original fixture records carry generator/formula/code version, seed, parameters, source ID, license/attribution, content SHA256, degradation and split. Parent source IDs stay in one split through cropping and augmentation; reject duplicate content across splits even if IDs differ.

A026 accepts injected model, optimizer, batch iterable and callbacks. It does not import a nonexistent model or auto-load A027/A028. A027 accepts explicit checkpoint payloads; A028 accepts explicit immutable events. A029 is the first composition owner after A021–A028 independent acceptance; A030 independently integrates from a clean checkout. Any signature revision requires a named contract revision, owner coordination and integration tests. Parallel workers can implement their scoped module using stubs/injection against these contracts; no worker assumes another module is already present. Registry dependency/scope rules remain unchanged. A021 dry-run validation performs no network and every external record is blocked regardless of library availability.

Checkpoint fields include model/optimizer/scheduler-or-null, Python/NumPy/Torch RNG, data cursor, completed steps, config/protocol/manifest/source hashes, checkpoint version and lineage. Write atomically and preserve last valid on interruption. Corruption/mismatched config or source hashes reject load; no arbitrary downloaded/pickled model is accepted. Planned/running/failed/interrupted/completed tracking remains distinct; missing measurements are null with reason, never zero. Resume appends parentage without rewriting previous events. Local compute/wall accounting and outside-session unknown usage remain separate.

## Falsifiable stages and finite budgets

Each matrix experiment has a hypothesis, controls, metrics, stopping criteria, acceptance, exact prerequisites, hardware/license gate and owner. The machine-readable rows are authoritative for numbers. P0 alone is selected as the first proposal:16 original32×32 RGB checkerboard targets with distinct constant backgrounds; train8/validation4/test4; LR16×16 at2x via exact means. A test-owned scalar phase residual starts at zero and uses MSE/SGD0.1. Compare four uninterrupted updates, two+checkpoint+two resumed updates, and four same-seed repeated updates: **12 actual updates maximum**,90 seconds total,1GiB RSS,32MiB artifacts. Fixture/manifest15 + training45 + checkpoint/evaluation15 + startup/cleanup15 =90. No infrastructure or quality retry beyond that envelope. This artificial model cannot be presented as an upscaler or visual-quality result.

Require nonzero optimizer update, finite loss, exact same-environment final parameter/optimizer equality across trajectories, prediction max error≤1e-7, correct config/content/checkpoint hashes and immutable lineage. Source arrays remain fixed in all controls. An optional dependency absence blocks the relevant execution clearly. Cancellation, timeout, nonfinite data, corruption or invalid provenance ends the run and records actual completed steps. Checkpoints and results remain partial on interruption; do not report final-step comparison from shorter runs.

S1 later compares Plain24-R/Res16x3-R at2x/4x with seeds11/23/47:12 runs,100 updates/run,60seconds/run,900seconds total including evaluation and timing. Its untouched test split and complete generator manifest must exist before dispatch. Exactly six original families,48 train/12validation/12test targets per scale at16×16 LR extent, source-disjoint across splits. Full-frame pooled linear RGB MSE becomes PSNR `-10log10(MSE)` with peak1; exact zero MSE is separately labeled infinity. Use fixed-final checkpoint, no best-seed/validation selection, border errors and phase/overshoot screens. A≥0.10dB median gain over bilinear and no family regression>0.10dB is only a narrow synthetic promotion screen. Compare equal updates while reporting unequal compute; no real-image, temporal or perceptual generalization is implied.

T1 uses exact synthetic motion and oracle visibility; scores include whole-frame/disocclusion error, stale trail, mapping failures and motion-compensated temporal error on fixed oracle masks. Never let a method's own rejection mask hide errors; report denominators and N/A for empty masks. O1 and A1 preserve the distinct larger A013/A014 proposals as **unadopted**. O1's30×120second per-run ceiling already consumes3600seconds before timing and cannot fit the pinned campaign as a new automatic stage. A1's900+180+60=1140seconds is also a separate unapproved proposal. Their timings/quality thresholds do not justify allocation. H1's original scalar HDR/depth vectors remain a future adapter check, not a capability claim.

## License and acceptance boundary

A018 binds **seven input reference manifests and28 exact source records**, with no acquisitions. All external source/code/figure/data/weight categories and named external images remain blocked for incorporation/acquisition until asset-specific rights, version/hash, notices, intended use and independent approval exist. Reading/citing a paper does not license its implementation/assets. This plan uses only independently authored equations and original generated fixtures under repository provenance; original generator records must assert no embedded external textures, photographs, screenshots, meshes or weights. Dependency inventory is separate and is not a complete binary/transitive license certification.

A020 must verify every source hash, padding/head/color/coordinate reconciliation, finite matrix arithmetic and A021–A030 interface completeness. Before Wave3 dispatch, generate and independently review source-bound full/concise handoff and actual contexts under unchanged caps, then check live resources. If time is exhausted, retain this plan and report pending implementation honestly. No capability/maturity/state field is edited by A019.

## Reproducible configuration verifier

The following standard-library verifier checks bindings, selected matrix structure, finite arithmetic and interfaces. It does not instantiate/train a model or benchmark graphics. The report adds runtime/formal report-schema checks and exact generated Markdown parity.

<!-- A019-VERIFIER-BEGIN -->
```python
from pathlib import Path
import hashlib, json
p=Path('.')
load=lambda name:json.loads((p/name).read_text())
sha=lambda name:hashlib.sha256((p/name).read_bytes()).hexdigest()
m=load('configs/research/experiment_matrix.json')
c=m['context_binding']
assert sha(c['path'])==c['sha256']
assert sha(c['concise_path'])==c['concise_sha256']
assert sha(c['transition_path'])==c['transition_sha256']
t=load(c['transition_path'])['transition_review']
assert t['status']=='approved'
assert next(x for x in t['contexts'] if x['task_id']=='A019')['file_sha256']==c['sha256']
for s in m['source_bindings']:
    for k,v in s.items():
        if k.endswith('_path'): assert sha(v)==s[k[:-5]+'_sha256'],v
r=load('research/license_register.json')
assert len(r['reviewed_manifests'])==7 and len(r['reference_artifacts'])==28 and r['acquisitions']==[]
for s in r['reviewed_manifests']:assert sha(s['path'])==s['sha256']
assert [i['assignment'] for i in m['interfaces']]==[f'A{i:03d}' for i in range(21,31)]
assert len(m['experiments'])==6 and m['resource_gate']['active_stage_count']==0
for e in m['experiments']:
    for k in ['hypothesis','controls','metrics','stopping_criteria','acceptance','prerequisite_tasks','prerequisites','execution_owner']:assert e[k]
    assert e['budget']['total_wall_seconds']>0
p0,s1,t1,o1,a1,h1=m['experiments']
assert sum(p0['budget']['parts_seconds'].values())==90
assert p0['budget']['run_count']*p0['budget']['updates_per_run']==p0['budget']['max_total_updates']==12
assert sum(p0['dataset'][x] for x in ['train_count','validation_count','test_count'])==16
assert s1['budget']['run_count']==2*2*3
assert 12*60+120+60==s1['budget']['total_wall_seconds']==900
assert 8*16*2==t1['budget']['frames_per_control']==256
assert 30*120+60==o1['budget']['total_wall_seconds']==3660
assert 30*30+180+60==a1['budget']['total_wall_seconds']==1140
for scale in [2,4]:
    assert m['candidates'][0]['params'][str(scale)]==11088+651*scale**2
    assert m['candidates'][1]['params'][str(scale)]==14368+435*scale**2
    assert m['candidates'][0]['conv_macs_per_lr_pixel'][str(scale)]==11016+648*scale**2
    assert m['candidates'][1]['conv_macs_per_lr_pixel'][str(scale)]==14256+432*scale**2
assert m['resource_gate']['execution_authorized_by_this_plan'] is False
assert m['resource_gate']['paid_api_authorized'] is False and m['resource_gate']['gpu_authorized'] is False
print('PASS: source/context/license bindings, 10 interfaces, 6 finite deferred/proposed experiments, budgets and candidate arithmetic; no experiment executed')
```
<!-- A019-VERIFIER-END -->
