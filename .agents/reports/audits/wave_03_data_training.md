# Wave 3 data and training acceptance audit — A030

## Decision and source boundary

**The frozen P0 plumbing acceptance passed in one clean-checkout invocation.**
Independent worker `/root/a030` composed the actual public A021–A029 modules at
base `f3296295da8ba1ae0a40dd8fa0b7099908e6cd25` plus test commit
`2d4199fe4e47906ecfd9eb3919d4f1d8cac548c5`. No production module changed. This author audit
supports coordinator acceptance of A030; it does not itself record canonical
acceptance or authorize the next wave.

The test was committed before execution. A second detached worktree at
`/workspace/scratch/6182f1039fa3/worktrees/a030-clean-p0` supplied both the test and `PYTHONPATH=src`.
Git reported no tracked or untracked changes immediately before and after the run;
loaded module paths were asserted to be that checkout's files. The recorded source
commit and every source-file hash below came from the executing process.

The copied canonical state was revision 67: A021–A029 were completed with approved
independent coordinator reviews. AGENTS.md, the A030 registry/context, current
HANDOFF.md, docs/CONTINUATION_80.md, the accepted Wave 2 handoff, implementation
specification, P0 matrix row, module contracts and A021–A029 author/review records
were inspected. Historical proposal-only/one-hour-pause language remains intact;
the current owner continuation and reviewed migration authorize this bounded
original-data CPU check. No branch, public push, campaign-state mutation, external
asset, installation, GPU workload or paid API was introduced.

## What the public interfaces established

| Owner | Actual composition and audit result |
| --- | --- |
| A021 | Validated and explicitly acquired 32 original local raw array artifacts with exact length and whole-file checksum; no-opt-in, external acquisition and bad-checksum controls rejected, leaving no failed destination. |
| A022 | Validated one complete 16-record train/validation/test manifest; canonical array hashes include dtype, shape and bytes. Missing license/attribution and cross-split source/content controls rejected. |
| A023 | Produced exact 2x block means from stored float32 HR, accumulated float64 then narrowed float32; all HR/LR bytes matched the independent frozen-formula/mean checks. |
| A024 | Generated original checkerboards with a one-pixel phase shift, channel-specific background and amplitude 0.1; every generated HR exactly matched the selected P0 signed-phase formula after float32 conversion. |
| A025 | Loaded acquired bytes through a private-root loader, verified the actual canonical descriptors, and batched all 16 samples with a real zero-worker DataLoader and collate_samples. No augmentation; deliberately changed array content rejected. |
| A026 | Performed 4 uninterrupted, 4 independently reseeded, and 2+2 interrupted/resumed SGD updates. Actual optimizer hooks, callbacks and returned engine counts agreed on exactly 12 updates. |
| A027 | Saved and loaded four pickle-free checkpoints with model, optimizer, scheduler=null, global RNG, cursor, config, protocol, full manifest and source identities. The caller independently verified the approved protocol hash. |
| A028 | Recorded four immutable run histories for three trajectories, using actual engine losses/counts. Parent checkpoint was saved and loaded before terminal tracking; child explicitly bound parent run, checkpoint body hash and start_step=2. |
| A029 | Applied seed 19, CPU FP32, one intra-op/inter-op thread and strict deterministic algorithms; observed settings and environment were recorded. |

The seven A018 reference-manifest hashes and all 28 reference records were checked
against the pinned license register. Its acquisitions list is empty and each
reference retains blocked separate code/data/weight acquisition. The repository
Apache-2.0 license hash was checked. Each P0 source manifest preserves A024's
original descriptor and binds the P0 formula, split, seed, source ID, adapter code
hash and original-author attribution. Source-manifest file bytes and generator
code hashes were verified before use. This is validation of declared original
provenance, not independent legal clearance or proof of undisclosed ancestry.

## Exact experiment

HR is `0.20 + 0.02*k + 0.01*c + 0.05*(-1)**(x+y)` for k=0..15,
c=0..2, H=W=32, evaluated float64 then float32. LR is 16x16 by the accepted exact
2x mean. Records k0..7 are train, k8..11 validation, k12..15 test; all sixteen
source IDs and all 32 canonical LR/HR digests are distinct. Only the first four
training examples, in ascending k order, receive updates. Validation/test records
are loaded and used for trajectory prediction equality, not a quality score.

