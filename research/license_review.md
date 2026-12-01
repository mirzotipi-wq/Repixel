# Research and baseline license review

Assignment A018, reviewed 2026-12-01. This is a bounded engineering provenance review, not legal clearance. No external code, data, weights, figures or image assets were acquired or incorporated. Reading primary pages/PDFs through the research tool did not add those assets to this repository.

## Decision

Proceed with attributed research reading, original paraphrases, mathematical derivations and original fixture specifications. Future implementation still requires the accepted Wave 2 specification. All acquisition, copying and redistribution of external assets remains blocked until a specific immutable artifact, applicable terms, required notices and independent acceptance are recorded. Positive license evidence below narrows the work remaining; it does not authorize an unselected download.

The register covers all 28 source records in seven manifests, 21 explicitly unselected code/data/weight categories, and the two named OpenEXR example images. Duplicate sources remain separately mapped to their originating assignment IDs, preventing silent coverage gaps. A017 was read from its worker tree at final SHA256 `94ce91d1a7b07e6f7b189fe2a0e0e4cf89bdd7e5d81ce603e81832c4c16ee48b`; integration must match it.

## Material rights decisions

| Evidence | Observed terms and decision |
| --- | --- |
| [cvf_espcn](https://www.cv-foundation.org/openaccess/content_cvpr_2016/html/Shi_Real-Time_Single_Image_CVPR_2016_paper.html) | CVF says copyright and rights remain with authors or other rightsholders. Open access is not a general grant for figures, text, code, data or weights. |
| [cvf_senet](https://openaccess.thecvf.com/content_cvpr_2018/html/Hu_Squeeze-and-Excitation_Networks_CVPR_2018_paper.html) | Primary CVF search result supplies its retained-rights notice; direct open returned HTTP 403. No full-page or permissive reuse grant claimed. |
| [edsr_paper](https://arxiv.org/html/1707.02921v1) | Version 1 identifies the arXiv perpetual non-exclusive license. The author grant to arXiv is not a general downstream paper/code/weight license. |
| [espcn_arxiv](https://arxiv.org/abs/1609.05158v2) | Version 2 view-license link resolves to arXiv nonexclusive distribution terms. No permissive downstream paper-asset reuse grant inferred. |
| [icnr_paper](https://arxiv.org/abs/1707.02937) | Paper view-license link resolves to arXiv nonexclusive distribution terms. No separate implementation, weight or dataset license established. |
| [swin_paper](https://arxiv.org/html/2103.14030v2) | This version is labeled CC BY 4.0; the official deed requires attribution, license link and change indication. Only material actually covered by that paper license; no third-party or separate code/data/model rights inferred. |
| [restormer_paper](https://arxiv.org/html/2111.09881v2) | This version is labeled CC BY-NC-SA 4.0. Official terms include attribution, noncommercial use and share-alike for adaptations. Copying into unrestricted distributable project material remains blocked; no commercial permission or separate model/code license inferred. |
| [distill](https://distill.pub/2016/deconv-checkerboard/) | Article licenses its diagrams and text under CC BY 2.0 except otherwise noted; reused figures are explicitly excluded. Review each figure caption and attribution before any reuse; linked source repository not reviewed or acquired. |
| [pytorch](https://github.com/pytorch/pytorch/blob/main/LICENSE) | Mutable upstream LICENSE permits source/binary redistribution with retained notices and conditions; multiple contributor notices appear. Not a frozen 2.15 documentation or wheel inventory; package licenses do not authorize external model weights. No documentation blocks or code copied. |
| [onnx](https://github.com/onnx/onnx/blob/main/LICENSE) | Upstream Apache 2.0 terms include license, modified-file notices, retained notices and applicable NOTICE obligations. Mutable repository license alone does not identify every hosted document/image artifact; exact revision and provenance remain required. |
| [w3c](https://www.w3.org/copyright/software-license-2023/) | CSS Color 4 permissive-document link resolves to this software/document license; grants copying/modification/distribution subject to full notice, existing notices and change attribution. Do not substitute the separately titled restrictive document license. Draft/version and per-asset notices still matter. |
| [unser](https://bigwww.epfl.ch/publications/unser0001.pdf) | First page identifies copyright 2000 IEEE. Author-hosted accessibility is not a permissive copying grant. |
| [unflow](https://cdn.aaai.org/ojs/12276/12276-13-15804-1-2-20201228.pdf) | First page identifies copyright 2018 AAAI and all rights reserved. AAAI article landing returned only a short response; PDF notice used. No code/data/weight permission inferred. |
| [taa_survey](https://research.nvidia.com/labs/rtr/publication/yang2020survey/) | Institutional page provides publication metadata and abstract; no permissive asset reuse grant was established. No full-paper rights inference and no full-text claim. |
| [fsr_sdk](https://gpuopen.com/manuals/fidelityfx_sdk/license/) | AMD 2024 SDK license grants software and associated-documentation reuse subject to retaining copyright and permission notice. Unpinned SDK page does not prove coverage of every website image, sample dependency or independently downloaded artifact. |
| [fsr2_code](https://github.com/GPUOpen-Effects/FidelityFX-FSR2/blob/master/LICENSE.txt) | FSR2 license labels 2.2 and copyright 2022-2023 AMD; source reuse requires copyright and permission notice. Mutable master was not pinned; this is not blanket clearance for the 2.3.3 website or third-party assets. |
| [vulkan](https://github.com/KhronosGroup/Vulkan-Guide/blob/main/LICENSE.adoc) | Primary Vulkan depth guide opened; license URL returned DisabledError. No reuse grant established. All copied documentation/code/figures blocked; original scalar depth equations and citations only. |
| [openexr](https://github.com/AcademySoftwareFoundation/openexr/blob/main/LICENSE.md) | Source redistribution retains copyright, conditions and disclaimer; binary distribution reproduces these; names may not endorse derived products without permission. Mutable software license does not establish exact webpage/figure or test-image rights. No source/images acquired. |

Swin paper reuse could be considered under its exact CC BY 4.0 terms after attribution and third-party checks. Restormer paper material is blocked for unrestricted project incorporation because its observed NC/SA terms require a separate compatible use decision; its ideas can still inform independently written research. Distill excludes borrowed figures from its blanket article notice. W3C CSS links the Software and Document License, not the separately titled document license; this review checked the actual link.

FSR2 master license identifies version 2.2, while the research manual identifies 2.3.3. This review preserves the mismatch and separately records the current SDK license. No license is transferred between versions or unrelated website content by assumption. ONNX and PyTorch upstream software licenses likewise do not establish exact hosted documentation, wheel, model or dataset rights.

## Source coverage

| Source record | Artifact | Evidence keys | Copying decision |
| --- | --- | --- | --- |
| attention:S1 | [Squeeze-and-Excitation Networks](https://openaccess.thecvf.com/content_cvpr_2018/html/Hu_Squeeze-and-Excitation_Networks_CVPR_2018_paper.html) | cvf_senet | blocked_unresolved_or_restricted_rights |
| attention:S2 | [Swin Transformer: Hierarchical Vision Transformer using Shifted Windows](https://arxiv.org/html/2103.14030v2) | swin_paper | blocked_pending_specific_notice_and_asset_check |
| attention:S3 | [Restormer: Efficient Transformer for High-Resolution Image Restoration](https://arxiv.org/html/2111.09881v2) | restormer_paper | blocked_for_unrestricted_project_incorporation_NC_SA |
| cnn_residual:R1 | [Real-Time Single Image and Video Super-Resolution Using an Efficient Sub-Pixel Convolutional Neural Network](https://www.cv-foundation.org/openaccess/content_cvpr_2016/papers/Shi_Real-Time_Single_Image_CVPR_2016_paper.pdf) | cvf_espcn | blocked_unresolved_or_restricted_rights |
| cnn_residual:R2 | [Enhanced Deep Residual Networks for Single Image Super-Resolution](https://arxiv.org/html/1707.02921v1) | edsr_paper | blocked_unresolved_or_restricted_rights |
| cnn_residual:R3 | [torch.nn.Conv2d](https://docs.pytorch.org/docs/2.15/generated/torch.nn.Conv2d.html) | pytorch | blocked_pending_exact_artifact_revision_scope_and_notices |
| cnn_residual:R4 | [torch.nn.PixelShuffle](https://docs.pytorch.org/docs/2.15/generated/torch.nn.PixelShuffle.html) | pytorch | blocked_pending_exact_artifact_revision_scope_and_notices |
| flow_antialiasing:F1 | [FidelityFX Super Resolution 2.3.3 (FSR2)](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-temporal/) | fsr_sdk, fsr2_code | blocked_pending_exact_artifact_revision_scope_and_notices |
| flow_antialiasing:F2 | [UnFlow: Unsupervised Learning of Optical Flow with a Bidirectional Census Loss](https://cdn.aaai.org/ojs/12276/12276-13-15804-1-2-20201228.pdf) | unflow | blocked_unresolved_or_restricted_rights |
| flow_antialiasing:F3 | [A Survey of Temporal Antialiasing Techniques](https://research.nvidia.com/labs/rtr/publication/yang2020survey/) | taa_survey | blocked_unresolved_or_restricted_rights |
| spatial_sampling:S1 | [Sampling—50 Years After Shannon](https://bigwww.epfl.ch/publications/unser0001.pdf) | unser | blocked_unresolved_or_restricted_rights |
| spatial_sampling:S2 | [ONNX Resize operator documentation](https://onnx.ai/onnx/operators/onnx__Resize.html) | onnx | blocked_pending_exact_artifact_revision_scope_and_notices |
| spatial_sampling:S3 | [CSS Color Module Level 4](https://www.w3.org/TR/2026/CRD-css-color-4-20261201/) | w3c | blocked_pending_specific_notice_and_asset_check |
| subpixel_upsampling:R1 | [PixelShuffle — PyTorch 2.15 documentation](https://docs.pytorch.org/docs/2.15/generated/torch.nn.PixelShuffle.html) | pytorch | blocked_pending_exact_artifact_revision_scope_and_notices |
| subpixel_upsampling:R2 | [Real-Time Single Image and Video Super-Resolution Using an Efficient Sub-Pixel Convolutional Neural Network](https://arxiv.org/abs/1609.05158v2) | espcn_arxiv | blocked_unresolved_or_restricted_rights |
| subpixel_upsampling:R3 | [torch.nn.functional.interpolate — PyTorch 2.15 documentation](https://docs.pytorch.org/docs/2.15/generated/torch.nn.functional.interpolate.html) | pytorch | blocked_pending_exact_artifact_revision_scope_and_notices |
| subpixel_upsampling:R4 | [Checkerboard artifact free sub-pixel convolution: A note on sub-pixel convolution, resize convolution and convolution resize](https://arxiv.org/pdf/1707.02937) | icnr_paper | blocked_unresolved_or_restricted_rights |
| subpixel_upsampling:R5 | [Deconvolution and Checkerboard Artifacts](https://distill.pub/2016/deconv-checkerboard/) | distill | blocked_pending_specific_notice_and_asset_check |
| subpixel_upsampling:R6 | [ConvTranspose2d — PyTorch 2.15 documentation](https://docs.pytorch.org/docs/2.15/generated/torch.nn.ConvTranspose2d.html) | pytorch | blocked_pending_exact_artifact_revision_scope_and_notices |
| temporal_reconstruction:T1 | [FidelityFX Super Resolution 2.3.3 manual](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-temporal/) | fsr_sdk, fsr2_code | blocked_pending_exact_artifact_revision_scope_and_notices |
| temporal_reconstruction:T2 | [A Survey of Temporal Antialiasing Techniques](https://research.nvidia.com/labs/rtr/publication/yang2020survey/) | taa_survey | blocked_unresolved_or_restricted_rights |
| temporal_reconstruction:T3 | [FidelityFX FSR2 LICENSE.txt](https://github.com/GPUOpen-Effects/FidelityFX-FSR2/blob/master/LICENSE.txt) | fsr2_code | blocked_pending_exact_artifact_revision_scope_and_notices |
| hdr_depth:D1 | [Vulkan Guide: Depth](https://docs.vulkan.org/guide/latest/depth.html) | vulkan | blocked_unresolved_or_restricted_rights |
| hdr_depth:C1 | [Scene-Linear Image Representation](https://openexr.com/en/latest/SceneLinear.html) | openexr | blocked_unresolved_or_restricted_rights |
| hdr_depth:C2 | [Test Images descriptions](https://openexr.com/en/latest/test_images/index.html) | openexr | blocked_unresolved_or_restricted_rights |
| hdr_depth:E1 | [FidelityFX Super Resolution 2.3.3: Exposure](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-temporal/) | fsr_sdk, fsr2_code | blocked_pending_exact_artifact_revision_scope_and_notices |
| hdr_depth:L1 | [OpenEXR LICENSE.md](https://github.com/AcademySoftwareFoundation/openexr/blob/main/LICENSE.md) | openexr | blocked_unresolved_or_restricted_rights |
| hdr_depth:L2 | [FidelityFX-FSR2 LICENSE.txt](https://github.com/GPUOpen-Effects/FidelityFX-FSR2/blob/master/LICENSE.txt) | fsr2_code | blocked_pending_exact_artifact_revision_scope_and_notices |

## Original alternatives and implementation handoff

- **spatial_sampling:** Original scalar half-pixel/bilinear/box arithmetic, ramps, constants, impulses and checkerboards from A011; no external images.
- **cnn_residual:** Original Plain24 and Res16x3 specifications with from-scratch initialization and original synthetic tensors; no EDSR/ESPCN source or checkpoints.
- **subpixel_upsampling:** Original explicit index-permutation and resize operators with one-hot/constant fixtures; no copied ICNR or Distill implementation.
- **attention:** Original finite channel-gating/window ablations using the accepted CNN control; draw original diagrams and derive counts; no pretrained attention model.
- **temporal_reconstruction:** Original bilinear history equations and synthetic moving shapes with analytic displacement/depth; no FSR2 implementation.
- **flow_antialiasing:** Original translated grids, occlusion masks and brightness-change fixtures with known analytic motion; no UnFlow model or external flow dataset.
- **hdr_depth:** Original scalar projection/exposure derivations and synthetic depth/HDR numeric vectors; no copied graphics, textures, models or scene assets.

OpenEXR BrightRings.exr and WideColorGamut.exr were mentioned as descriptions, not selected as training/evaluation assets. Their per-image rights are unresolved. Use original numeric vectors and procedural patterns, including negative, above-one, NaN and infinity cases, without downloading these images.

The repository Apache-2.0 license and original-author provenance statements support original repository contributions, not relicensing of third-party content. Original synthetic fixtures still need a generator/formula/seed/hash manifest and an explicit declaration that no external textures, meshes, photographs or screenshots are embedded. No patent, trademark, privacy or trained-model provenance clearance is claimed.

The existing `third_party/licenses.json` remains a separate 22-package metadata inventory. This review neither replaces it nor claims complete transitive/binary notice coverage. Future code, data and checkpoint records need exact sources, version/content hashes, license scope, intended use, notices, data provenance and an independent acceptance decision before acquisition.

## Verification and retained failures

The verifier below checks every input manifest hash and exact source ID/URL pair, explicit decisions and alternatives, empty acquisitions, dependency boundary, context handshake, and the exact 30-field report using both runtime and formal schema validation plus generated Markdown parity. It uses the sibling A017 worktree only when the final manifest is not yet integrated. It performs no implementation, quality, GPU or timing benchmark.

Retained failures: initial long terminal output was truncated and replaced by targeted structured reads; `scripts/check_scope.py` was absent and corrected to the real `scripts/validate_scope.py`; SENet direct CVF access returned HTTP 403 with primary search-record fallback; AAAI landing was insufficient and the publisher PDF was used; Vulkan license retrieval returned DisabledError; A017 was initially absent and subsequently reviewed at its final hash. The earlier A011–A017 retrieval failures remain in their unchanged manifests.

<!-- A018-VERIFIER-START -->
```python
from pathlib import Path
import hashlib, json, sys
root = Path.cwd()
load = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
r = load(root / 'research/license_register.json')
assert r['acquisitions'] == [] and r['coverage']['manifest_count'] == 7
expected = set()
for m in r['reviewed_manifests']:
    p = root / m['path']
    if not p.exists() and m['assignment'] == 'A017':
        p = root.parent / 'a017' / m['path']
    assert sha(p) == m['sha256'], m['path']
    data = load(p)
    refs = data.get('sources', data.get('references', []))
    assert [s['id'] for s in refs] == m['reference_ids']
    expected.update((m['path'], s['id'], s['url']) for s in refs)
actual = {(a['manifest_path'], a['reference_id'], a['source_url']) for a in r['reference_artifacts']}
assert actual == expected and len(actual) == len(r['reference_artifacts']) == 28
assert len({a['id'] for a in r['reference_artifacts']}) == 28
for a in r['reference_artifacts']:
    assert a['source_url'].startswith('https://') and a['license_evidence']
    assert all(e in r['evidence_catalog'] for e in a['license_evidence'])
    assert len(a['allowed_use_decision']) == 6 and all(a['allowed_use_decision'].values())
    assert a['original_alternative'] and a['required_before_incorporation'] and not a['acquired']
for a in r['unselected_external_asset_categories'] + r['named_unacquired_assets']:
    assert a['allowed_use_decision'].startswith('blocked') and a['original_alternative'] and not a['acquired']
assert len(r['unselected_external_asset_categories']) == 21 and len(r['named_unacquired_assets']) == 2
assert sha(root / 'third_party/licenses.json') == r['dependency_inventory_boundary']['sha256']
assert len(load(root / 'third_party/licenses.json')['packages']) == 22
assert sha(root / 'LICENSE') == r['original_material'][0]['license_evidence']['sha256']
c = root / '.agents/reports/contexts/A018.json'
assert sha(c) == r['context_binding']['context_sha256']
context = load(c)
assert hashlib.sha256(context['prior_handoff']['content'].encode()).hexdigest() == r['context_binding']['concise_handoff_sha256']
audit = load(root / '.agents/reports/waves/01_audit.json')['transition_review']
assert audit['status'] == 'approved' and audit['concise_handoff']['sha256'] == r['context_binding']['concise_handoff_sha256']
report = load(root / '.agents/reports/agents/018.json')
sys.path.insert(0, str(root / 'scripts'))
from report_assignment import FIELDS, render
assert len(report) == 30 and set(report) == set(FIELDS)
assert (root / '.agents/reports/agents/018.md').read_text() == render(report)
sys.path.insert(0, str(root / '.agents/orchestration'))
from orchestrator import validate_report
registry = load(root / '.agents/config/agent_registry.yaml')
validate_report(report, next(t for t in registry['tasks'] if t['id'] == 'A018'))
import jsonschema
jsonschema.Draft202012Validator(load(root / '.agents/schemas/report.schema.json')).validate(report)
print('PASS: 7 manifest hashes, 28 exact source records, 21 blocked categories, 2 blocked images, 22 dependency boundary pins, context/transition hashes, exact 30-field schema/runtime/Markdown parity')
```
<!-- A018-VERIFIER-END -->