The test-owned model is half-pixel bilinear(lr) + theta*P, with theta initially
zero and checkerboard P broadcast over RGB. SGD has lr=0.1, momentum=0,
weight_decay=0; loss is MSE, batch size one, no accumulation, no scheduler or
tuning. The exact same seven-key semantic config is used throughout:

```json
{
  "accumulation_steps": 1,
  "batch_size": 1,
  "device": "cpu",
  "loss": "mse",
  "max_steps": 4,
  "max_wall_seconds": 15,
  "precision": "fp32"
}
```

The interruption is requested after the actual second update's callback. It does
not change max_steps. The saved cursor is batch_index=2, sample_offset=0; the child
starts at absolute step 2 with the remaining original examples k2 and k3. Objects
are reconstructed before restoring Python, legacy NumPy and CPU Torch RNG state.
A deliberate draw from each RNG proves restoration changes disturbed state back
to the captured state. The model itself has no stochastic training operation.

| Absolute update | Actual pre-update MSE | theta after the returned optimizer update |
| --- | ---: | ---: |
| 1 | 0.0025000002545615039 | 0.0099999997764825821 |
| 2 | 0.0015999996103346348 | 0.017999999225139618 |
| 3 | 0.0010240000362197559 | 0.024399997666478157 |
| 4 | 0.0006553602094451586 | 0.029519997537136078 |

All three loss and parameter trajectories were exactly equal. Final parameters,
optimizer state, RNG state and cursor matched byte for byte or exact scalar/tree
identity. Every update changed theta. Initial output versus bilinear had max
absolute error **0.0** (limit 1e-6). Final prediction
difference across all sixteen inputs was **0.0**
(limit 1e-7). These losses are pre-update engine measurements, not held-out or
post-training quality measurements.

Each update averages 3072 linear RGB target elements (1x3x32x32). The tracker
preserves the engine's measured losses; its automatic metric denominator remains
null with a reason because the engine callback itself supplies sample counts.

## Checkpoint and immutable lineage evidence

Run directories originally shared `/tmp/repixel-p0-4hfedp53/runs/`. They were
verified while present and then removed with all private artifacts. The hashes
below record that actual invocation; random run identities and timestamps mean a
separate reproduction has different checkpoint/history digests.

| Segment | Run directory name | Terminal status | New updates | Absolute completed | A027 SHA256(body) |
| --- | --- | --- | ---: | ---: | --- |
| Uninterrupted | `run-c4a0e978f1204baaa7bad2516608f7b0` | completed | 4 | 4 | `448013e85e8ec954a69f899068c698c94297f3e01005fbbe7aa163524323e939` |
| Reseeded repeat | `run-16b25a8bcc9c41f787c12acdfc2aae90` | completed | 4 | 4 | `d3f37054be358ae550fd5acb30e94aaaf28bb753984d776d83b978a75e1971c7` |
| Interrupted parent | `run-a221fbf90ec5407baabc5e9f1ec53380` | interrupted | 2 | 2 | `80780c7082d817c73a1e5146980e1654d733a470d64d93a564de3ffac5d5f5da` |
| Resumed child | `run-4a43add40d91494fb465e2fd46a5a942` | completed | 2 | 4 | `1bd488be73e708d2b34bd645cac25b474425dcba6d9635a19332de11a9d19c49` |

The child's parent is `run-a221fbf90ec5407baabc5e9f1ec53380`, its start step is 2, and its
parent_checkpoint_hash is `80780c7082d817c73a1e5146980e1654d733a470d64d93a564de3ffac5d5f5da`.
The full unchanged config, protocol, code/source, manifest, license register and
seed identities are checked by A028 when the child begins. A027's returned
checksum was explicitly checked against the magic/header/body format and used in
tracking. It is different from the whole-file SHA256 below.

| Segment | Whole-checkpoint file SHA256 | Canonical verified read_run result SHA256 |
| --- | --- | --- |
| Uninterrupted | `c5f423c242ca8e7f029ab057c7edb7d9336f1bf27c5ff7fb6e14ae264c0a818a` | `00125a6efffc2fff2fa2541b03c48679d4c646d71c2ad43a4927c1501afd7893` |
| Reseeded repeat | `66bbeb258ccf0c8afb5c60741798805c0b7d6bf84359933bb74c8986d2cc096f` | `d7d56824fdda95ade48af7ab895404f7d43dde2699f99fddccc5948f18c96e0b` |
| Interrupted parent | `2da81db13114ad15c54fce7510e63c6f8edeea47fed2caf6b0c4620ffe9b31d8` | `ccfa69af382c782de902cfa7ab76629bcb70944377246f3c7d5150619d70aea2` |
| Resumed child | `c4f99f1e50cea70cf5f426546205ce493024c7b9e15b8bdbba38d2ea9da080cd` | `ad75113f1b23ca83f562fce80edfca002929a228a8666c43f49985560cb3a875` |

The terminal parent remains interrupted with two updates. Its checkpoint bytes
and all six existing JSON metadata/event files were compared before/after the
child and were unchanged. Earlier callback losses remain in their original files.

| Immutable parent file | SHA256 before and after resume |
| --- | --- |
| `00000000.json` | `c064320649b38d5df15704169df0cfc59413934ee8a9ac91eabf6e0d327a2e1c` |
| `00000001.json` | `85b7ef854df16d8d2a4faa79dac3d85b1cce1c50d230ad15c2bf05922d62f658` |
| `00000002.json` | `6bc646d0136d9ec8c5b38234db6cb318b478efcfe00eda7e0ee008c9273be92a` |
| `00000003.json` | `b7e03ba37f091b1bb21cf236a93e9b287b85291704a56ce890ec185d47567e1e` |
| `00000004.json` | `601d8c74f4f230420b6ae072a71305e17bd642c776aa8e1b3ec11c2926d6c8fa` |
| `run.json` | `32f554c4343c0aff13e6e1d6fa74bd0a43595daeefb059f097e8b642610e5acf` |

The protocol identity is the SHA256 of canonical JSON for the frozen P0 matrix
row. Both matrix/spec whole-file hashes are pinned and checked before computation
and after checkpoint load; A027 alone does not establish protocol approval.

| Identity | SHA256 |
| --- | --- |
| P0 protocol row | `71df7957d696a4b6bf185ebfe12812ee6296064c232e5421b976099c183818a8` |
| Exact seven-key engine config | `b3044073eee9c0feec817efefb7cc3eb0140ae4837aa7e49525777d25daff376` |
| Complete canonical 16-record manifest | `7cfe16881246c47f6a59bc3062ca16ab12b99796b81cead79eb120c775da13ac` |
| Captured/restored RNG receipt | `20e2201663b8d99a1c5af04e72db1456f663f2e90991df2ea078112d2286b529` |

## Execution, resources and temporary lifecycle

The clean invocation started at 2026-12-02T00:13:25.202291+00:00 and its pytest wrapper
ended at 2026-12-02T00:13:30.841341+00:00. The exact test command, executed from the clean
worktree, was:

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=src /workspace/scratch/6182f1039fa3/Repixel/.venv/bin/python -m pytest -q -s tests/test_training_integration.py
```

Result: **1 passed in 4.98s**, exit 0, with one inherited anyio
PytestRemovedIn10Warning about CallSpec2. There was one P0 invocation, no retry,
extra seed, sweep or tuning. Separate zero-update preparation checked A024 fixture
bytes and pinned license/protocol hashes. The genuinely Torch-free system Python
collected this integration test and explicitly skipped optional training.

| Measurement | Actual | Ceiling or scope |
| --- | ---: | --- |
| Actual optimizer updates | 12 | 12, three four-update trajectories |
| Supervisor wall including child startup/imports and private-directory cleanup | 4.866261750 s | 90 s; child timeout 85 s reserves 5 s cleanup |
| Sum of four actual engine invocation elapsed values | 0.031118760 s | 45 s training allocation |
| Child Linux process high-water RSS | 315281408 bytes | 1073741824 bytes (1 GiB) |
| All private retained file bytes immediately before cleanup | 956961 | 33554432 bytes (32 MiB) |
| Retained private artifact bytes after cleanup | 0 | Removed and absence asserted |
| Python socket connection attempts under connect/connect_ex/create_connection guards | 0 | No network acquisition |

The child reported Debian GNU/Linux 13 (trixie), Linux x86_64, Python 3.12.16,
NumPy 2.3.5 and PyTorch 2.15.0+cpu. OMP_NUM_THREADS, MKL_NUM_THREADS and
OPENBLAS_NUM_THREADS were all 1 before child startup. Observed Torch intra/inter-op
threads were both 1; deterministic algorithms true and warn_only false. CUDA build
is null; no GPU runtime probe or GPU configuration ran. This is local Debian
evidence, not an A030 Ubuntu 24.04 CI result. The earlier accepted-28 hosted CPU
CI is separate prior-source evidence and does not establish this new P0 test.

A parent-owned private temporary directory held the original/acquired arrays,
source/full manifests, four scalar checkpoints and run records. Every checkpoint
was loaded and compared to its actual payload; every history was read through the
public validator before cleanup. No trained scalar checkpoint is checked into the
repository. Tracker run-local RSS and external/session usage remain null with
reasons. The process RSS above is a separate measurement; it does not convert
unknown run-local or external usage into zero.

Raw command, output and structured receipts are preserved temporarily in
`/workspace/scratch/6182f1039fa3/a030-evidence/` so work can resume without another
training invocation. This committed audit preserves the essential results and
identities independently of those scratch copies.

| Scratch receipt | SHA256 |
| --- | --- |
| `p0-clean-command.json` | `64504a5b446a5e114194adc7082c3b55d042328891f7643707e0a62cc1156b83` |
| `p0-clean-run.log` | `9e3ccfa22cb75366b0bd11dc003bb434fd27ba6c159691d3d85acfad1648b2df` |
| `p0-clean-evidence.json` | `3ba02037bdff7c77d13c2b8c84e6a0cba3b6bbce785c28ab2ab0d6a54f96d5f7` |

## Additional non-training verification

`python3 scripts/validate_repository.py reports` passed with no errors after report
rendering. Ruff lint and `format --check` both passed for the unchanged executed
test; `git diff --check` passed. Final-source Torch-free unittest collection again
reported one explicit skip and zero updates. The test commit passed the A030 scope
validator; the complete four-file scope is checked after the report-only commit
and supplied to the coordinator with the final commit identity. No training rerun
was used for these checks.

## Limits and disposition

No substantive cross-module defect was found in this frozen acceptance path.
Missing provenance, cross-split identities, changed content, unsupported optional
training, invalid checkpoint identity or a resource failure would block its
acceptance; negative controls exercised the first three without training.

P0 is one scalar plumbing model, not a complete RePixel neural upscaler or evidence
of useful reconstruction quality, generalization, renderer integration, real-time
performance, GPU capability or portability across releases/hardware. Its LR fields
are spatially constant, so bilinear equality cannot establish general interpolation
geometry. The sixteen examples share one analytic family; disjoint exact identities
do not establish independent natural-image distributions or perceptual deduplication.
SGD momentum zero has empty momentum state: equality checks the actual state and
parameter groups, not momentum-buffer resumption. Resume covers global CPU RNG and
batch-one committed boundaries only, with scheduler=null and no worker-prefetch,
pending-gradient, custom-generator or stochastic-training claim. Python socket
guards and blocked acquisition are not a native-network syscall sandbox.

The coordinator must independently review/test the exact scoped commits and record
A030 acceptance before closing Wave 3. A later root/CI P0 invocation is a separately
labeled reproduction, never an extra trajectory inside this invocation. After all
ten Wave 3 assignments are accepted, prepare the complete source-state/archive,
concise handoff and A031–A040 contexts; this same worker will audit their exact
hashes in a follow-up before next-wave dispatch. No source-state or handoff
transition approval is implied by this data/training report.

## Executed source-file hashes

| File | SHA256 of executed bytes |
| --- | --- |
| `LICENSE` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `configs/research/experiment_matrix.json` | `a9617975efee67663790d1e935ea43118a63505cff59b9df50463d21d342ae4d` |
| `research/implementation_spec.md` | `04efea33d8d20a7719a8198a6e8749ec74074e10f6232111ab5c0b52ff0c5dad` |
| `research/license_register.json` | `a928de76ebe95532073af998a25f01076562eae09206836489a531dfeabcb3f7` |
| `research/references/attention.json` | `56c0609d673e7b6ac62c57a57301a03bda9f1875cf21e4bf9328673935ee9ab9` |
| `research/references/cnn_residual.json` | `43fadf9abfdebb2387f4d0c70604877e2141ffa8f251297b5c9da46fc4188868` |
| `research/references/flow_antialiasing.json` | `7e60a1a7a3e06165782b5ab28ccd8a690f1ce952a9538b4285a6ecfa0e4fa2d3` |
| `research/references/hdr_depth.json` | `94ce91d1a7b07e6f7b189fe2a0e0e4cf89bdd7e5d81ce603e81832c4c16ee48b` |
| `research/references/spatial_sampling.json` | `cd972b9a32414657531a233517c3b6f9236eb74805ce08d3f5a36222d5e61498` |
| `research/references/subpixel_upsampling.json` | `fa2f1d4a363883432890b01663e993e2f786da5b99f1d52b33fd1b5b754dc88c` |
| `research/references/temporal_reconstruction.json` | `22e18f0b7bc707da5623196f35b98c8264a43a8faf854181e49b94f30b35d14b` |
| `src/repixel/data/acquisition.py` | `791cf1545d60a277aae754ce399ad74cf2dd89b1b3478adb6fb071c64fc03c4a` |
| `src/repixel/data/augmentation.py` | `0039954d369a1937a4fe80fd4c537c57355efba487bcd9b8a7291ce517ecd5bb` |
| `src/repixel/data/dataset.py` | `e2483ef82638db5e456aa1ef76d8920261a9f0fa7df2e0e6689fb258fd711fe2` |
| `src/repixel/data/degradation.py` | `4a33657b32e3887fd9167c25125cee716c13a4c97b144d8bbfb2649c55b4f650` |
| `src/repixel/data/manifests.py` | `03a6837f9bc30ef11a3f3d25575e6a0b7a008d031f8048b378308e1881a4bfaf` |
| `src/repixel/data/synthetic.py` | `468413a3ed25f0575eabfe693e95fcdeb119454f6b7d0acf0a8c702a77cfa988` |
| `src/repixel/training/checkpoint.py` | `f1b5c9b734bb3db46459c0ae0d12ef3e1adba6c2d317ffc49b62a42911cca0b4` |
| `src/repixel/training/engine.py` | `ce8f207fc6c0e73acdbfb992dc35e5016e11e39d3316700e4983e842fef0dc8b` |
| `src/repixel/training/reproducibility.py` | `5cf45a7c7c38e2e8e56c40f91b880ef76c8226167c592e50f1ed2d97a70ab316` |
| `src/repixel/training/tracking.py` | `0d6e111586329f8bc1b2b4a9b08e66d281581383240f293e1f7710ae558c33f6` |
| `tests/test_training_integration.py` | `0add988699d023e0ea048cb87c35539cd157ee1789f3a6084b28d9093bf1184a` |

## Original fixture identities

These are exact file/source/content identities from the actual combined manifest.
The source hashes cover complete source-manifest UTF-8 bytes; LR/HR hashes use
A022's dtype/shape-prefixed canonical array format.

| Source | Split | Source manifest SHA256 | LR canonical SHA256 | HR canonical SHA256 |
| --- | --- | --- | --- | --- |
| `p0-original-k00` | train | `6a393cd4d9ef92afef3404b7b7dca9302fd264f119af813e5a5d516161fa9dd3` | `696fa06e0f9876b285c8f765872ce0fa6e2cd41c0601d6d4ff7edd9a2218fef5` | `58df9a4333c637af23f26153a7ee91275966ec74f51cdf33d66832341052d737` |
| `p0-original-k01` | train | `ca00a8a842a2016aaec085878f44d72db32fa0aaa5e42ede9b330ec35b2e02b6` | `e79e44ea0a32ad5fd5c01294b8001723bb7f0c303e6eac4f12bdee696cd0f9f4` | `b9c3031c65ee118e6a0f6c07d0ba4cedcf3480923d17d8403219447cc2b6a1cf` |
| `p0-original-k02` | train | `190bf0ffe5faab43fbfefd22dcc0c22eb1764227797ac62534f451610eae12c9` | `f2d833246095311c514b46aacc2c147cb3a7830e4cbb22575581a559c4eaff48` | `3000caa9eddf1c087e6797b742db2998aff1407581ffe4ed7dd4050b2c77186b` |
| `p0-original-k03` | train | `bc0c6531134447316912b8972ff9c2eacae5de62671a08faa6d00f93d718e329` | `233d5046fa7e8bcf9877e25cf4f258bab2d5ea663839a42de919e01a5657b60d` | `7df73b7f68dd62fbabd7a83edbc5862438b6c52edde01be110fc02d1596827aa` |
| `p0-original-k04` | train | `a9ec5ec68aeb7f6860da5415b4e9cd2fcc665c058530a64fa79b0b0ba814f911` | `7bb839c8488681086a416a5fa5f8d548edc7a18c44524a4bfef38511b58aae27` | `79ebd272c06b289e536d9e0aa69db3c76088785d26709457522895499499e394` |
| `p0-original-k05` | train | `09b5b1fdb074a22170b46cbe666958c66f72923269e74477ce839d0dc776d193` | `7631f3ef7a75480a97b46c222f9b7d22f89636b7166cdddb8676c3de84106eec` | `7bea5d0b32e9e029c9d6688407e4e2aa360f11954b2964a24b3600be1ff033d9` |
| `p0-original-k06` | train | `23aebd1807d2b7752768e3f9b0cbab8826995da41212c76d6a0ef5ae1258f40f` | `f67a2066789fc421b1f065bdb71a5284f678257a9fd6f82e84da935246ff5638` | `f325b6d266e4e1c9726791c96e1b5c7452c7f2ff34dccf28be364bffaa3edb2e` |
| `p0-original-k07` | train | `49d2524f481c2cd2e9d4e3df336d58a00131436144dad37844bd409ca0a11531` | `4b94271c89ee551834058b4e20d4b83a9bca4f70f07f1f086d02df60633a46b6` | `b76b9d590831bb9468f997b97b7d82d2ac5ab4082ec9ed47e6e3f8cfb0ec418a` |
| `p0-original-k08` | validation | `c9ea59b77270b44a124af1adb296c774d981512e202bd5436944f855b937014d` | `a6df0c2499f4e3b9b87e7adbda812e5030cd50fee69ab46fbc1686acf94c4280` | `2fa2ccd06838adcb00fa6b4780cd17e98848a57e1e5cc6e0720fe4eeb426c71f` |
| `p0-original-k09` | validation | `37738fdf5fa2e241a933d387b979436e96c18be31d05b0af96cf2e16b25f5fd1` | `87ec0aa583c585f5adf44bd720c19f98ed9ce9af925a287b9b7a062231cc7b79` | `595c3ac780e322dfb7b646dc9b47f523a1c503f58dce2064d35b18895da33fe3` |
| `p0-original-k10` | validation | `14f746e000ec41d85f9da0fa8840c7d435bb3dd17bac442ab274b3c73e1d62ad` | `cb46f4632abcc176998e314948c696e4722075bb81475be4500561dfe1c1daa9` | `b5a8471d0246aecc6260e3a3b4b8de7d76b8ac8d1f6448749b3d24366c0c1d33` |
| `p0-original-k11` | validation | `b09c6527193cee23786360da1e09c85c9e54eacfe72f66decbb130bad17ac93c` | `390229d0d9ad2b69086c89f584f6cbc3a13f80369ee3dd4b1cb84615b10a5173` | `523abe5e5168035ae5bd53c6bba073beb4b00feb87188fe6075fb511ab68c14d` |
| `p0-original-k12` | test | `b6693e1796850058b57db5f4710e167498dfee444272f5dd7a0ea6c2b09c4dae` | `61968f7b3938f6aa282e68a24093d4e2c625f723ca13bbf2f6ceb989cf5b4f3c` | `68c81dc8a83ee101e4d4f52590d2cc1bcae79bbf85c393cd4b4387dba2f928fb` |
| `p0-original-k13` | test | `ef80eb64fa2ef63abfe6463ec05ae4dc25db2f7e9f9b52479b39dc515ef4328f` | `0a35bebf726bd0dd512eaf9295d270d612071be4a1cd9c44beed05b01bc15f9b` | `980978fefbb5e2d67af4fb48ed59104db6f15186711d34981e8970e67246465c` |
| `p0-original-k14` | test | `c25724d9e9ad25dbb10bed9695d7c8fdc00a9b8075d42c8e124cb76698149784` | `0870e50953a34ee6115c9464c7cd98eebf49b125eb132397b68c34def52ac4e9` | `a57ced3d19f9dd90a2ef30a660563ca982d8506d57687dd39701cd5cb0421513` |
| `p0-original-k15` | test | `ca08102f87c73288b3a0f825101151b573a9bb5cb3a3461eb749ceb4bced0bcf` | `256ccfdd049b569c4f45bf466ac75b67e4a54f192ca27cf815d334e1cd4ecf5a` | `d305f0217ffa4cd27a335f6070b8e037342b24980fb87c3ae0b5765450a2a76e` |
