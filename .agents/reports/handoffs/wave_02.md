# Wave 02 handoff

Status: **ready_for_review**. Readiness only; this does not change task or wave state.

## Generated At

2026-12-01T21:58:30.545584+00:00

## Campaign Id

repixel-campaign-001

## Source State Revision

44

## Ready For Completion

True

## Blockers

```json
[]
```

## Tasks

```json
[
  {
    "id": "A011",
    "agent_id": "011",
    "title": "Sampling and spatial reconstruction foundations",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A011.report",
    "report_sha256": "b855d965053f0a14c650425c40d119b55d906562d4a6c25fad0a56015430f054",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      "research/spatial_sampling.md contains equations, worked fixtures, proposed interface and embedded executed arithmetic verifier.",
      "research/references/spatial_sampling.json contains three inspected primary sources and explicit incorporation restrictions.",
      "Consumed approved context/handoff hashes verified; output scope limited to the four assigned files."
    ],
    "review": {
      "evidence": [
        "Read original derivations, boundary/shape tables, crop/degradation and color assumptions; choices and research limits are explicit.",
        "Opened primary ONNX Resize, W3C dated Color4 and EPFL sampling records; verified half-pixel and sRGB equations against official source text.",
        "Independently executed the reviewed embedded rational/float verifier: centers, constants, impulse arrays/products, crops, checkerboard averages, alias example and color cases passed.",
        "Scope check passed four exact paths; final cross-topic reconciliation remains A019/A020 and no graphics implementation is claimed."
      ],
      "recorded_at": "2026-12-01T21:30:17.133745+00:00",
      "report_sha256": "b855d965053f0a14c650425c40d119b55d906562d4a6c25fad0a56015430f054",
      "reviewed_at": "2026-12-01T21:30:16.781124+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "Research specification only. Original embedded arithmetic verifier is retained as reproducible evidence, not a runtime implementation.",
      "Reference metadata separately records paper, documentation and asset-license limits."
    ],
    "tests_executed": [
      "Executed original rational and floating arithmetic verifier embedded in research/spatial_sampling.md.",
      "Executed strict report.schema.json validation, runtime validate_report, Markdown renderer identity, 30-field/evidence type checks and reference metadata presence checks."
    ],
    "test_results": [
      "Arithmetic verifier passed: centers/dimensions/inversion and constant fields for 8 (width,scale) combinations; four impulse arrays, 2D peak products, both crop/checkerboard/HR-impulse degradations, seven alias-equality points and sRGB numeric/round-trip cases.",
      "Measured arithmetic values: box response at LR Nyquist 0.7071067811865476 for 2x and 0.6532814824381883 for 4x. These are scalar formula calculations, not benchmarks.",
      "Strict JSON schema, runtime report validator, exactly 30 fields, evidence list types, Markdown renderer identity and all three reference metadata records passed; git diff --check passed."
    ],
    "failed_approaches": [
      "Initially inspected generic W3C document-license page; followed the actual Color 4 permissive-license link before recording applicable Software and Document License."
    ],
    "limitations": [
      "No image backend, export, training, dataset, weight, GPU, paid API or performance work.",
      "No reproduced paper quality results. Arithmetic checks do not validate a deployed implementation.",
      "Reference URLs are live unless versioned; licenses do not constitute rights clearance for unrelated assets.",
      "Worker completion awaits independent coordinator acceptance; no canonical state/maturity edited."
    ],
    "technical_debt": [
      "A019 must reconcile padding, tensor layout, color/exposure and degradation contracts with A013/A017.",
      "Higher-quality anti-alias filters, HDR/alpha, full/backend comparison and tiled inference remain unspecified or unverified."
    ],
    "next_tasks": [
      "A018 review reference allowed-use restrictions.",
      "A019 reconcile 2x/4x convention with all accepted research; A020 independently challenge derivations.",
      "After Wave2 acceptance implement bounded original synthetic baseline and independent fixture tests."
    ],
    "handoff_instructions": [
      "Preserve exact half-pixel mapping and crop origin; do not silently substitute library defaults.",
      "Keep research completion separate from implemented pixel processing and measured quality.",
      "Coordinate source changes with full/concise context review; no worker push."
    ],
    "next_acceptance_criteria": [
      "A019/A020 accept or explicitly revise mapping, color and border choices.",
      "Next implementation passes documented constant/impulse/alias/color/crop fixtures, RGB channel isolation and invalid inputs for 1x1, 1x7, 3x2 and 7x5 at both scales.",
      "Record versions, exact output sizes and tolerances for measured backend comparisons; report full-image and boundary errors separately."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A012",
    "agent_id": "012",
    "title": "CNN and residual-network specifications",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A012.report",
    "report_sha256": "9999161de9c86771b05e09ddf94b5678289d10dba7f04d129824907a43b7bbdb",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      "research/cnn_residual.md provides two fully enumerated original candidates and all four native scale configurations.",
      "research/references/cnn_residual.json provides 4 actual primary/official references with dates and restrictions.",
      "Exact arithmetic results in test_results reproduce all count/memory rows; source inspection distinguishes proposal/paper evidence from repo execution.",
      "Strict formal schema, all 30 actual fields, required list evidence, renderer parity, references and current repository report validator passed after preserving/recovering the verification-harness failure."
    ],
    "review": {
      "evidence": [
        "Read all layer/shape/count/memory/budget derivations and opened original EDSR text and official Conv2d/PixelShuffle definitions.",
        "Independently reran the embedded layer-sum arithmetic: Plain24 13692/21504 and Res16x3 16108/21328 parameters, exact MAC and memory ledger checks passed.",
        "Strict 30-field JSON schema and Markdown parity passed; exact four-file scope checked before integration.",
        "Research only; A019 must reconcile A012 zero padding with A013 replication and experimental budgets before implementation."
      ],
      "recorded_at": "2026-12-01T21:34:34.491560+00:00",
      "report_sha256": "9999161de9c86771b05e09ddf94b5678289d10dba7f04d129824907a43b7bbdb",
      "reviewed_at": "2026-12-01T21:34:34.422471+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "Research prose and references only; no reusable implementation created.",
      "Per-layer and closed-form parameter sums plus output/memory calculations are reproduced inside the research document.",
      "Proposed future fixed protocol has 12 runs, 100 updates/run, 60-second per-run and 900-second overall caps; this is not executed or activated policy."
    ],
    "tests_executed": [
      "A012 context and approved transition hash binding check.",
      "Four parameter/MAC configurations independently checked against layer sums and closed forms; 3 shape cases per configuration; named forward tensor ledger arithmetic.",
      "Strict report.schema.json validation, exact 30-field set, list-form commands/tests/results/evidence, Markdown renderer parity and declared four-file registered scope.",
      "Extracted Markdown verification code executed in an isolated namespace; all assertions passed.",
      "Current scripts/validate_repository.py reports check; git diff --check."
    ],
    "test_results": [
      {
        "name": "context_transition_binding",
        "passed": true
      },
      {
        "name": "architecture_integer_arithmetic",
        "passed": true,
        "rows": [
          {
            "macs_64x64": 55738368,
            "macs_per_lr_pixel": 13608,
            "model": "Plain24",
            "named_forward_activation_bytes_64x64": 3194880,
            "parameters": 13692,
            "scale": 2
          },
          {
            "macs_64x64": 87588864,
            "macs_per_lr_pixel": 21384,
            "model": "Plain24",
            "named_forward_activation_bytes_64x64": 5554176,
            "parameters": 21504,
            "scale": 4
          },
          {
            "macs_64x64": 65470464,
            "macs_per_lr_pixel": 15984,
            "model": "Res16x3",
            "named_forward_activation_bytes_64x64": 5029888,
            "parameters": 16108,
            "scale": 2
          },
          {
            "macs_64x64": 86704128,
            "macs_per_lr_pixel": 21168,
            "model": "Res16x3",
            "named_forward_activation_bytes_64x64": 7389184,
            "parameters": 21328,
            "scale": 4
          }
        ]
      },
      {
        "field_count": 30,
        "name": "strict_schema_and_report_contract",
        "passed": true
      },
      {
        "name": "report_renderer_parity",
        "passed": true
      },
      {
        "name": "declared_registered_scope",
        "passed": true,
        "paths": [
          "research/cnn_residual.md",
          "research/references/cnn_residual.json",
          ".agents/reports/agents/012.json",
          ".agents/reports/agents/012.md"
        ]
      },
      {
        "count": 4,
        "name": "reference_records",
        "passed": true
      },
      {
        "errors": [],
        "name": "repository_report_validator",
        "passed": true
      },
      {
        "name": "git_diff_check",
        "passed": true
      }
    ],
    "failed_approaches": [
      "Direct CVF page/PDF fetches blocked with HTTP 403; no papers or figures were downloaded to the repository.",
      "Attempt to read scripts/validate_reports.py and scripts/check_scope.py found nonexistent paths; no files were changed by that attempt.",
      "Initial validation harness shared its namespace with the document arithmetic: TypeError unsupported operand types for / int and str. Shell continued to the separate report validator, so outer exit 0 was not treated as complete success; corrected harness exited 0 with all checks."
    ],
    "limitations": [
      "No instantiated model, forward/backward, training, quality, latency, process-memory or GPU test was run.",
      "No external code/figures/datasets/weights acquired; literature quality is not a repository result.",
      "Future experiment protocol requires A011/A013/A017/A018/A019 reconciliation, Wave 2 acceptance and available resource reservation.",
      "Report completion is author evidence only; independent coordinator acceptance pending.",
      "Session/provider tokens and cost remain unknown, not zero."
    ],
    "technical_debt": [
      "Implement exact layer/operator checks and all phase/border fixtures only after research gate.",
      "Named-tensor accounting must be complemented by observed peak memory and representative workloads.",
      "Freeze fixture generator, metric/degradation hashes and approved future budget before comparisons."
    ],
    "next_tasks": [
      "A019 reconcile architecture/sampling/operator/metric contracts.",
      "A020 independently review arithmetic, source manifest and comparison limits.",
      "Later implementation assignment instantiate all four configurations and verify parameters, gradients, shapes and deterministic zero-head baseline."
    ],
    "handoff_instructions": [
      "Preserve zero graphics/training capability claims until implementation and measurements exist.",
      "Review all four scoped files; do not modify campaign state from this worker branch.",
      "No direct main push, no worker push, no external asset acquisition or training follows from this report."
    ],
    "next_acceptance_criteria": [
      "Independent reviewer confirms every operation/bias/shape and each parameter/MAC count.",
      "Current report renderer, formal schema, repository report validation and write-scope check pass.",
      "Research gate and shared conventions reviewed before source implementation; complete bounded experiments required before any quality preference."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A013",
    "agent_id": "013",
    "title": "Subpixel convolution and reconstruction operators",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A013.report",
    "report_sha256": "81a9e80fedf75bb8d366ddeecbad9a375b21953d3861be8f50ba3be7c205c701",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      "2x/4x mapping, shape derivations and direct/staged alternatives are in research/subpixel_upsampling.md.",
      "Executed 240 mapped values and 240 one-hot positions, two exact ICNR identities, bias perturbations, constant/small/odd/even dimensions, two bilinear steps and padding/overlap fixtures.",
      "Six browsed primary references have direct URLs, retrieval dates and explicit no-incorporation/license boundaries.",
      "Reproducible proposed operator/training protocols name baselines, accounting assumptions, controls, metrics and stopping/rejection thresholds."
    ],
    "review": {
      "evidence": [
        "Read indexing, ICNR, interpolation, padding and compute/memory derivations; opened primary ICNR section 2 and official operator definitions.",
        "Independent original CPU rerun passed 240 indexing values, 240 exhaustive one-hot cases, both ICNR identities, bias perturbation, constants, steps, borders and overlap.",
        "Resolved RSR013001 before acceptance: corrected prose far-edge coordinates and added six width/scale tail checks; corrected unequal H-CN head-MAC wording and reference metadata. Authored report preserved separately.",
        "Corrected fixture, strict JSON schema and report render passed. Four-file worker scope checked. A019 must reconcile padding, color and experimental budgets; no model training or measured quality/latency claimed."
      ],
      "recorded_at": "2026-12-01T21:35:19.017379+00:00",
      "report_sha256": "81a9e80fedf75bb8d366ddeecbad9a375b21953d3861be8f50ba3be7c205c701",
      "reviewed_at": "2026-12-01T21:35:18.926163+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "Original research note, six-source reference register and full 30-field JSON/Markdown report only.",
      "Runnable original verification snippet is embedded in documentation; no source/package/test-suite implementation files added.",
      "No dependency installs, datasets, pretrained weights, paid APIs, GPU execution, campaign-state mutation or remote push.",
      "Coordinator integration addendum: corrected far-edge examples, clarified H-CN unequal head MACs, added tiny tail-coordinate assertions, and removed documentation-redirect wording from paper reference metadata. No runtime implementation added."
    ],
    "tests_executed": [
      "/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -B - <<'PY'\nfrom pathlib import Path\ntext=Path('research/subpixel_upsampling.md').read_text()\ncode=text.split('```python\\n',1)[1].split('```',1)[0]\nexec(compile(code,'research/subpixel_upsampling.md:fixture','exec'))\nPY",
      "Read-only arithmetic/source-binding/reference/schema assertions in report-generation heredoc",
      "python -B scripts/validate_repository.py reports",
      "git diff --cached --check",
      "python -B heredoc: check exact staged four-file scope against A013 registry scope",
      "Coordinator independently reran original 240-index/240-one-hot CPU fixture, then corrected fixture including exact tail coordinates for widths 1,3,8 at 2x/4x; strict schema and renderer parity checked."
    ],
    "test_results": [
      {
        "exit_code": 0,
        "measurement_kind": "correctness fixtures only; not latency, training or quality benchmark",
        "name": "Tiny CPU operator fixtures",
        "results": {
          "device": "cpu",
          "index_values": 240,
          "one_hot_cases": 240,
          "scales": {
            "2": {
              "bicubic_step_max": 1.10546875,
              "bicubic_step_min": -0.10546875,
              "bilinear_step": [
                0,
                0,
                0,
                0.25,
                0.75,
                1,
                1,
                1
              ],
              "icnr_max_error": 0.0,
              "phase_gain_spread": 3.0,
              "shape": [
                1,
                2,
                4,
                6
              ]
            },
            "4": {
              "bicubic_step_max": 1.10986328125,
              "bicubic_step_min": -0.10986328125,
              "bilinear_step": [
                0,
                0,
                0,
                0,
                0,
                0,
                0.125,
                0.375,
                0.625,
                0.875,
                1,
                1,
                1,
                1,
                1,
                1
              ],
              "icnr_max_error": 0.0,
              "phase_gain_spread": 15.0,
              "shape": [
                1,
                2,
                8,
                12
              ]
            }
          },
          "status": "passed",
          "threads": 1,
          "torch": "2.15.0+cpu",
          "transpose_interior_values": [
            1.0,
            2.0,
            4.0
          ],
          "zero_pad_corner": 0.4444444477558136
        }
      },
      {
        "exit_code": 0,
        "name": "Head parameter/MAC and named tensor-byte arithmetic",
        "result": "2x/4x numerical table entries recomputed; one MAC per multiply-accumulate; allocation sizes exclude other live tensors"
      },
      {
        "concise_handoff_sha256": "6b1d127965d129f906862eb4d0fa588c8487106b06ee826ad3fb4a75e6fcfc23",
        "context_sha256": "1447372382788734b421177ac058902bca6df1678c5d5ccbc5ae035d9864dd8c",
        "exit_code": 0,
        "name": "Approved source binding",
        "result": "Approved transition, context bytes and complete prior handoff content match"
      },
      {
        "exit_code": 0,
        "name": "Reference register traceability",
        "result": "Every source URL is linked in note and carries retrieval and incorporation/license limits",
        "sources": 6
      },
      {
        "exit_code": 0,
        "fields": 30,
        "name": "Strict JSON report schema and required fields",
        "result": "Draft202012Validator passed"
      },
      {
        "exit_code": 0,
        "name": "Rendered report pair repository gate",
        "result": {
          "errors": [],
          "passed": true
        }
      },
      {
        "changed_files": [
          ".agents/reports/agents/013.json",
          ".agents/reports/agents/013.md",
          "research/references/subpixel_upsampling.json",
          "research/subpixel_upsampling.md"
        ],
        "exit_code": 0,
        "name": "Staged whitespace and exact four-file scope",
        "scope_violations": []
      },
      "Coordinator checks passed: original operator fixture, corrected half-pixel tail coordinates, strict JSON schema and report rendering. Primary ICNR section 2 and official PixelShuffle/Conv2d sources opened."
    ],
    "failed_approaches": [
      "Combined large read was display-truncated; replaced with complete bounded context read and focused relevant documents. No failed mathematical or CPU assertion occurred.",
      "Attempted to read scripts/check_scope.py; path does not exist. Located scripts/validate_scope.py with rg --files and used its permitted function for exact staged-scope validation; no product changes.",
      "Independent coordinator review caught a prose-only far-edge coordinate error: final two 2x positions were W-0.75,W-0.25, but formula gives W-1.25,W-0.75. Original authored report preserved in audits/A013-authored-report.json; corrected prose and explicit 2x/4x tail assertions added before acceptance. The original embedded fixtures passed because they did not assert this prose example."
    ],
    "limitations": [
      "All checks ran on tiny CPU tensors, Torch 2.15.0+cpu; no Ubuntu local verification, accelerator/export/vendor coverage or native integration.",
      "No data acquisition, training, model quality, PSNR/SSIM/perceptual quality, temporal stability, inference latency, throughput or peak-memory measurement.",
      "Impulse-response spectra, stripes/ramps and trained artifact tests are specified but unexecuted; embedded all-position one-hot tests verify permutation impulses only.",
      "MACs and named tensor storage are derivations, not observed performance. Proposed thresholds require A019 review and authorized implementation.",
      "References are cited only; artifact reuse licenses were not established. External code, figures, data and weights require A018 review before acquisition/incorporation.",
      "Canonical state and maturity are coordinator-owned. Self-authored completion does not equal independent acceptance.",
      "Session tokens, provider costs and external resource usage remain unmeasured; recorded zero policy authorization/counters are not usage proof."
    ],
    "technical_debt": [
      "A019 must reconcile color/exposure/degradation and tensor conventions with A011/A012/A017.",
      "Later implementation must fix generator manifest, export channel ordering, exact backend reproducibility and approved budget before experiments."
    ],
    "next_tasks": [
      "Independent review of indexing, fixture output, citations and comparison fairness.",
      "A019 selects and reconciles one baseline experiment after accepted A011–A018.",
      "After Wave 2 exit, implement operator fixtures and original synthetic experiments within approved resources."
    ],
    "handoff_instructions": [
      "Preserve four-file scope and consumed handoff/context hashes.",
      "Reexecute the sole Python block with the installed CPU environment and compare recorded fixture output.",
      "Do not treat cited paper outcomes or arithmetic counts as RePixel quality/latency evidence; do not promote implementation maturity.",
      "Coordinator records worker/integration/publication commits separately and independently accepts this report."
    ],
    "next_acceptance_criteria": [
      "2x/4x one-hot and index mapping independently agrees with explicit formula; constant, bias, border, step and overlap fixtures reproduce.",
      "A019 reconciles scale/color/border conventions and declares fair comparison budget, data/license prerequisites and stopping criteria.",
      "Any future benchmark records actual hardware/version/seed/latency boundaries; incomplete runs remain partial."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A014",
    "agent_id": "014",
    "title": "Attention and efficient transformer feasibility",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A014.report",
    "report_sha256": "0aa8dedf4b58a62c57d0ffdce6c134f0676e4f4084c6bc8561799f9810e29b57",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      "research/attention.md contains >=3 resolution estimates, explicit precision/memory units/exclusions, fixed finite controls/budgets/rejection thresholds and executable arithmetic verification.",
      "research/references/attention.json records primary direct URLs, retrieval dates, inspected extent, paper licenses and blocked artifact incorporation.",
      "All completion evidence is local authored research; independent acceptance remains coordinator-owned.",
      {
        "path": "research/attention.md",
        "sha256": "63dce40ebcb54f6e8bafc79ea68bcc32be6c926f304f65ed2db2cd4f5c572558"
      },
      {
        "path": "research/references/attention.json",
        "sha256": "56c0609d673e7b6ac62c57a57301a03bda9f1875cf21e4bf9328673935ee9ab9"
      }
    ],
    "review": {
      "evidence": [
        "Read complete attention mechanisms, three-resolution estimates, memory exclusions and finite protocols; primary Swin/Restormer sources and displayed licenses opened.",
        "Independently executed exact integer verifier: global/window/channel MACs, head factors, padded dimensions, storage conversions and stage budgets passed.",
        "Precommit reviewer feedback corrected mechanism table column consistency and profiling to both scales, 36 cells times5seconds within unchanged180seconds.",
        "Strict schema, exact30field report, renderer parity and four-file scope passed. Root table-selector initially matched an unrelated table; restricted selector passed without source change.",
        "Research remains unimplemented and unbenchmarked; A019 reconciles common model/data and adopts only feasible budgets."
      ],
      "recorded_at": "2026-12-01T21:40:04.597561+00:00",
      "report_sha256": "0aa8dedf4b58a62c57d0ffdce6c134f0676e4f4084c6bc8561799f9810e29b57",
      "reviewed_at": "2026-12-01T21:40:04.508315+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "No runtime implementation. Authored research specification and source/license manifest. Embedded arithmetic-only verifier does not allocate tensors.",
      "All 30 report fields retained; JSON rendered through existing script; no canonical state or registry changes."
    ],
    "tests_executed": [
      "Embedded A014 standard-library arithmetic verifier (3 resolutions; literal expected MAC and bytes; equivalent head/window formulas; FP32 factor; singleton/odd padding; 256-window score cap; finite budget arithmetic).",
      "SHA256 context and complete concise-handoff equality plus approved transition binding.",
      "Strict report.schema.json validation, orchestration runtime validate_report and scripts/report_assignment render parity.",
      "Reference metadata completeness and exact scoped changed-path inspection; git diff --check."
    ],
    "test_results": [
      {
        "detail": "Both PASS lines: 3 resolutions and independent counts; padded/chunk memory, odd/singleton sizes, finite budgets.",
        "exit_code": 0,
        "name": "embedded_arithmetic",
        "status": "passed"
      },
      {
        "detail": "Concise and context hashes exactly match approved transition; embedded concise content equals all 22122 file bytes.",
        "exit_code": 0,
        "name": "handoff_context_binding",
        "status": "passed"
      },
      {
        "detail": "Draft202012Validator, runtime validate_report, exactly 30 fields, renderer byte parity, primary source metadata and exact four-path scope passed.",
        "exit_code": 0,
        "name": "strict_schema_runtime_parity_scope",
        "status": "passed"
      },
      {
        "detail": "Corrected isolated harness passed Draft202012Validator, runtime validate_report, exactly 30 fields, renderer byte parity, primary source metadata, four-column mechanism table, both-scale 36-cell profiling and exact four-path scope.",
        "exit_code": 0,
        "name": "strict_schema_runtime_parity_scope",
        "status": "passed"
      }
    ],
    "failed_approaches": [
      "S1 full-text arXiv HTML retrieval returned DisabledError; S1 citation intentionally limited to the observed primary abstract/copyright notice.",
      "Secondary search mirror surfaced but was not relied upon; technical MDTA details checked in primary arXiv HTML.",
      "First combined validation harness executed the embedded verifier in shared globals; its reduction-ratio r=8 overwrote the harness Path r and produced TypeError after arithmetic passed. Corrected harness uses isolated exec globals and a repo variable. Product/research arithmetic unchanged; full corrected checks passed."
    ],
    "limitations": [
      "All neural-quality, latency, memory-peak, training and vendor behavior remain unmeasured; analytic estimates are not benchmarks.",
      "No synthetic generator/manifests or attention implementation authored; future experiment is blocked until A019 freezes/reconciles interfaces and authorization/budget prerequisites.",
      "Paper licensing is point-in-time observed metadata, not code/weights/data/patent clearance or legal certification.",
      "Current CPU host differs from mandated Ubuntu 24.04 CI target; no CI or GPU job run.",
      "Independent root acceptance and A020 review remain required; report completed means research deliverable authored/verified, not independently accepted."
    ],
    "technical_debt": [
      "Freeze generator content hashes and common CNN/upscaler spec with A012/A013/A019.",
      "Specify/verify actual tensor lifetimes, temporary-allocation measurement and exact tiled/global behavior before memory promotion.",
      "Define absolute frame-time target and evaluate representative renderer distributions/temporal behavior in later authorized work."
    ],
    "next_tasks": [
      "A018 reviews artifact permissions separately; no downloads presumed authorized.",
      "A019 reconciles A011-A018 and reserves only available bounded future experiment resources.",
      "A020 independently checks arithmetic, masks, experiment budgets and report evidence before research acceptance."
    ],
    "handoff_instructions": [
      "Consume research/attention.md and research/references/attention.json; rerun embedded verifier; do not promote estimates into measured capabilities.",
      "Keep immutable prior context hashes and failed retrieval history. Integrate only four scoped files after independent review; coordinator records integration SHA.",
      "No push by worker; local commit is handed to root for authorized durable review-branch publication."
    ],
    "next_acceptance_criteria": [
      "Independent verifier reproduces all integer estimates and padded FP32 memory thresholds.",
      "All future candidates meet complete 3-seed/2-scale fixed budgets, correctness, memory, latency and predeclared quality gates before any promotion.",
      "External artifact license review, original data manifest, precise reconstruction interfaces and remaining resource reservation exist before future execution."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A015",
    "agent_id": "015",
    "title": "Motion reprojection and history specifications",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A015.report",
    "report_sha256": "becc1f5b8da2272a87ada80cf6eb4eee569950635abaa99cf7ef31a25069f0ef",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      "research/temporal_reconstruction.md sections 2-5 specify complete mapping/history/reset choices.",
      "Section 6 specifies static/camera/object/invalid-history test expectations.",
      "Section 7 embedded original verifier passed 32 exact assertions.",
      "research/references/temporal_reconstruction.json records three primary sources, retrieved scope/date, licensing limits and no external incorporation.",
      "Strict schema/runtime/Markdown parity and exact four-file working scope checks passed; final commit scope verified separately by coordinator/worker command."
    ],
    "review": {
      "evidence": [
        "Read full specification and independently checked cross-topic UV, direction, raw/output history, jitter and hard-invalid masking conventions against A011 and the companion temporal proposal.",
        "Opened AMD primary documentation, author TAA abstract and UnFlow primary text (A016); attributed claims stay within inspected sources.",
        "Independently reran 32 exact rational assertions covering mapping/jitter/bounds/depth/exposure.",
        "Strict schema, exact30field report, Markdown parity and exact four-file scope passed.",
        "Historical capacity delay is retained. No runtime, training, measured image quality or latency claim; A017/A019 reconcile HDR/depth and aggregate protocols."
      ],
      "recorded_at": "2026-12-01T21:41:24.573294+00:00",
      "report_sha256": "becc1f5b8da2272a87ada80cf6eb4eee569950635abaa99cf7ef31a25069f0ef",
      "reviewed_at": "2026-12-01T21:41:24.480662+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "No runtime implementation. Original specification, reference manifest and embedded standard-library arithmetic verifier only."
    ],
    "tests_executed": [
      "Exact SHA256/context-content/transition-binding assertions.",
      "Embedded rational arithmetic verifier: sign, jitter, dimensions, NDC conversion, half-pixel compatibility, borders, depth thresholds, exposure and accumulation.",
      "Strict Draft202012 report schema plus repository runtime validator, exact 30-field count and Markdown renderer parity.",
      "Exact four-file working scope compared with A015 registry; reference structure and git diff --check."
    ],
    "test_results": [
      {
        "context_sha256": "53f9d806b618fa121f890f7d2b81d2176f3fd9357a2369334dc23c0ed4761194",
        "exit_code": 0,
        "handoff_sha256": "6b1d127965d129f906862eb4d0fa588c8487106b06ee826ad3fb4a75e6fcfc23",
        "name": "Context binding",
        "status": "passed"
      },
      {
        "assertions": 32,
        "exit_code": 0,
        "name": "Exact arithmetic",
        "result": "PASS: 32 exact arithmetic assertions; no runtime or quality benchmark",
        "status": "passed"
      },
      {
        "checks": [
          "Strict Draft202012 schema",
          "Runtime validate_report",
          "30 fields",
          "Exact Markdown parity",
          "Exact four-file working scope",
          "Three-source reference structure",
          "git diff --check"
        ],
        "exit_code": 0,
        "name": "Report and scope validation",
        "status": "passed"
      },
      {
        "exit_code": 0,
        "name": "Embedded verifier integrity",
        "sha256": "785c0de114e14ea710df79c827ffed5dfc158bb31471b3a44f7d454f9ced1d40",
        "status": "passed"
      }
    ],
    "failed_approaches": [
      "Reading scripts/validate_scopes.py failed because the repository uses scripts/validate_scope.py.",
      "Initial inaccessible NVIDIA URL and transient GitHub 503 retained as retrieval failures; neither was used as evidence."
    ],
    "limitations": [
      "Independent acceptance is coordinator/A020-owned and not self-asserted.",
      "Only 32 small arithmetic assertions executed; scenario tests are specifications, not executed renderer tests.",
      "No neural, temporal runtime, GPU, quality, latency or HDR implementation established.",
      "Depth thresholds, age cap and ownership rules are proposed values, not optimized measurements.",
      "Paper abstract only inspected; primary web URLs are mutable and no immutable source archive/commit was acquired.",
      "Missing predicted previous depth, sky and unreliable transparency fall back to spatial reconstruction in the baseline.",
      "A017/A019 must reconcile HDR/depth semantics before implementation; resolution-retention experiments deferred.",
      "External/session token and billing usage remain unmeasured; no paid API or GPU work authorized or executed by this assignment."
    ],
    "technical_debt": [
      "Nearest motion/depth ownership can over-reject on thin/sloped geometry.",
      "HDR negative-range, projection adapter and surface-ID availability need A017/A019 integration.",
      "No backend conformance or floating-point boundary tolerance established."
    ],
    "next_tasks": [
      "A019 reconcile A011/A015/A016/A017 exact interfaces and original fixtures.",
      "A020 independently inspect equations/references and rerun embedded verifier.",
      "After research exit, implement separately authorized CPU baseline and scene-case tests."
    ],
    "handoff_instructions": [
      "Keep history UV and sample-offset jitter definitions unchanged or record an explicit migration.",
      "Never apply raw-frame jitter correction again to unjittered output history.",
      "Do not count test plans, source claims or arithmetic fixtures as temporal implementation or image-quality evidence.",
      "Coordinator owns independent acceptance, integration/publication and canonical state; worker makes no such mutations."
    ],
    "next_acceptance_criteria": [
      "Independent rerun of 32 arithmetic assertions and mapping review.",
      "Strict report schema/runtime/Markdown parity and exact four-path scope validation.",
      "Review motion direction/units/spaces/jitter plus static, camera/object, cut, invalid-history, depth, exposure and resize tests.",
      "Reconcile pending color/depth details before any runtime implementation."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A016",
    "agent_id": "016",
    "title": "Optical flow and anti-aliasing foundations",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A016.report",
    "report_sha256": "e8438a68223f4114d5cc404ab3d0849e3238437c90492a28c2492576a47221e7",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      "research/flow_antialiasing.md provides comparison, convention adapters, failure analysis, eight original scalar fixture groups and three artifact protocols.",
      "research/references/flow_antialiasing.json binds three primary sources to retrieval dates, inspected sections and incorporation restrictions.",
      "Scalar verifier executed and passed; report strict schema/runtime/parity/scope checks are reproduced in final handoff."
    ],
    "review": {
      "evidence": [
        "Read full specification and independently checked cross-topic UV, direction, raw/output history, jitter and hard-invalid masking conventions against A011 and the companion temporal proposal.",
        "Opened AMD primary documentation, author TAA abstract and UnFlow primary text (A016); attributed claims stay within inspected sources.",
        "Independently reran eight scalar groups covering translation, jitter, differing dimensions, occlusion, brightness, alias phases, ghost decay and ambiguity.",
        "Strict schema, exact30field report, Markdown parity and exact four-file scope passed.",
        "Historical capacity delay is retained. No runtime, training, measured image quality or latency claim; A017/A019 reconcile HDR/depth and aggregate protocols."
      ],
      "recorded_at": "2026-12-01T21:41:24.683224+00:00",
      "report_sha256": "e8438a68223f4114d5cc404ab3d0849e3238437c90492a28c2492576a47221e7",
      "reviewed_at": "2026-12-01T21:41:24.480842+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "Research documents and original inline scalar verifier only; no reusable implementation, assets, dependency installs, GPU work or shared configuration changes."
    ],
    "tests_executed": [
      "Extract and execute the A016-VERIFIER-BEGIN/END Python fence from research/flow_antialiasing.md.",
      "Strict report schema, exact30 fields, orchestrator runtime report validator, Markdown renderer parity and registered scope inspection."
    ],
    "test_results": [
      "Original scalar fixture verifier passed: translation/bounds, static jitter, dynamic dimensions, disocclusion ownership, exposure, alias phases, ghost decay and ambiguity counterexample.",
      "Final schema/runtime/parity/scope checks recorded after actual execution; independent acceptance remains coordinator-owned."
    ],
    "failed_approaches": [
      "Initial Horn-Schunck guessed PDF URL inaccessible; not cited as evidence.",
      "Initial older NVIDIA survey URL inaccessible; discovered accessible author lab landing page.",
      "Linked TAA full PDF timed out; source claims restricted to inspected abstract.",
      "Literal phrase search for occlusion mask returned no match; inspected UnFlow unsupervised-loss section directly."
    ],
    "limitations": [
      "No executed flow/TAA/image experiment, neural training, GPU use, latency or quality benchmark.",
      "TAA full text unavailable; no derived claims attributed to inaccessible sections.",
      "Soft thresholds are proposed uncalibrated SDR sweeps; broader HDR/depth semantics require A017/A019.",
      "External token/provider billing and manual compute are unmeasured; no paid API/GPU authorization used.",
      "Report completion denotes authored research and checks, not independent acceptance or canonical maturity promotion."
    ],
    "technical_debt": [
      "Implement proposed fixtures only after Wave2 exit and accepted A019 budget/interface plan.",
      "Calibrate confidence only after representative valid/invalid data exists.",
      "Any external estimator/code/data/weights require artifact-specific rights and acquisition review."
    ],
    "next_tasks": [
      "A019 reconcile A011/A015/A017 sampling, motion, exposure and lifecycle choices.",
      "A020 independently rerun scalar checks, review source restrictions and challenge metric definitions."
    ],
    "handoff_instructions": [
      "Preserve raw versus output-history distinction, sample-offset jitter sign, normalized units and hard-invalid precedence.",
      "Preserve A015 reset on every size/viewport change; dynamic mapping fixture does not authorize retention.",
      "Never use method-selected confidence masks as benchmark scoring masks."
    ],
    "next_acceptance_criteria": [
      "Independent review confirms current-to-previous equations, occlusion/brightness failures, source rights and every named artifact protocol.",
      "Future implementation passes fixtures with explicit float tolerance and records actual failures/results without borrowing paper measurements."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A017",
    "agent_id": "017",
    "title": "Depth, exposure and HDR mathematics",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A017.report",
    "report_sha256": "66bc3e9ba62fd3cc18cc69e56e99073767e9307ef3bb432d22e356049fd390a5",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      "research/hdr_depth.md contains all requested depth/exposure equations, original HDR vectors and executable 61-assertion program.",
      "research/references/hdr_depth.json source manifest SHA256 94ce91d1a7b07e6f7b189fe2a0e0e4cf89bdd7e5d81ce603e81832c4c16ee48b.",
      "Author research work complete; distinct independent acceptance remains coordinator-owned.",
      "Strict report schema/runtime/field count, renderer parity, six source records and precommit four-file scope validation passed.",
      "A018 confirmed exact manifest hash and inspected six records; independently confirmed inaccessible Vulkan license URL and unresolved per-image rights."
    ],
    "review": {
      "evidence": [
        "Read all projection/viewport/finite-infinite/reversed-depth equations and independently checked n=1,f=101 endpoints/interior and axial-versus-range example.",
        "Opened primary Vulkan Depth guide, OpenEXR linear/negative/highlight descriptions and AMD pre-exposure section; no dataset/image acquisition or blanket license claim.",
        "Independently reran61 scalar assertions including depth inverses, invalid inputs, viewport reversal, units, highlights, signed color and exposure/overflow decisions.",
        "Strict30field schema, exactreport parity and four-file scope passed.",
        "A015 previous-view meters and canonical L=I/E semantics reconciled; SDR remains first baseline, HDR and actual float32/backend validation remain deferred."
      ],
      "recorded_at": "2026-12-01T21:45:57.907918+00:00",
      "report_sha256": "66bc3e9ba62fd3cc18cc69e56e99073767e9307ef3bb432d22e356049fd390a5",
      "reviewed_at": "2026-12-01T21:45:57.830657+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "Research Markdown with equations, original vector tables and embedded standard-library verifier; six-source JSON manifest; exact 30-field JSON report and generated Markdown.",
      "No changes to src, runtime, SDK, assets, weights, dependencies, state, configuration or policy."
    ],
    "tests_executed": [
      "Approved transition/context/handoff SHA256 binding assertions.",
      "Embedded arithmetic verifier: endpoints/interior, finite/reversed/infinite/orthographic depth, invalid numeric metadata, viewport reversal, unit/frame distinction, signed/highlight HDR, exposure invariance and invalid/overflow normalization.",
      "Strict Draft202012 report.schema validation and repository runtime validate_report.",
      "Exactly 30 authoritative fields and exact Markdown renderer parity.",
      "Six-source manifest required metadata; precommit four-file registered-scope equality; git diff --check."
    ],
    "test_results": [
      {
        "exit_code": 0,
        "name": "Context and handoff bindings",
        "status": "passed"
      },
      {
        "assertions": 61,
        "exit_code": 0,
        "name": "Original arithmetic verifier",
        "sha256": "802756aa52cfd4ffda3752d2ef02f310cfea9d3c524ab95bac65b00632d7adcb",
        "status": "passed"
      },
      {
        "exit_code": 0,
        "name": "Report schema/runtime/30-fields/Markdown parity",
        "status": "passed"
      },
      {
        "exit_code": 0,
        "name": "Source metadata and precommit four-file scope/diff check",
        "status": "passed"
      }
    ],
    "failed_approaches": [
      "Initial oversized combined inspection returned truncated output; corrected with bounded independent reads rather than treating it as complete.",
      "https://openexr.com/en/latest/LICENSE.html inaccessible via web tool; replaced with upstream evidence.",
      "https://github.com/KhronosGroup/Vulkan-Guide/blob/main/LICENSE.adoc fetch disabled; no grant inferred."
    ],
    "limitations": [
      "Research equations and scalar checks only, awaiting independent acceptance; no depth/HDR/temporal runtime, trained model or benchmark.",
      "Arithmetic uses exact rationals and Python float64 checks, not a float32 precision certification, buffer adapter or GPU test.",
      "No assets, images, weights, package installations, GPU work or paid API calls initiated.",
      "Mutable web references are not immutable artifact pins; software-license evidence is not a blanket grant for websites, figures or images.",
      "Infinite sky, alpha/premultiplication, wide-gamut transforms, log/oblique projections, FP16 and perceptual HDR metrics remain deferred."
    ],
    "technical_debt": [
      "Implementation must add independent buffer-format/float32 roundoff and extreme-range tests before enabling adapters.",
      "Exact version/artifact license review is still required for any future external code/image acquisition or redistribution."
    ],
    "next_tasks": [
      "A018 consumes source manifest at SHA256 94ce91d1a7b07e6f7b189fe2a0e0e4cf89bdd7e5d81ce603e81832c4c16ee48b.",
      "A019 retains SDR baseline and adds separate prerequisite-gated depth/HDR experiments with these conventions.",
      "A020 independently reruns verifier and challenges all derivations/source-rights boundaries."
    ],
    "handoff_instructions": [
      "Integrate only the four scoped files after distinct independent review; do not infer implementation maturity or runtime performance from arithmetic success.",
      "Preserve A015 same-surface previous-view axial meters and canonical L=I/E; no extra exposure rescaling on canonical history or jitter correction on accumulated unjittered history.",
      "Use committed-scope validator with exact base and worker commit; report Markdown must match renderer."
    ],
    "next_acceptance_criteria": [
      "Independent derivation/verifier review covers all depth endpoints and invalids plus highlights, negative values and exposure changes.",
      "Strict report schema/runtime/parity/scope checks pass; A018 source rights and A019 convention reconciliation remain explicit.",
      "Future runtime acceptance separately tests coverage masks, frame units, buffer formats, float32 extremes, overflow, output tags and all table vectors."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A018",
    "agent_id": "018",
    "title": "Research and baseline license review",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A018.report",
    "report_sha256": "660efb529be931d6bac74ea2887ff2e5243fe808432a0aee7fabeef779b24663",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      {
        "coverage": {
          "a017_final_manifest_sha256": "94ce91d1a7b07e6f7b189fe2a0e0e4cf89bdd7e5d81ce603e81832c4c16ee48b",
          "a017_present": true,
          "external_category_records": 21,
          "manifest_count": 7,
          "named_asset_records": 2,
          "reference_records": 28
        },
        "register_sha256": "a928de76ebe95532073af998a25f01076562eae09206836489a531dfeabcb3f7"
      },
      "Embedded verifier and observed passing check output; four assigned files only.",
      "Primary evidence URLs and retrieval observations preserved without copied figures/source/assets."
    ],
    "review": {
      "evidence": [
        "Read per-reference decisions and source catalog, including observed restrictive/unknown rights and separate software/doc/image/weight scopes.",
        "Root opened primary Swin/Restormer license headers, Distill article, FSR2 license2.2 and OpenEXR license; existing primary source retrievals support sampling/operator/temporal documents.",
        "Independently reran complete integrated coverage verifier:7manifest hashes,28exactsource ID/URLpairs,21blocked externalcategories,2blocked namedimages,22dependencyboundarypins, context/transitionbindings all passed.",
        "Strict30field report schema/runtime/render parity and four-file scope passed. Final A017 manifest matches reviewedhash.",
        "No external asset acquired or approved for download; unresolved rights remainblocked with original alternatives; legal/patent/modelprovenance certification notclaimed."
      ],
      "recorded_at": "2026-12-01T21:47:20.407753+00:00",
      "report_sha256": "660efb529be931d6bac74ea2887ff2e5243fe808432a0aee7fabeef779b24663",
      "reviewed_at": "2026-12-01T21:47:20.303536+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "Research records only; no runtime source, campaign state, policy or dependency modifications.",
      "28 source mappings, 21 blocked category records, two named blocked images, exact input hashes and embedded verification program."
    ],
    "tests_executed": [
      "Embedded A018 verifier extracted to /tmp/a018_verify.py: exact source/hash coverage, per-asset decisions, context binding, exact 30 fields, runtime validation, Draft202012 schema and Markdown parity.",
      "git diff --check and registered commit scope verification."
    ],
    "test_results": [
      "PASS: seven manifest hashes and 28 exact source records; 21 blocked external categories and two named blocked images; 22-pin dependency boundary; context and approved handoff hashes.",
      "PASS: exact 30 report fields, formal schema, runtime validator and generated Markdown parity.",
      "PASS: whitespace and four-file scope checks; exact commit SHA provided separately to coordinator."
    ],
    "failed_approaches": [
      "Initial combined context/output display truncated; repeated structured projections and hashes consumed the omitted sections.",
      "Initial attempt to read scripts/check_scope.py failed because the actual script is scripts/validate_scope.py; no product changes made.",
      "CVF SENet direct open returned HTTP 403; primary CVF search-indexed notice used with access limitation.",
      "AAAI article landing gave a short response; primary publisher PDF notice used.",
      "A017 manifest was absent on first inspection; final coverage must be refreshed before commit.",
      "Vulkan Guide LICENSE.adoc independently returned DisabledError; primary guide accessible, copying rights unresolved and blocked.",
      "First scope-validator invocation used numeric 018 and failed Unknown assignment: 018; corrected to the required A018 task ID, then passed all four scoped paths."
    ],
    "limitations": [
      "Mutable license/documentation URLs were inspected on the stated date; no immutable upstream artifact hash acquired.",
      "No assets downloaded into repository; tool-assisted paper/page inspection is distinct from incorporating or distributing them.",
      "No legal, patent, trademark, privacy, benchmark-training-data or model-provenance certification.",
      "All external code/data/model acquisition and copying stays blocked pending exact artifact review even where a permissive paper/software license exists.",
      "A017 final manifest is outside the base; coordinator must integrate exactly the reviewed hash before accepting combined coverage.",
      "Source rights may require expert review for a specific commercial distribution; no generic legal clearance provided."
    ],
    "technical_debt": [
      "Immutable upstream asset identities, notices and any future dataset/weight provenance remain pre-acquisition work."
    ],
    "next_tasks": [
      "A019 consume reviewed originals-first constraints and exact manifest hashes.",
      "A020 independently audit scope, source/license decisions and per-asset blocks; coordinator records acceptance and integration."
    ],
    "handoff_instructions": [
      "Integrate A017 manifest matching 94ce91d1a7b07e6f7b189fe2a0e0e4cf89bdd7e5d81ce603e81832c4c16ee48b.",
      "Run embedded verifier in combined tree; keep research-only maturity and zero acquisitions."
    ],
    "next_acceptance_criteria": [
      "Independent reviewer verifies all 28 source mappings, seven hashes, bounded allowed-use decisions and original alternatives.",
      "Any proposed new artifact or changed input manifest requires a new rights record/review before incorporation."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A019",
    "agent_id": "019",
    "title": "Research-to-implementation experiment plan",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A019.report",
    "report_sha256": "1cb9bb669c05b075ffb9b80f937644815c9eba716d06ed7cb072ffa2a8c33ee8",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      "research/implementation_spec.md provides named reconciled contract and reproducible verification program.",
      "configs/research/experiment_matrix.json binds accepted source/review hashes, seven manifest/28-source licensing and complete A021-A030 interfaces.",
      "Executed embedded verifier passed; exact report/runtime/render/scope verification performed before commit."
    ],
    "review": {
      "evidence": [
        "Read complete integrated specification, common sample/interfaces and individual experiment rows; padding change explicitly names Plain24-R/Res16x3-R and preserves counted parameters.",
        "Verified backwardUV/raw-versus-output jitter, previous-viewmeters, canonicalL=I/E, SDR-first/HDRdeferred, no silent clamping and exactblockmean agree with accepted source research.",
        "Independently reran all source/context/license hashes,10moduleinterfaces,6finite proposed/deferred experiment envelopes and parameter/MAC arithmetic.",
        "P0 uses injected test-only scalar model and prereqs021-029, owned by030; no circular Wave4 or self dependency. A022 bytes/dtype/shape signature clarified on root feedback.",
        "Strict30field schema/runtime/render parity and four-file scope pass; no execution allocation, cap increase, external acquisition or maturity claim introduced."
      ],
      "recorded_at": "2026-12-01T21:54:30.299761+00:00",
      "report_sha256": "1cb9bb669c05b075ffb9b80f937644815c9eba716d06ed7cb072ffa2a8c33ee8",
      "reviewed_at": "2026-12-01T21:54:30.187718+00:00",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "Research/configuration only: source binding manifest, one named sampling/model/color contract, explicit per-owner interfaces and six finite experiment rows.",
      "P0 known target remains consistent with exact block means; injected theta phase residual starts bilinear and yields nonzero gradient, with no future spatial model dependency.",
      "Each experiment includes hypothesis, controls, metrics, stopping criteria, acceptance and task/hardware/license prerequisites; budgets are independent unapproved ceilings."
    ],
    "tests_executed": [
      "Embedded A019 standard-library verifier: source/context/transition/license bindings, ten interfaces, six experiment requirements, budget and candidate arithmetic.",
      "Exact 30 report fields, orchestrator.validate_report, Draft202012Validator and renderer parity.",
      "Scoped Git change check against A019 registered scope."
    ],
    "test_results": [
      "PASS: source/context/license bindings, 10 interfaces, 6 finite deferred/proposed experiments, budgets and candidate arithmetic; no experiment executed.",
      "PASS: exact30 fields, runtime validator, Draft202012 formal schema, generated Markdown parity and declared scope.",
      "PASS: git diff --check; staged paths exactly match four registered A019 files."
    ],
    "failed_approaches": [
      "Oversized combined read lost readable output; replaced by targeted reads.",
      "Nonexistent guessed file paths corrected after rg errors."
    ],
    "limitations": [
      "All experimental stages unexecuted; no runtime, training, model checkpoint, quality, latency, GPU or HDR capability claim.",
      "Future S1/O1/A1 manifests and implemented models remain prerequisites; external assets all blocked.",
      "Actual independent acceptance of this author report and A020 research audit remain outside worker scope.",
      "Runtime interface designs require integration verification and may need explicitly versioned owner-coordinated revision.",
      "No paid API, GPU, download, install, state edit or push performed."
    ],
    "technical_debt": [
      "Implement and independently accept A021-A030 contracts when live resources permit.",
      "Freeze original S1/T1 generator manifests and untouched test splits before deferred experiments.",
      "Implement future spatial/temporal/HDR modules under their separate assignment scopes before any comparison."
    ],
    "next_tasks": [
      "A020 independently challenge matrix/hash/count/interface/color/motion/license consistency and preserve unimplemented maturity.",
      "Coordinator checks live resources and source-bound Wave2 transition/context before dispatch; leave pending if insufficient.",
      "A021-A030 implement only declared scopes, use explicit injection and original fixtures, then independently validate P0."
    ],
    "handoff_instructions": [
      "Use source hashes in matrix; source changes require a reviewed contract update.",
      "Do not import unimplemented sibling modules or require a Wave4 model for P0; inject test-only scalar phase model.",
      "Do not sum deferred ceilings, execute them automatically, reset campaign/clock, increase limits or authorize external assets/GPU/API.",
      "All source learning/graphics results remain unmeasured; report partial/incomplete runs and actual steps honestly."
    ],
    "next_acceptance_criteria": [
      "A020 accepts coherent priority contract and exact source/license bindings.",
      "All ten module owners receive exact signatures and schema; integrated clean-checkout P0 evidence includes true updates, resume equality, checkpoint integrity and lineage.",
      "Experiment dispatch requires accepted implementation, fixed manifests, separate resource reservation and remaining pinned time; no implied authorization."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  },
  {
    "id": "A020",
    "agent_id": "020",
    "title": "Research correctness and reproducibility audit",
    "state_status": "completed",
    "report_status": "completed",
    "report_source": "state.tasks.A020.report",
    "report_sha256": "23bc43efdd7ea93c31171526d86095f1f45dc4b18fca16833724ab4c7baa1636",
    "execution_kind": "independent_agent",
    "completion_evidence": [
      {
        "path": "research/review_findings.json",
        "sha256": "2ba5511386c2ee2f6959def061b6366e6c6c2ca203000cace1f0b00c842dfdce"
      },
      {
        "path": ".agents/reports/audits/wave_02_research.md",
        "sha256": "281cf71de64ee750b6ffb7a9e6376b7236298c9b24426e6c3d7805736bd56d95"
      }
    ],
    "review": {
      "evidence": [
        "Read full independent audit and cross-topic decisions, examined exact embedded246check program and independently reran successfully.",
        "Nine source-bound verifier results reproduce accepted research conventions; independent author adds canonical28reference hashes, no research blockers and explicit execution boundaries.",
        "Reviewed exact source scope, source/review/report hashes, prior-context binding and absence of implementation/quality claims; repository validator checks report schema/parity."
      ],
      "recorded_at": "2026-12-01T21:58:29.736544+00:00",
      "report_sha256": "23bc43efdd7ea93c31171526d86095f1f45dc4b18fca16833724ab4c7baa1636",
      "reviewer": "coordinator",
      "status": "approved",
      "tests_passed": true
    },
    "implementation_details": [
      "Only four audit/report files created; product source/state/config/policy unchanged.",
      "Structured decisions bind each topic, manifest/config, report pair and prior review by file SHA256; 28 reference records additionally canonical-hashed."
    ],
    "tests_executed": [
      {
        "exit_code": 0,
        "path": "research/spatial_sampling.md",
        "verifier_sha256": "90c2bb2d3b50659e814fef815eff3c8cb9c46679b161197ed4cfa74a306c549b"
      },
      {
        "exit_code": 0,
        "path": "research/cnn_residual.md",
        "verifier_sha256": "799ce12c0126d1689d3ebcddaae17b223b3de9b6c12768a8984f3b6b802f77b8"
      },
      {
        "exit_code": 0,
        "path": "research/subpixel_upsampling.md",
        "verifier_sha256": "ecc1e84cccf93f410f17cc0dc43f9217fd4c8d146c82dc0c70f2c7072fdc6edd"
      },
      {
        "exit_code": 0,
        "path": "research/attention.md",
        "verifier_sha256": "abc33ccc96af4679132a191b4d809822c6dd15b48e98d1483a074dc97845c5de"
      },
      {
        "exit_code": 0,
        "path": "research/temporal_reconstruction.md",
        "verifier_sha256": "785c0de114e14ea710df79c827ffed5dfc158bb31471b3a44f7d454f9ced1d40"
      },
      {
        "exit_code": 0,
        "path": "research/flow_antialiasing.md",
        "verifier_sha256": "501bb41c96bf5aae112ea6c3673da6c5225b2c65dc12740f9f5a447497679a9a"
      },
      {
        "exit_code": 0,
        "path": "research/hdr_depth.md",
        "verifier_sha256": "802756aa52cfd4ffda3752d2ef02f310cfea9d3c524ab95bac65b00632d7adcb"
      },
      {
        "exit_code": 0,
        "path": "research/license_review.md",
        "verifier_sha256": "5b01370f3f1fb4982ebd8833f37fc102d63f11cb1d9824a8fb89b1279f476826"
      },
      {
        "exit_code": 0,
        "path": "research/implementation_spec.md",
        "verifier_sha256": "b2ebfec911c456a3141df9915728a5195b57257fab3d7e83707a358b77fbb667"
      },
      {
        "independent_program_sha256": "e23b6bb3464e3ca834fcc36bab8c7e1f994721dba49a3d36af86cb7fb594d754"
      }
    ],
    "test_results": [
      "PASS: rational center/size/constant/impulse/crop/checkerboard checks and float alias/color checks\nBox Nyquist magnitudes: 0.7071067811865476 0.6532814824381883",
      "Plain24 2 13692 13608 55738368 3194880\nPlain24 4 21504 21384 87588864 5554176\nRes16x3 2 16108 15984 65470464 5029888\nRes16x3 4 21328 21168 86704128 7389184",
      "{\"device\": \"cpu\", \"index_values\": 240, \"one_hot_cases\": 240, \"scales\": {\"2\": {\"bicubic_step_max\": 1.10546875, \"bicubic_step_min\": -0.10546875, \"bilinear_step\": [0, 0, 0, 0.25, 0.75, 1, 1, 1], \"icnr_max_error\": 0.0, \"phase_gain_spread\": 3.0, \"shape\": [1, 2, 4, 6]}, \"4\": {\"bicubic_step_max\": 1.10986328125, \"bicubic_step_min\": -0.10986328125, \"bilinear_step\": [0, 0, 0, 0, 0, 0, 0.125, 0.375, 0.625, 0.875, 1, 1, 1, 1, 1, 1], \"icnr_max_error\": 0.0, \"phase_gain_spread\": 15.0, \"shape\": [1, 2, 8, 12]}}, \"status\": \"passed\", \"threads\": 1, \"torch\": \"2.15.0+cpu\", \"transpose_interior_values\": [1.0, 2.0, 4.0], \"zero_pad_corner\": 0.4444444477558136}",
      "PASS: 3 resolutions, independent MAC/head/padding forms and byte arithmetic\nPASS: padded memory, chunk bound, singleton/odd sizes and exact finite budgets",
      "PASS: 32 exact arithmetic assertions; no runtime or quality benchmark",
      "PASS: eight original scalar fixture groups; no image/flow/quality benchmark",
      "PASS: 61 original arithmetic assertions; research only",
      "PASS: 7 manifest hashes, 28 exact source records, 21 blocked categories, 2 blocked images, 22 dependency boundary pins, context/transition hashes, exact 30-field schema/runtime/Markdown parity",
      "PASS: source/context/license bindings, 10 interfaces, 6 finite deferred/proposed experiments, budgets and candidate arithmetic; no experiment executed",
      "PASS: 246 independent rational, candidate, raw/history jitter, depth/exposure, P0 and maturity checks; no training",
      "Nine prerequisite reports: exact 30 fields, formal schema, runtime validation and exact Markdown parity passed."
    ],
    "failed_approaches": [
      "Oversized combined document display; switched to bounded excerpts.",
      "Literal searches previous position and jitter cancellation; unmatched."
    ],
    "limitations": [
      "Approval is for the nine source-bound research deliverables, not the final Wave2 transition bundle, which does not yet exist in this base.",
      "All embedded examples are arithmetic or tiny CPU operator checks. No model training, benchmark, renderer, temporal runtime or GPU execution occurred.",
      "Primary-source reinspection is a targeted spot-check, not a new full-paper review of all 28 references. Abstract-only source limits in A014/A015/A016 remain binding.",
      "Upstream mutable links are not immutable artifact pins. No acquisition or reuse clearance is issued; external artifact categories remain blocked.",
      "Full foundation regression/native/hosted CI was not rerun; it is outside this research audit.",
      "Campaign resources, unknown external worker tokens/billing and hard stop remain unchanged. P0 cannot run until implementations, independent reviews, transition and resource reservation exist."
    ],
    "technical_debt": [
      "Future backend/float32/renderer conformance tests and artifact-specific immutable rights records remain required."
    ],
    "next_tasks": [
      "Coordinator independently accept A020 and preserve exact source hashes.",
      "Generate and independently review final full/concise/context bundle before dispatch.",
      "Keep later waves pending if hard-stop or live policy prevents completion."
    ],
    "handoff_instructions": [
      "Research approval is source-bound; re-review any source change.",
      "Do not count this report as training, capability promotion or Wave2 transition approval."
    ],
    "next_acceptance_criteria": [
      "Coordinator reruns audit findings and validates scoped four-file commit.",
      "Final transition separately binds full archive, concise context and A021-A030 context hashes under unchanged limits."
    ],
    "lessons_learned": [],
    "recommended_architectural_changes": []
  }
]
```

## Completed

```json
[
  "A011",
  "A012",
  "A013",
  "A014",
  "A015",
  "A016",
  "A017",
  "A018",
  "A019",
  "A020"
]
```

## Partially Completed

```json
[]
```

## Attempted Unsuccessfully

```json
[
  {
    "agent_id": "011",
    "items": [
      "Initially inspected generic W3C document-license page; followed the actual Color 4 permissive-license link before recording applicable Software and Document License."
    ]
  },
  {
    "agent_id": "012",
    "items": [
      "Direct CVF page/PDF fetches blocked with HTTP 403; no papers or figures were downloaded to the repository.",
      "Attempt to read scripts/validate_reports.py and scripts/check_scope.py found nonexistent paths; no files were changed by that attempt.",
      "Initial validation harness shared its namespace with the document arithmetic: TypeError unsupported operand types for / int and str. Shell continued to the separate report validator, so outer exit 0 was not treated as complete success; corrected harness exited 0 with all checks."
    ]
  },
  {
    "agent_id": "013",
    "items": [
      "Combined large read was display-truncated; replaced with complete bounded context read and focused relevant documents. No failed mathematical or CPU assertion occurred.",
      "Attempted to read scripts/check_scope.py; path does not exist. Located scripts/validate_scope.py with rg --files and used its permitted function for exact staged-scope validation; no product changes.",
      "Independent coordinator review caught a prose-only far-edge coordinate error: final two 2x positions were W-0.75,W-0.25, but formula gives W-1.25,W-0.75. Original authored report preserved in audits/A013-authored-report.json; corrected prose and explicit 2x/4x tail assertions added before acceptance. The original embedded fixtures passed because they did not assert this prose example."
    ]
  },
  {
    "agent_id": "014",
    "items": [
      "S1 full-text arXiv HTML retrieval returned DisabledError; S1 citation intentionally limited to the observed primary abstract/copyright notice.",
      "Secondary search mirror surfaced but was not relied upon; technical MDTA details checked in primary arXiv HTML.",
      "First combined validation harness executed the embedded verifier in shared globals; its reduction-ratio r=8 overwrote the harness Path r and produced TypeError after arithmetic passed. Corrected harness uses isolated exec globals and a repo variable. Product/research arithmetic unchanged; full corrected checks passed."
    ]
  },
  {
    "agent_id": "015",
    "items": [
      "Reading scripts/validate_scopes.py failed because the repository uses scripts/validate_scope.py.",
      "Initial inaccessible NVIDIA URL and transient GitHub 503 retained as retrieval failures; neither was used as evidence."
    ]
  },
  {
    "agent_id": "016",
    "items": [
      "Initial Horn-Schunck guessed PDF URL inaccessible; not cited as evidence.",
      "Initial older NVIDIA survey URL inaccessible; discovered accessible author lab landing page.",
      "Linked TAA full PDF timed out; source claims restricted to inspected abstract.",
      "Literal phrase search for occlusion mask returned no match; inspected UnFlow unsupervised-loss section directly."
    ]
  },
  {
    "agent_id": "017",
    "items": [
      "Initial oversized combined inspection returned truncated output; corrected with bounded independent reads rather than treating it as complete.",
      "https://openexr.com/en/latest/LICENSE.html inaccessible via web tool; replaced with upstream evidence.",
      "https://github.com/KhronosGroup/Vulkan-Guide/blob/main/LICENSE.adoc fetch disabled; no grant inferred."
    ]
  },
  {
    "agent_id": "018",
    "items": [
      "Initial combined context/output display truncated; repeated structured projections and hashes consumed the omitted sections.",
      "Initial attempt to read scripts/check_scope.py failed because the actual script is scripts/validate_scope.py; no product changes made.",
      "CVF SENet direct open returned HTTP 403; primary CVF search-indexed notice used with access limitation.",
      "AAAI article landing gave a short response; primary publisher PDF notice used.",
      "A017 manifest was absent on first inspection; final coverage must be refreshed before commit.",
      "Vulkan Guide LICENSE.adoc independently returned DisabledError; primary guide accessible, copying rights unresolved and blocked.",
      "First scope-validator invocation used numeric 018 and failed Unknown assignment: 018; corrected to the required A018 task ID, then passed all four scoped paths."
    ]
  },
  {
    "agent_id": "019",
    "items": [
      "Oversized combined read lost readable output; replaced by targeted reads.",
      "Nonexistent guessed file paths corrected after rg errors."
    ]
  },
  {
    "agent_id": "020",
    "items": [
      "Oversized combined document display; switched to bounded excerpts.",
      "Literal searches previous position and jitter cancellation; unmatched."
    ]
  }
]
```

## Current Architecture

```json
{
  "status": "snapshot",
  "source": "ARCHITECTURE.md",
  "content": "# Architecture\n\n## Scope and architectural decision\n\nRePixel has two separate concerns: an engineering control system and a future graphics reconstruction implementation. The currently inspected control system is real executable Python code. The graphics package is an initial namespace, and neural, temporal, and GPU subsystems remain future work. Architectural choices follow the [Linux-reference-first decision](.agents/intelligence/architectural_decisions/0001-linux-reference-first.md); the [ADR index](docs/adr/README.md) explains how to extend it.\n\nThis document describes the recovered core reviewed at `0de0b25` and the context/handoff source integrated at `d7b4db0`. A009 adds the local execution, pinned policy and derived-view integration described below; its author report and integration audit await independent acceptance. See [Project status](PROJECT_STATUS.md) for the current integration boundary.\n\n## Source and responsibility map\n\n| Source | Responsibility | Boundary |\n| --- | --- | --- |\n| [orchestrator.py](.agents/orchestration/orchestrator.py) | Campaign lifecycle, task claims, report ingestion, review promotion, status and audit | Manual lifecycle plus explicit bounded local-command dispatch; no external agent API |\n| [state_store.py](.agents/orchestration/state_store.py) | Canonical JSON snapshot, cooperative locking, validated atomic replacement | Local Linux storage; not a remote database or authorization service |\n| [scheduler.py](.agents/orchestration/scheduler.py) | Deterministic dependency, wave, capacity, and scope selection | Selection does not execute a task |\n| [dependency_graph.py](.agents/orchestration/dependency_graph.py) | Validate graph references and cycles | Does not establish that a prerequisite was scientifically sufficient |\n| [conflict_resolver.py](.agents/orchestration/conflict_resolver.py) | Conservative conflict checks over declared repository-relative scopes | Cannot prevent an untrusted process from writing elsewhere |\n| [dispatcher.py](.agents/orchestration/dispatcher.py) | Run an argument-vector command with explicit time and output limits | Local command helper, not an LLM worker provider or isolation sandbox |\n| [budget_manager.py](.agents/orchestration/budget_manager.py) | Reserve, settle, and inspect declared resource use | In-process utility plus a ledger in canonical state; no remote billing enforcement |\n| [execution_adapter.py](.agents/orchestration/execution_adapter.py) | Claim/reserve, foreground dispatch, cancellation, settlement and explicit orphan recovery | Own local process groups only; no provider, authentication or OS sandbox |\n| [state_views.py](.agents/orchestration/state_views.py) | Reproducible task, agent and wave exports with source revision/hash | Derived views only; no capability or maturity inference |\n| [context_builder.py](.agents/orchestration/context_builder.py) | Repository-confined, budgeted source snippets and prior-handoff context | Token counts are estimates; no execution or task completion |\n| [wave_manager.py](.agents/orchestration/wave_manager.py) | Build evidence summaries and block incomplete wave handoffs | Readiness does not promote tasks or authenticate reviewers |\n| [report_assignment.py](scripts/report_assignment.py) | Validate required report fields and render Markdown | Structural report validation is not independent acceptance |\n| [src/repixel](src/repixel/__init__.py) | Reusable graphics-package namespace and version | No implemented neural reconstruction API at this baseline |\n| [pyproject.toml](pyproject.toml) | Python package metadata and optional dependency groups | Declaring an optional dependency does not implement its feature |\n\nThe registry defines planned scopes. The shared resource policy is normalized and pinned in canonical state; the local adapter enforces its allocation and command bounds. External/manual execution remains outside local metering. The improvement modules, native CPU buffer contract and CI definitions are integrated source; inspect their actual reports and independent acceptance for verified behavior. Directory names and planned scopes alone do not establish availability.\n\n## Persistent campaign state\n\n`project_state.json` is the authoritative campaign snapshot. It contains the campaign identity and status, the task mapping, ordered events, report snapshots, reviews, and monotonically increasing revision. The registry supplies initial planned assignments. Initialization refuses to overwrite an existing campaign and rejects a registry that pretends to contain prior executions. Historical executions enter through explicitly imported reports.\n\n`StateStore` coordinates cooperating readers and writers with a separate Linux advisory lock. A transaction modifies a private copy, validates it, serializes strict JSON, writes a temporary file, flushes it, and replaces the snapshot. The implementation also flushes the containing directory. Duplicate JSON keys, nonfinite numbers, oversized input, and direct symbolic links for the authoritative state are rejected. See the implementation and [state tests](.agents/tests/test_state_cli.py) for the tested boundary; these checks do not make arbitrary filesystem access safe against a hostile owner of the directory.\n\nA derived task list, capability matrix, dashboard, or report must identify its source revision. Such views must never become competing editable sources of campaign truth. The coordinator owns shared state integration; workers commit their own code and reports.\n\n## Allocation, execution, report, acceptance\n\nThese are distinct events:\n\n1. **Registration:** a planned task exists in the registry.\n2. **Allocation:** `next --claim` records an attempt and reserves its declared scope. No worker has necessarily started.\n3. **Execution:** `start --task-id ... --execution-kind ...` records an external-worker attestation without creating that worker. Alternatively, `run-local` reserves resources and executes one actual local argv command. Local process evidence is recorded independently of engineering-agent execution kind.\n4. **Report ingestion:** `record-report` stores a report snapshot and its digest. A completed author report becomes `awaiting_review`.\n5. **Acceptance:** a distinct reviewer supplies an approved review with evidence. The CLI validates the report and review, checks dependencies and prior waves, and then promotes the task.\n\nAn imported report preserves unknown allocation or start times as unknown. An approved task is immutable in the current CLI; follow-up changes require a new assignment. Rejected, partial, or blocked work retains its evidence and must be handled explicitly.\n\nThe scheduler treats running and awaiting-review tasks as active when checking capacity and conflicts. This prevents overlapping work from proceeding simply because an author finished editing. Prior-wave tasks must be accepted before later-wave scheduling. The CLI performs stronger report validation at promotion than the scheduler's structural review checks alone.\n\n## Control and resource boundaries\n\nThe CLI pins a validated resource policy in the canonical snapshot at initialization. Legacy campaigns adopt it on their first mutation and explicitly identify historical/external usage as unmeasured. Overrides can only reduce the stored concurrency, retry, timeout and output caps. A supplied alternate policy must match; no CLI reset or automatic policy expansion exists. Attempts include the initial execution and are counted from canonical task history. Distinct task allocation is capped as well.\n\n`PersistentBudget` operates inside `StateStore.transaction`. The same locked snapshot holds reservations, settlement receipts, charges, task attempts and events, eliminating independent budget/state files. The local compute metric sums elapsed owned-command time, including cleanup. Individual preserved charges are summed with Decimal to avoid cumulative JSON-float rounding errors. Campaign wall time survives process restart and includes paused time; same-boot monotonic time guards wall-clock rollback. Changing the host clock across reboots is outside a tamper-resistant accounting guarantee.\n\n`run-local` records a reservation before spawning. Its argv uses `shell=False`; timeout and bounded combined-output retention are enforced by the dispatcher. Each reservation includes a random run identity, a held advisory lease, and Linux boot/PID/start-time ownership observations. A successful command leaves the engineering assignment unaccepted. Real reports and distinct reviews are still required. Failed, timed-out and interrupted outcomes keep their exit, output, timestamps and attempt history. Observed local process counts never become independent-agent counts automatically.\n\n`pause` and `terminate` persist stop requests that the owning foreground runner polls, even if the campaign is immediately resumed. The owner performs bounded SIGTERM/SIGKILL cleanup of its own process group. The leader remains unreaped until group cleanup so PID reuse cannot redirect cleanup to an unrelated group. Control commands record the request and do not wait for the child to finish. SIGINT/SIGTERM are also recorded cancellations; SIGKILL cannot be intercepted. Externally managed workers, escaped descendants, blocked kernel operations and trusted host/filesystem administration remain outside this control boundary.\n\nCrash leftovers retain their reservations. `recover-local` requires a free lease, no matching live runner or direct child, and an explicit assertion that descendants have stopped. It never kills by saved PID. Recovery charges at least the reserved amount and elapsed time until confirmation, preserves partial logs when available, and records unknown completion fields as unknown. Normal and conservative settlements record overruns before freezing future allocation. API/GPU budgets default to zero and no provider adapter is present; arbitrary trusted commands are not network/GPU-isolated and external billing is not measured or enforced. The old `BudgetManager` remains a supported in-process utility.\n\nThe three exported state views derive from one canonical revision and hash. Their self-contained schemas live in `state_views.VIEW_SCHEMAS`; deterministic output contains no generated timestamp or invented capabilities. Atomic replacement applies to each file, so matching source metadata is the bundle consistency check. The coordinator maintains capability assessments separately. See [Development](DEVELOPMENT.md) for exact commands and cancellation/recovery semantics, and [A009 integration evidence](.agents/reports/audits/foundation_integration.md) for observed verification and remaining limits.\n\n## Bounded context and wave handoffs\n\nThe recovered context integration exposes `build_context(root, task, files=None, ...)`. It confines source reads to repository files, records source hashes and truncation, and bounds serialized context size. Its token estimate is the ceiling of compact JSON UTF-8 bytes divided by four; this is not provider token billing. Directory/glob scopes are not expanded automatically. A later-wave task requires the immediately preceding complete handoff to fit in full; it is not silently truncated.\n\nThe wave module exposes `build_handoff`, `write_handoff`, and `require_wave_complete`. It prefers preserved report snapshots from canonical state, carries forward limitations and debt, and reports blockers for missing or unresolved acceptance evidence. Written artifacts use `.agents/reports/handoffs/wave_NN.json` and `.md`. A ready-for-review handoff is an evidence package, not an automatic state transition or proof of independent review. These helpers have no standalone campaign-execution CLI; the coordinator or reviewed integration calls them explicitly.\n\n## Graphics boundaries and implemented native contract\n\nReusable reference implementations belong under `src/repixel`, with thin recipes or examples in domain directories when concrete code justifies them. NumPy/Pillow are package dependencies; PyTorch, ONNX, and ONNX Runtime are optional groups. No package dependency establishes training, export, or inference capability by itself.\n\nThe foundation native work defines a C-compatible buffer contract with a C++17 implementation. The integrated implementation validates interleaved uint8/float32 image-buffer descriptions and reports capability flags. Its CMake target is `repixel_runtime`, with exported target `RePixel::runtime`. This is CPU buffer validation, not a neural runtime. Do not infer GPU execution from the target name. Native compilation and capability evidence must come from the native/coordinator verification records; A009 did not rerun that unchanged build.\n\nFuture reconstruction needs explicit input contracts for image layout, color domain, motion-vector direction and units, jitter, depth convention, exposure, history lifetime, and synchronization. Each contract must precede code that depends on it. Spatial quality, temporal stability, runtime correctness, latency, and hardware compatibility are separate acceptance claims.\n\n## Trust and review\n\nReports and reviewer identities are human or tool attestations; they are not cryptographically authenticated identities. A digest binds a stored review to a report snapshot, not to the truth of its measurements. `audit` validates stored state and evidence structure; it does not rerun tests or inspect an uncommitted working tree.\n\nPolicy improvement may propose versioned changes supported by observed failures. Activation still requires independent review, tests, and a preserved prior policy. No code commit should start another agent campaign, enlarge a budget, or weaken a quality gate automatically. See [Contributing](CONTRIBUTING.md) for the acceptance procedure and [Technical debt](TECHNICAL_DEBT.md) for integration work.\n",
  "truncated": false,
  "included_sha256": "eaf412ef2746a8b580154559d0808c8458d10c74656cd0179fe6d84fbb2e9fe2"
}
```

## Repository Structure

```json
[
  ".agents/",
  ".git/",
  ".github/",
  ".gitignore",
  ".pytest_cache/",
  ".ruff_cache/",
  ".venv/",
  "AGENTS.md",
  "ARCHITECTURE.md",
  "BENCHMARKS.md",
  "CHANGELOG.md",
  "CMakeLists.txt",
  "CONTRIBUTING.md",
  "DEVELOPMENT.md",
  "HANDOFF.md",
  "KNOWN_ISSUES.md",
  "LESSONS_LEARNED.md",
  "LICENSE",
  "NEXT_WAVE.md",
  "PROJECT_STATUS.md",
  "README.md",
  "RESEARCH.md",
  "ROADMAP.md",
  "SECURITY.md",
  "TECHNICAL_DEBT.md",
  "TRAINING.md",
  "build/",
  "configs/",
  "docs/",
  "pyproject.toml",
  "requirements/",
  "research/",
  "runtime/",
  "scripts/",
  "sdk/",
  "src/",
  "tests/",
  "third_party/"
]
```

## Repository Structure Truncated

False

## Build And Test Status

```json
[
  {
    "agent_id": "011",
    "tests_executed": [
      "Executed original rational and floating arithmetic verifier embedded in research/spatial_sampling.md.",
      "Executed strict report.schema.json validation, runtime validate_report, Markdown renderer identity, 30-field/evidence type checks and reference metadata presence checks."
    ],
    "test_results": [
      "Arithmetic verifier passed: centers/dimensions/inversion and constant fields for 8 (width,scale) combinations; four impulse arrays, 2D peak products, both crop/checkerboard/HR-impulse degradations, seven alias-equality points and sRGB numeric/round-trip cases.",
      "Measured arithmetic values: box response at LR Nyquist 0.7071067811865476 for 2x and 0.6532814824381883 for 4x. These are scalar formula calculations, not benchmarks.",
      "Strict JSON schema, runtime report validator, exactly 30 fields, evidence list types, Markdown renderer identity and all three reference metadata records passed; git diff --check passed."
    ]
  },
  {
    "agent_id": "012",
    "tests_executed": [
      "A012 context and approved transition hash binding check.",
      "Four parameter/MAC configurations independently checked against layer sums and closed forms; 3 shape cases per configuration; named forward tensor ledger arithmetic.",
      "Strict report.schema.json validation, exact 30-field set, list-form commands/tests/results/evidence, Markdown renderer parity and declared four-file registered scope.",
      "Extracted Markdown verification code executed in an isolated namespace; all assertions passed.",
      "Current scripts/validate_repository.py reports check; git diff --check."
    ],
    "test_results": [
      {
        "name": "context_transition_binding",
        "passed": true
      },
      {
        "name": "architecture_integer_arithmetic",
        "passed": true,
        "rows": [
          {
            "macs_64x64": 55738368,
            "macs_per_lr_pixel": 13608,
            "model": "Plain24",
            "named_forward_activation_bytes_64x64": 3194880,
            "parameters": 13692,
            "scale": 2
          },
          {
            "macs_64x64": 87588864,
            "macs_per_lr_pixel": 21384,
            "model": "Plain24",
            "named_forward_activation_bytes_64x64": 5554176,
            "parameters": 21504,
            "scale": 4
          },
          {
            "macs_64x64": 65470464,
            "macs_per_lr_pixel": 15984,
            "model": "Res16x3",
            "named_forward_activation_bytes_64x64": 5029888,
            "parameters": 16108,
            "scale": 2
          },
          {
            "macs_64x64": 86704128,
            "macs_per_lr_pixel": 21168,
            "model": "Res16x3",
            "named_forward_activation_bytes_64x64": 7389184,
            "parameters": 21328,
            "scale": 4
          }
        ]
      },
      {
        "field_count": 30,
        "name": "strict_schema_and_report_contract",
        "passed": true
      },
      {
        "name": "report_renderer_parity",
        "passed": true
      },
      {
        "name": "declared_registered_scope",
        "passed": true,
        "paths": [
          "research/cnn_residual.md",
          "research/references/cnn_residual.json",
          ".agents/reports/agents/012.json",
          ".agents/reports/agents/012.md"
        ]
      },
      {
        "count": 4,
        "name": "reference_records",
        "passed": true
      },
      {
        "errors": [],
        "name": "repository_report_validator",
        "passed": true
      },
      {
        "name": "git_diff_check",
        "passed": true
      }
    ]
  },
  {
    "agent_id": "013",
    "tests_executed": [
      "/workspace/scratch/6f1f22639403/Repixel/.venv/bin/python -B - <<'PY'\nfrom pathlib import Path\ntext=Path('research/subpixel_upsampling.md').read_text()\ncode=text.split('```python\\n',1)[1].split('```',1)[0]\nexec(compile(code,'research/subpixel_upsampling.md:fixture','exec'))\nPY",
      "Read-only arithmetic/source-binding/reference/schema assertions in report-generation heredoc",
      "python -B scripts/validate_repository.py reports",
      "git diff --cached --check",
      "python -B heredoc: check exact staged four-file scope against A013 registry scope",
      "Coordinator independently reran original 240-index/240-one-hot CPU fixture, then corrected fixture including exact tail coordinates for widths 1,3,8 at 2x/4x; strict schema and renderer parity checked."
    ],
    "test_results": [
      {
        "exit_code": 0,
        "measurement_kind": "correctness fixtures only; not latency, training or quality benchmark",
        "name": "Tiny CPU operator fixtures",
        "results": {
          "device": "cpu",
          "index_values": 240,
          "one_hot_cases": 240,
          "scales": {
            "2": {
              "bicubic_step_max": 1.10546875,
              "bicubic_step_min": -0.10546875,
              "bilinear_step": [
                0,
                0,
                0,
                0.25,
                0.75,
                1,
                1,
                1
              ],
              "icnr_max_error": 0.0,
              "phase_gain_spread": 3.0,
              "shape": [
                1,
                2,
                4,
                6
              ]
            },
            "4": {
              "bicubic_step_max": 1.10986328125,
              "bicubic_step_min": -0.10986328125,
              "bilinear_step": [
                0,
                0,
                0,
                0,
                0,
                0,
                0.125,
                0.375,
                0.625,
                0.875,
                1,
                1,
                1,
                1,
                1,
                1
              ],
              "icnr_max_error": 0.0,
              "phase_gain_spread": 15.0,
              "shape": [
                1,
                2,
                8,
                12
              ]
            }
          },
          "status": "passed",
          "threads": 1,
          "torch": "2.15.0+cpu",
          "transpose_interior_values": [
            1.0,
            2.0,
            4.0
          ],
          "zero_pad_corner": 0.4444444477558136
        }
      },
      {
        "exit_code": 0,
        "name": "Head parameter/MAC and named tensor-byte arithmetic",
        "result": "2x/4x numerical table entries recomputed; one MAC per multiply-accumulate; allocation sizes exclude other live tensors"
      },
      {
        "concise_handoff_sha256": "6b1d127965d129f906862eb4d0fa588c8487106b06ee826ad3fb4a75e6fcfc23",
        "context_sha256": "1447372382788734b421177ac058902bca6df1678c5d5ccbc5ae035d9864dd8c",
        "exit_code": 0,
        "name": "Approved source binding",
        "result": "Approved transition, context bytes and complete prior handoff content match"
      },
      {
        "exit_code": 0,
        "name": "Reference register traceability",
        "result": "Every source URL is linked in note and carries retrieval and incorporation/license limits",
        "sources": 6
      },
      {
        "exit_code": 0,
        "fields": 30,
        "name": "Strict JSON report schema and required fields",
        "result": "Draft202012Validator passed"
      },
      {
        "exit_code": 0,
        "name": "Rendered report pair repository gate",
        "result": {
          "errors": [],
          "passed": true
        }
      },
      {
        "changed_files": [
          ".agents/reports/agents/013.json",
          ".agents/reports/agents/013.md",
          "research/references/subpixel_upsampling.json",
          "research/subpixel_upsampling.md"
        ],
        "exit_code": 0,
        "name": "Staged whitespace and exact four-file scope",
        "scope_violations": []
      },
      "Coordinator checks passed: original operator fixture, corrected half-pixel tail coordinates, strict JSON schema and report rendering. Primary ICNR section 2 and official PixelShuffle/Conv2d sources opened."
    ]
  },
  {
    "agent_id": "014",
    "tests_executed": [
      "Embedded A014 standard-library arithmetic verifier (3 resolutions; literal expected MAC and bytes; equivalent head/window formulas; FP32 factor; singleton/odd padding; 256-window score cap; finite budget arithmetic).",
      "SHA256 context and complete concise-handoff equality plus approved transition binding.",
      "Strict report.schema.json validation, orchestration runtime validate_report and scripts/report_assignment render parity.",
      "Reference metadata completeness and exact scoped changed-path inspection; git diff --check."
    ],
    "test_results": [
      {
        "detail": "Both PASS lines: 3 resolutions and independent counts; padded/chunk memory, odd/singleton sizes, finite budgets.",
        "exit_code": 0,
        "name": "embedded_arithmetic",
        "status": "passed"
      },
      {
        "detail": "Concise and context hashes exactly match approved transition; embedded concise content equals all 22122 file bytes.",
        "exit_code": 0,
        "name": "handoff_context_binding",
        "status": "passed"
      },
      {
        "detail": "Draft202012Validator, runtime validate_report, exactly 30 fields, renderer byte parity, primary source metadata and exact four-path scope passed.",
        "exit_code": 0,
        "name": "strict_schema_runtime_parity_scope",
        "status": "passed"
      },
      {
        "detail": "Corrected isolated harness passed Draft202012Validator, runtime validate_report, exactly 30 fields, renderer byte parity, primary source metadata, four-column mechanism table, both-scale 36-cell profiling and exact four-path scope.",
        "exit_code": 0,
        "name": "strict_schema_runtime_parity_scope",
        "status": "passed"
      }
    ]
  },
  {
    "agent_id": "015",
    "tests_executed": [
      "Exact SHA256/context-content/transition-binding assertions.",
      "Embedded rational arithmetic verifier: sign, jitter, dimensions, NDC conversion, half-pixel compatibility, borders, depth thresholds, exposure and accumulation.",
      "Strict Draft202012 report schema plus repository runtime validator, exact 30-field count and Markdown renderer parity.",
      "Exact four-file working scope compared with A015 registry; reference structure and git diff --check."
    ],
    "test_results": [
      {
        "context_sha256": "53f9d806b618fa121f890f7d2b81d2176f3fd9357a2369334dc23c0ed4761194",
        "exit_code": 0,
        "handoff_sha256": "6b1d127965d129f906862eb4d0fa588c8487106b06ee826ad3fb4a75e6fcfc23",
        "name": "Context binding",
        "status": "passed"
      },
      {
        "assertions": 32,
        "exit_code": 0,
        "name": "Exact arithmetic",
        "result": "PASS: 32 exact arithmetic assertions; no runtime or quality benchmark",
        "status": "passed"
      },
      {
        "checks": [
          "Strict Draft202012 schema",
          "Runtime validate_report",
          "30 fields",
          "Exact Markdown parity",
          "Exact four-file working scope",
          "Three-source reference structure",
          "git diff --check"
        ],
        "exit_code": 0,
        "name": "Report and scope validation",
        "status": "passed"
      },
      {
        "exit_code": 0,
        "name": "Embedded verifier integrity",
        "sha256": "785c0de114e14ea710df79c827ffed5dfc158bb31471b3a44f7d454f9ced1d40",
        "status": "passed"
      }
    ]
  },
  {
    "agent_id": "016",
    "tests_executed": [
      "Extract and execute the A016-VERIFIER-BEGIN/END Python fence from research/flow_antialiasing.md.",
      "Strict report schema, exact30 fields, orchestrator runtime report validator, Markdown renderer parity and registered scope inspection."
    ],
    "test_results": [
      "Original scalar fixture verifier passed: translation/bounds, static jitter, dynamic dimensions, disocclusion ownership, exposure, alias phases, ghost decay and ambiguity counterexample.",
      "Final schema/runtime/parity/scope checks recorded after actual execution; independent acceptance remains coordinator-owned."
    ]
  },
  {
    "agent_id": "017",
    "tests_executed": [
      "Approved transition/context/handoff SHA256 binding assertions.",
      "Embedded arithmetic verifier: endpoints/interior, finite/reversed/infinite/orthographic depth, invalid numeric metadata, viewport reversal, unit/frame distinction, signed/highlight HDR, exposure invariance and invalid/overflow normalization.",
      "Strict Draft202012 report.schema validation and repository runtime validate_report.",
      "Exactly 30 authoritative fields and exact Markdown renderer parity.",
      "Six-source manifest required metadata; precommit four-file registered-scope equality; git diff --check."
    ],
    "test_results": [
      {
        "exit_code": 0,
        "name": "Context and handoff bindings",
        "status": "passed"
      },
      {
        "assertions": 61,
        "exit_code": 0,
        "name": "Original arithmetic verifier",
        "sha256": "802756aa52cfd4ffda3752d2ef02f310cfea9d3c524ab95bac65b00632d7adcb",
        "status": "passed"
      },
      {
        "exit_code": 0,
        "name": "Report schema/runtime/30-fields/Markdown parity",
        "status": "passed"
      },
      {
        "exit_code": 0,
        "name": "Source metadata and precommit four-file scope/diff check",
        "status": "passed"
      }
    ]
  },
  {
    "agent_id": "018",
    "tests_executed": [
      "Embedded A018 verifier extracted to /tmp/a018_verify.py: exact source/hash coverage, per-asset decisions, context binding, exact 30 fields, runtime validation, Draft202012 schema and Markdown parity.",
      "git diff --check and registered commit scope verification."
    ],
    "test_results": [
      "PASS: seven manifest hashes and 28 exact source records; 21 blocked external categories and two named blocked images; 22-pin dependency boundary; context and approved handoff hashes.",
      "PASS: exact 30 report fields, formal schema, runtime validator and generated Markdown parity.",
      "PASS: whitespace and four-file scope checks; exact commit SHA provided separately to coordinator."
    ]
  },
  {
    "agent_id": "019",
    "tests_executed": [
      "Embedded A019 standard-library verifier: source/context/transition/license bindings, ten interfaces, six experiment requirements, budget and candidate arithmetic.",
      "Exact 30 report fields, orchestrator.validate_report, Draft202012Validator and renderer parity.",
      "Scoped Git change check against A019 registered scope."
    ],
    "test_results": [
      "PASS: source/context/license bindings, 10 interfaces, 6 finite deferred/proposed experiments, budgets and candidate arithmetic; no experiment executed.",
      "PASS: exact30 fields, runtime validator, Draft202012 formal schema, generated Markdown parity and declared scope.",
      "PASS: git diff --check; staged paths exactly match four registered A019 files."
    ]
  },
  {
    "agent_id": "020",
    "tests_executed": [
      {
        "exit_code": 0,
        "path": "research/spatial_sampling.md",
        "verifier_sha256": "90c2bb2d3b50659e814fef815eff3c8cb9c46679b161197ed4cfa74a306c549b"
      },
      {
        "exit_code": 0,
        "path": "research/cnn_residual.md",
        "verifier_sha256": "799ce12c0126d1689d3ebcddaae17b223b3de9b6c12768a8984f3b6b802f77b8"
      },
      {
        "exit_code": 0,
        "path": "research/subpixel_upsampling.md",
        "verifier_sha256": "ecc1e84cccf93f410f17cc0dc43f9217fd4c8d146c82dc0c70f2c7072fdc6edd"
      },
      {
        "exit_code": 0,
        "path": "research/attention.md",
        "verifier_sha256": "abc33ccc96af4679132a191b4d809822c6dd15b48e98d1483a074dc97845c5de"
      },
      {
        "exit_code": 0,
        "path": "research/temporal_reconstruction.md",
        "verifier_sha256": "785c0de114e14ea710df79c827ffed5dfc158bb31471b3a44f7d454f9ced1d40"
      },
      {
        "exit_code": 0,
        "path": "research/flow_antialiasing.md",
        "verifier_sha256": "501bb41c96bf5aae112ea6c3673da6c5225b2c65dc12740f9f5a447497679a9a"
      },
      {
        "exit_code": 0,
        "path": "research/hdr_depth.md",
        "verifier_sha256": "802756aa52cfd4ffda3752d2ef02f310cfea9d3c524ab95bac65b00632d7adcb"
      },
      {
        "exit_code": 0,
        "path": "research/license_review.md",
        "verifier_sha256": "5b01370f3f1fb4982ebd8833f37fc102d63f11cb1d9824a8fb89b1279f476826"
      },
      {
        "exit_code": 0,
        "path": "research/implementation_spec.md",
        "verifier_sha256": "b2ebfec911c456a3141df9915728a5195b57257fab3d7e83707a358b77fbb667"
      },
      {
        "independent_program_sha256": "e23b6bb3464e3ca834fcc36bab8c7e1f994721dba49a3d36af86cb7fb594d754"
      }
    ],
    "test_results": [
      "PASS: rational center/size/constant/impulse/crop/checkerboard checks and float alias/color checks\nBox Nyquist magnitudes: 0.7071067811865476 0.6532814824381883",
      "Plain24 2 13692 13608 55738368 3194880\nPlain24 4 21504 21384 87588864 5554176\nRes16x3 2 16108 15984 65470464 5029888\nRes16x3 4 21328 21168 86704128 7389184",
      "{\"device\": \"cpu\", \"index_values\": 240, \"one_hot_cases\": 240, \"scales\": {\"2\": {\"bicubic_step_max\": 1.10546875, \"bicubic_step_min\": -0.10546875, \"bilinear_step\": [0, 0, 0, 0.25, 0.75, 1, 1, 1], \"icnr_max_error\": 0.0, \"phase_gain_spread\": 3.0, \"shape\": [1, 2, 4, 6]}, \"4\": {\"bicubic_step_max\": 1.10986328125, \"bicubic_step_min\": -0.10986328125, \"bilinear_step\": [0, 0, 0, 0, 0, 0, 0.125, 0.375, 0.625, 0.875, 1, 1, 1, 1, 1, 1], \"icnr_max_error\": 0.0, \"phase_gain_spread\": 15.0, \"shape\": [1, 2, 8, 12]}}, \"status\": \"passed\", \"threads\": 1, \"torch\": \"2.15.0+cpu\", \"transpose_interior_values\": [1.0, 2.0, 4.0], \"zero_pad_corner\": 0.4444444477558136}",
      "PASS: 3 resolutions, independent MAC/head/padding forms and byte arithmetic\nPASS: padded memory, chunk bound, singleton/odd sizes and exact finite budgets",
      "PASS: 32 exact arithmetic assertions; no runtime or quality benchmark",
      "PASS: eight original scalar fixture groups; no image/flow/quality benchmark",
      "PASS: 61 original arithmetic assertions; research only",
      "PASS: 7 manifest hashes, 28 exact source records, 21 blocked categories, 2 blocked images, 22 dependency boundary pins, context/transition hashes, exact 30-field schema/runtime/Markdown parity",
      "PASS: source/context/license bindings, 10 interfaces, 6 finite deferred/proposed experiments, budgets and candidate arithmetic; no experiment executed",
      "PASS: 246 independent rational, candidate, raw/history jitter, depth/exposure, P0 and maturity checks; no training",
      "Nine prerequisite reports: exact 30 fields, formal schema, runtime validation and exact Markdown parity passed."
    ]
  }
]
```

## Project Maturity

```json
{
  "schema_version": 1,
  "assessed_at": "2026-12-01T21:01:23.046707+00:00",
  "assessment_author": "coordinator",
  "independent_wave_acceptance": "A010 initial audit and actual bounded transition review approved; see .agents/reports/waves/01_audit.json.",
  "implementation_source": "3ee64a2217e9b446408ab0a54d4e91869abae6c7",
  "scale": {
    "0": "not implemented",
    "1": "researched",
    "2": "experimental",
    "3": "functional prototype",
    "4": "tested prototype",
    "5": "pre-alpha",
    "6": "alpha",
    "7": "beta",
    "8": "release candidate",
    "9": "production"
  },
  "assessment_rule": "Ratings apply only to the stated narrow subsystem and evidence; no overall production or neural-quality claim.",
  "subsystems": [
    {
      "id": "campaign_state_and_reviews",
      "level": 4,
      "maturity": "Tested prototype",
      "scope": "Atomic bounded state, locked transitions, preserved attempts, report hashes and independent acceptance.",
      "evidence": [
        ".agents/reports/agents/001.json",
        ".agents/reports/agents/005.json"
      ],
      "limitations": [
        "Reviewer identities and report truth remain attestations."
      ]
    },
    {
      "id": "dependency_and_scope_scheduling",
      "level": 4,
      "maturity": "Tested prototype",
      "scope": "Validated DAG, prior-wave and accepted-prerequisite gating, deterministic conservative scope conflicts.",
      "evidence": [
        ".agents/reports/agents/002.json",
        ".agents/reports/agents/005.json"
      ],
      "limitations": [
        "File scopes coordinate trusted workers; they are not OS access controls."
      ]
    },
    {
      "id": "bounded_context_and_handoffs",
      "level": 4,
      "maturity": "Tested prototype",
      "scope": "Confined bounded snippets and comprehensive evidence handoff generation.",
      "evidence": [
        ".agents/reports/agents/003.json",
        ".agents/reports/audits/coordinator-foundation-integration.md",
        ".agents/reports/waves/01_audit.json"
      ],
      "limitations": [
        "Context tokens are estimates; exact reviewed archives and contexts must stay bound to their recorded hashes."
      ]
    },
    {
      "id": "owned_local_execution",
      "level": 4,
      "maturity": "Tested prototype",
      "scope": "Pinned policy, durable reservations/settlement, bounded argv execution, cancellation and conservative explicit recovery.",
      "evidence": [
        ".agents/reports/agents/009.json",
        ".agents/reports/audits/coordinator-foundation-verification.json",
        ".agents/reports/audits/wave_01_independent.md"
      ],
      "limitations": [
        "External/manual usage and billing are unmeasured; no GPU/network isolation.",
        "Detached descendants and hard real-time shutdown are not guaranteed."
      ]
    },
    {
      "id": "workflow_improvement_proposals",
      "level": 4,
      "maturity": "Tested prototype",
      "scope": "Source-bound proposals, rollback records, protected gates and idempotent history.",
      "evidence": [
        ".agents/reports/agents/004.json"
      ],
      "limitations": [
        "No automatic activation, provider dispatch or model-weight modification."
      ]
    },
    {
      "id": "linux_ci",
      "level": 4,
      "maturity": "Tested prototype",
      "scope": "Ubuntu 24.04 Python/native checks with bounded manual audit/release workflows.",
      "evidence": [
        ".github/workflows/python.yml",
        ".github/workflows/native.yml",
        ".agents/reports/audits/hosted-ci-checkpoints.json"
      ],
      "limitations": [
        "Exact hosted job conclusions are source-bound; optional neural/shader checks were skipped because their source is absent."
      ]
    },
    {
      "id": "native_cpu_buffer_sdk",
      "level": 4,
      "maturity": "Tested prototype",
      "scope": "C/C++17 layout/capacity validation and capability flags; 41 native checks and C ABI smoke.",
      "evidence": [
        ".agents/reports/agents/006.json",
        ".agents/reports/agents/008.json"
      ],
      "limitations": [
        "Does not access image pixels or perform inference."
      ]
    },
    {
      "id": "dataset_pipeline",
      "level": 0,
      "maturity": "Not implemented",
      "scope": "No acquired dataset or implemented data loader.",
      "evidence": [],
      "limitations": [
        "Licensing/manifest/loader work is planned for Wave 3."
      ]
    },
    {
      "id": "training_pipeline",
      "level": 0,
      "maturity": "Not implemented",
      "scope": "CPU PyTorch tensor smoke establishes environment only.",
      "evidence": [
        ".agents/reports/benchmarks/environment-current-cpu.json"
      ],
      "limitations": [
        "No optimizer training or checkpoint has run in this repository."
      ]
    },
    {
      "id": "spatial_neural_reconstruction",
      "level": 0,
      "maturity": "Not implemented",
      "scope": "No model implementation or trained image-quality result.",
      "evidence": [],
      "limitations": [
        "Research, baselines and experiments are pending."
      ]
    },
    {
      "id": "temporal_reconstruction",
      "level": 0,
      "maturity": "Not implemented",
      "scope": "No accumulation, motion reprojection or temporal model.",
      "evidence": [],
      "limitations": [
        "No sequence-quality or stability evidence."
      ]
    },
    {
      "id": "gpu_and_vulkan_inference",
      "level": 0,
      "maturity": "Not implemented",
      "scope": "No Vulkan/neural runtime or exposed GPU device.",
      "evidence": [],
      "limitations": [
        "No hardware inference, VRAM or vendor compatibility measurement."
      ]
    },
    {
      "id": "renderer_and_engine_integration",
      "level": 0,
      "maturity": "Not implemented",
      "scope": "No renderer, interactive comparison or engine integration.",
      "evidence": [],
      "limitations": [
        "Native buffer validation does not establish graphics integration."
      ]
    },
    {
      "id": "unattended_external_agent_service",
      "level": 0,
      "maturity": "Not implemented",
      "scope": "No configured external LLM/provider execution service.",
      "evidence": [],
      "limitations": [
        "Current independent workers are launched through this session by the coordinator; the repository cannot authenticate or meter those workers."
      ]
    }
  ],
  "assessment_evidence": [
    ".agents/reports/audits/wave_01_independent.md",
    ".agents/reports/audits/hosted-ci-checkpoints.json"
  ]
}
```

## New Engineering Requirements

```json
[
  {
    "agent_id": "011",
    "items": [
      "A018 review reference allowed-use restrictions.",
      "A019 reconcile 2x/4x convention with all accepted research; A020 independently challenge derivations.",
      "After Wave2 acceptance implement bounded original synthetic baseline and independent fixture tests."
    ]
  },
  {
    "agent_id": "012",
    "items": [
      "A019 reconcile architecture/sampling/operator/metric contracts.",
      "A020 independently review arithmetic, source manifest and comparison limits.",
      "Later implementation assignment instantiate all four configurations and verify parameters, gradients, shapes and deterministic zero-head baseline."
    ]
  },
  {
    "agent_id": "013",
    "items": [
      "Independent review of indexing, fixture output, citations and comparison fairness.",
      "A019 selects and reconciles one baseline experiment after accepted A011–A018.",
      "After Wave 2 exit, implement operator fixtures and original synthetic experiments within approved resources."
    ]
  },
  {
    "agent_id": "014",
    "items": [
      "A018 reviews artifact permissions separately; no downloads presumed authorized.",
      "A019 reconciles A011-A018 and reserves only available bounded future experiment resources.",
      "A020 independently checks arithmetic, masks, experiment budgets and report evidence before research acceptance."
    ]
  },
  {
    "agent_id": "015",
    "items": [
      "A019 reconcile A011/A015/A016/A017 exact interfaces and original fixtures.",
      "A020 independently inspect equations/references and rerun embedded verifier.",
      "After research exit, implement separately authorized CPU baseline and scene-case tests."
    ]
  },
  {
    "agent_id": "016",
    "items": [
      "A019 reconcile A011/A015/A017 sampling, motion, exposure and lifecycle choices.",
      "A020 independently rerun scalar checks, review source restrictions and challenge metric definitions."
    ]
  },
  {
    "agent_id": "017",
    "items": [
      "A018 consumes source manifest at SHA256 94ce91d1a7b07e6f7b189fe2a0e0e4cf89bdd7e5d81ce603e81832c4c16ee48b.",
      "A019 retains SDR baseline and adds separate prerequisite-gated depth/HDR experiments with these conventions.",
      "A020 independently reruns verifier and challenges all derivations/source-rights boundaries."
    ]
  },
  {
    "agent_id": "018",
    "items": [
      "A019 consume reviewed originals-first constraints and exact manifest hashes.",
      "A020 independently audit scope, source/license decisions and per-asset blocks; coordinator records acceptance and integration."
    ]
  },
  {
    "agent_id": "019",
    "items": [
      "A020 independently challenge matrix/hash/count/interface/color/motion/license consistency and preserve unimplemented maturity.",
      "Coordinator checks live resources and source-bound Wave2 transition/context before dispatch; leave pending if insufficient.",
      "A021-A030 implement only declared scopes, use explicit injection and original fixtures, then independently validate P0."
    ]
  },
  {
    "agent_id": "020",
    "items": [
      "Coordinator independently accept A020 and preserve exact source hashes.",
      "Generate and independently review final full/concise/context bundle before dispatch.",
      "Keep later waves pending if hard-stop or live policy prevents completion."
    ]
  }
]
```

## Unresolved Defects

```json
[]
```

## Performance Limitations

```json
[
  {
    "agent_id": "011",
    "items": [
      "No image backend, export, training, dataset, weight, GPU, paid API or performance work.",
      "No reproduced paper quality results. Arithmetic checks do not validate a deployed implementation.",
      "Reference URLs are live unless versioned; licenses do not constitute rights clearance for unrelated assets.",
      "Worker completion awaits independent coordinator acceptance; no canonical state/maturity edited."
    ]
  },
  {
    "agent_id": "012",
    "items": [
      "No instantiated model, forward/backward, training, quality, latency, process-memory or GPU test was run.",
      "No external code/figures/datasets/weights acquired; literature quality is not a repository result.",
      "Future experiment protocol requires A011/A013/A017/A018/A019 reconciliation, Wave 2 acceptance and available resource reservation.",
      "Report completion is author evidence only; independent coordinator acceptance pending.",
      "Session/provider tokens and cost remain unknown, not zero."
    ]
  },
  {
    "agent_id": "013",
    "items": [
      "All checks ran on tiny CPU tensors, Torch 2.15.0+cpu; no Ubuntu local verification, accelerator/export/vendor coverage or native integration.",
      "No data acquisition, training, model quality, PSNR/SSIM/perceptual quality, temporal stability, inference latency, throughput or peak-memory measurement.",
      "Impulse-response spectra, stripes/ramps and trained artifact tests are specified but unexecuted; embedded all-position one-hot tests verify permutation impulses only.",
      "MACs and named tensor storage are derivations, not observed performance. Proposed thresholds require A019 review and authorized implementation.",
      "References are cited only; artifact reuse licenses were not established. External code, figures, data and weights require A018 review before acquisition/incorporation.",
      "Canonical state and maturity are coordinator-owned. Self-authored completion does not equal independent acceptance.",
      "Session tokens, provider costs and external resource usage remain unmeasured; recorded zero policy authorization/counters are not usage proof."
    ]
  },
  {
    "agent_id": "014",
    "items": [
      "All neural-quality, latency, memory-peak, training and vendor behavior remain unmeasured; analytic estimates are not benchmarks.",
      "No synthetic generator/manifests or attention implementation authored; future experiment is blocked until A019 freezes/reconciles interfaces and authorization/budget prerequisites.",
      "Paper licensing is point-in-time observed metadata, not code/weights/data/patent clearance or legal certification.",
      "Current CPU host differs from mandated Ubuntu 24.04 CI target; no CI or GPU job run.",
      "Independent root acceptance and A020 review remain required; report completed means research deliverable authored/verified, not independently accepted."
    ]
  },
  {
    "agent_id": "015",
    "items": [
      "Independent acceptance is coordinator/A020-owned and not self-asserted.",
      "Only 32 small arithmetic assertions executed; scenario tests are specifications, not executed renderer tests.",
      "No neural, temporal runtime, GPU, quality, latency or HDR implementation established.",
      "Depth thresholds, age cap and ownership rules are proposed values, not optimized measurements.",
      "Paper abstract only inspected; primary web URLs are mutable and no immutable source archive/commit was acquired.",
      "Missing predicted previous depth, sky and unreliable transparency fall back to spatial reconstruction in the baseline.",
      "A017/A019 must reconcile HDR/depth semantics before implementation; resolution-retention experiments deferred.",
      "External/session token and billing usage remain unmeasured; no paid API or GPU work authorized or executed by this assignment."
    ]
  },
  {
    "agent_id": "016",
    "items": [
      "No executed flow/TAA/image experiment, neural training, GPU use, latency or quality benchmark.",
      "TAA full text unavailable; no derived claims attributed to inaccessible sections.",
      "Soft thresholds are proposed uncalibrated SDR sweeps; broader HDR/depth semantics require A017/A019.",
      "External token/provider billing and manual compute are unmeasured; no paid API/GPU authorization used.",
      "Report completion denotes authored research and checks, not independent acceptance or canonical maturity promotion."
    ]
  },
  {
    "agent_id": "017",
    "items": [
      "Research equations and scalar checks only, awaiting independent acceptance; no depth/HDR/temporal runtime, trained model or benchmark.",
      "Arithmetic uses exact rationals and Python float64 checks, not a float32 precision certification, buffer adapter or GPU test.",
      "No assets, images, weights, package installations, GPU work or paid API calls initiated.",
      "Mutable web references are not immutable artifact pins; software-license evidence is not a blanket grant for websites, figures or images.",
      "Infinite sky, alpha/premultiplication, wide-gamut transforms, log/oblique projections, FP16 and perceptual HDR metrics remain deferred."
    ]
  },
  {
    "agent_id": "018",
    "items": [
      "Mutable license/documentation URLs were inspected on the stated date; no immutable upstream artifact hash acquired.",
      "No assets downloaded into repository; tool-assisted paper/page inspection is distinct from incorporating or distributing them.",
      "No legal, patent, trademark, privacy, benchmark-training-data or model-provenance certification.",
      "All external code/data/model acquisition and copying stays blocked pending exact artifact review even where a permissive paper/software license exists.",
      "A017 final manifest is outside the base; coordinator must integrate exactly the reviewed hash before accepting combined coverage.",
      "Source rights may require expert review for a specific commercial distribution; no generic legal clearance provided."
    ]
  },
  {
    "agent_id": "019",
    "items": [
      "All experimental stages unexecuted; no runtime, training, model checkpoint, quality, latency, GPU or HDR capability claim.",
      "Future S1/O1/A1 manifests and implemented models remain prerequisites; external assets all blocked.",
      "Actual independent acceptance of this author report and A020 research audit remain outside worker scope.",
      "Runtime interface designs require integration verification and may need explicitly versioned owner-coordinated revision.",
      "No paid API, GPU, download, install, state edit or push performed."
    ]
  },
  {
    "agent_id": "020",
    "items": [
      "Approval is for the nine source-bound research deliverables, not the final Wave2 transition bundle, which does not yet exist in this base.",
      "All embedded examples are arithmetic or tiny CPU operator checks. No model training, benchmark, renderer, temporal runtime or GPU execution occurred.",
      "Primary-source reinspection is a targeted spot-check, not a new full-paper review of all 28 references. Abstract-only source limits in A014/A015/A016 remain binding.",
      "Upstream mutable links are not immutable artifact pins. No acquisition or reuse clearance is issued; external artifact categories remain blocked.",
      "Full foundation regression/native/hosted CI was not rerun; it is outside this research audit.",
      "Campaign resources, unknown external worker tokens/billing and hard stop remain unchanged. P0 cannot run until implementations, independent reviews, transition and resource reservation exist."
    ]
  }
]
```

## Dependency Relationships

```json
{
  "A011": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010"
  ],
  "A012": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010"
  ],
  "A013": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010"
  ],
  "A014": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010"
  ],
  "A015": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010"
  ],
  "A016": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010"
  ],
  "A017": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010"
  ],
  "A018": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010"
  ],
  "A019": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010",
    "A011",
    "A012",
    "A013",
    "A014",
    "A015",
    "A016",
    "A017",
    "A018"
  ],
  "A020": [
    "A001",
    "A002",
    "A003",
    "A004",
    "A005",
    "A006",
    "A007",
    "A008",
    "A009",
    "A010",
    "A011",
    "A012",
    "A013",
    "A014",
    "A015",
    "A016",
    "A017",
    "A018",
    "A019"
  ]
}
```

## Risks And Technical Debt

```json
[
  {
    "agent_id": "011",
    "items": [
      "A019 must reconcile padding, tensor layout, color/exposure and degradation contracts with A013/A017.",
      "Higher-quality anti-alias filters, HDR/alpha, full/backend comparison and tiled inference remain unspecified or unverified."
    ]
  },
  {
    "agent_id": "012",
    "items": [
      "Implement exact layer/operator checks and all phase/border fixtures only after research gate.",
      "Named-tensor accounting must be complemented by observed peak memory and representative workloads.",
      "Freeze fixture generator, metric/degradation hashes and approved future budget before comparisons."
    ]
  },
  {
    "agent_id": "013",
    "items": [
      "A019 must reconcile color/exposure/degradation and tensor conventions with A011/A012/A017.",
      "Later implementation must fix generator manifest, export channel ordering, exact backend reproducibility and approved budget before experiments."
    ]
  },
  {
    "agent_id": "014",
    "items": [
      "Freeze generator content hashes and common CNN/upscaler spec with A012/A013/A019.",
      "Specify/verify actual tensor lifetimes, temporary-allocation measurement and exact tiled/global behavior before memory promotion.",
      "Define absolute frame-time target and evaluate representative renderer distributions/temporal behavior in later authorized work."
    ]
  },
  {
    "agent_id": "015",
    "items": [
      "Nearest motion/depth ownership can over-reject on thin/sloped geometry.",
      "HDR negative-range, projection adapter and surface-ID availability need A017/A019 integration.",
      "No backend conformance or floating-point boundary tolerance established."
    ]
  },
  {
    "agent_id": "016",
    "items": [
      "Implement proposed fixtures only after Wave2 exit and accepted A019 budget/interface plan.",
      "Calibrate confidence only after representative valid/invalid data exists.",
      "Any external estimator/code/data/weights require artifact-specific rights and acquisition review."
    ]
  },
  {
    "agent_id": "017",
    "items": [
      "Implementation must add independent buffer-format/float32 roundoff and extreme-range tests before enabling adapters.",
      "Exact version/artifact license review is still required for any future external code/image acquisition or redistribution."
    ]
  },
  {
    "agent_id": "018",
    "items": [
      "Immutable upstream asset identities, notices and any future dataset/weight provenance remain pre-acquisition work."
    ]
  },
  {
    "agent_id": "019",
    "items": [
      "Implement and independently accept A021-A030 contracts when live resources permit.",
      "Freeze original S1/T1 generator manifests and untouched test splits before deferred experiments.",
      "Implement future spatial/temporal/HDR modules under their separate assignment scopes before any comparison."
    ]
  },
  {
    "agent_id": "020",
    "items": [
      "Future backend/float32/renderer conformance tests and artifact-specific immutable rights records remain required."
    ]
  }
]
```

## Lessons Learned

```json
[]
```

## Recommended Architectural Changes

```json
[]
```

## Next Wave Plan Requires Review

True

## Next Wave Plan Basis

Reconcile pending definitions with carry-forward findings before dispatch.

## Prioritized Next Assignments

```json
[
  {
    "id": "A021",
    "agent_id": "021",
    "title": "Manifest-driven dataset acquisition",
    "objective": "Implement explicitly requested downloads using source, license, checksum and size manifests.",
    "scope": [
      "src/repixel/data/acquisition.py",
      "datasets/README.md",
      "tests/test_data_acquisition.py",
      ".agents/reports/agents/021.json",
      ".agents/reports/agents/021.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020"
    ],
    "acceptance_criteria": [
      "Dry-run validation performs no network activity and downloads require opt-in.",
      "Tests reject checksum failures, unsafe archive paths and missing license metadata."
    ]
  },
  {
    "id": "A022",
    "agent_id": "022",
    "title": "Dataset licensing and split manifests",
    "objective": "Maintain provenance and nonoverlapping train, validation and test partitions.",
    "scope": [
      "datasets/manifests",
      "src/repixel/data/manifests.py",
      "tests/test_data_manifests.py",
      ".agents/reports/agents/022.json",
      ".agents/reports/agents/022.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020"
    ],
    "acceptance_criteria": [
      "Every artifact requires source, license, attribution, checksum and split identity.",
      "Deterministic tests detect duplicate content and split leakage."
    ]
  },
  {
    "id": "A023",
    "agent_id": "023",
    "title": "Paired images and degradation models",
    "objective": "Generate deterministic HR/LR pairs with documented blur, resampling and noise.",
    "scope": [
      "src/repixel/data/degradation.py",
      "configs/data/degradation.json",
      "tests/test_degradation.py",
      ".agents/reports/agents/023.json",
      ".agents/reports/agents/023.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020"
    ],
    "acceptance_criteria": [
      "2x and 4x fixtures preserve alignment and valid dimensions under explicit seeds.",
      "Samples record source, seed and degradation parameters."
    ]
  },
  {
    "id": "A024",
    "agent_id": "024",
    "title": "Synthetic spatial and motion sequences",
    "objective": "Generate bounded synthetic images and motion sequences with known depth and vectors.",
    "scope": [
      "src/repixel/data/synthetic.py",
      "datasets/synthetic/README.md",
      "tests/test_synthetic_data.py",
      ".agents/reports/agents/024.json",
      ".agents/reports/agents/024.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020"
    ],
    "acceptance_criteria": [
      "Fixtures cover textures, edges, occlusions and translating objects with exact ground truth.",
      "Seeded generation is reproducible and makes no equivalence claim to real game footage."
    ]
  },
  {
    "id": "A025",
    "agent_id": "025",
    "title": "Aligned augmentation and PyTorch loaders",
    "objective": "Implement optional PyTorch loaders and geometry-preserving paired augmentations.",
    "scope": [
      "src/repixel/data/dataset.py",
      "src/repixel/data/augmentation.py",
      "tests/test_dataset_loader.py",
      ".agents/reports/agents/025.json",
      ".agents/reports/agents/025.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020"
    ],
    "acceptance_criteria": [
      "Transforms maintain HR/LR alignment and correctly transform motion vectors.",
      "CPU tests cover worker seeds, batches, corrupt inputs and missing optional dependencies."
    ]
  },
  {
    "id": "A026",
    "agent_id": "026",
    "title": "Training loop and precision modes",
    "objective": "Implement bounded training with device capability, accumulation and precision controls.",
    "scope": [
      "src/repixel/training/engine.py",
      "configs/training/base.json",
      "tests/test_training_engine.py",
      ".agents/reports/agents/026.json",
      ".agents/reports/agents/026.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020"
    ],
    "acceptance_criteria": [
      "CPU smoke training performs real optimizer updates with finite loss.",
      "Batch and accumulation sizes are configurable and unsupported precision fails clearly."
    ]
  },
  {
    "id": "A027",
    "agent_id": "027",
    "title": "Atomic checkpoints and exact resumption",
    "objective": "Persist model, optimizer, scheduler, RNG and configuration state atomically.",
    "scope": [
      "src/repixel/training/checkpoint.py",
      "tests/test_checkpoint.py",
      ".agents/reports/agents/027.json",
      ".agents/reports/agents/027.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020"
    ],
    "acceptance_criteria": [
      "Interrupted writes retain the last valid checkpoint and corrupted files are rejected.",
      "Resumed CPU training matches an uninterrupted deterministic control within declared tolerance."
    ]
  },
  {
    "id": "A028",
    "agent_id": "028",
    "title": "Local experiment evidence and lineage",
    "objective": "Record run config, commits, datasets, timings and metric provenance without paid APIs.",
    "scope": [
      "src/repixel/training/tracking.py",
      "experiments/README.md",
      "tests/test_tracking.py",
      ".agents/reports/agents/028.json",
      ".agents/reports/agents/028.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020"
    ],
    "acceptance_criteria": [
      "Records separate planned, running, failed and completed runs with actual step counts.",
      "Resume preserves lineage and immutable earlier measurements."
    ]
  },
  {
    "id": "A029",
    "agent_id": "029",
    "title": "Training seeds and memory presets",
    "objective": "Integrate deterministic controls and document presets for different GPU memory capacities.",
    "scope": [
      "src/repixel/training/reproducibility.py",
      "configs/training/resource_presets.json",
      "tests/test_reproducibility.py",
      "TRAINING.md",
      ".agents/reports/agents/029.json",
      ".agents/reports/agents/029.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020",
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028"
    ],
    "acceptance_criteria": [
      "Two seeded CPU runs agree within declared tolerances and nondeterminism is disclosed.",
      "Memory estimates are labeled and expensive GPU training requires authorization."
    ]
  },
  {
    "id": "A030",
    "agent_id": "030",
    "title": "Dataset and training acceptance audit",
    "objective": "Audit provenance and actual training, tracking and resumption from a clean checkout.",
    "scope": [
      ".agents/reports/audits/wave_03_data_training.md",
      "tests/test_training_integration.py",
      ".agents/reports/agents/030.json",
      ".agents/reports/agents/030.md"
    ],
    "dependencies": [
      "A011",
      "A012",
      "A013",
      "A014",
      "A015",
      "A016",
      "A017",
      "A018",
      "A019",
      "A020",
      "A021",
      "A022",
      "A023",
      "A024",
      "A025",
      "A026",
      "A027",
      "A028",
      "A029"
    ],
    "acceptance_criteria": [
      "Synthetic end-to-end CPU training creates a valid checkpoint and traceable run record.",
      "License gaps, leakage and unverified hardware claims block acceptance."
    ]
  }
]
```

## Carry Forward Instructions

```json
[
  {
    "agent_id": "011",
    "items": [
      "Preserve exact half-pixel mapping and crop origin; do not silently substitute library defaults.",
      "Keep research completion separate from implemented pixel processing and measured quality.",
      "Coordinate source changes with full/concise context review; no worker push."
    ]
  },
  {
    "agent_id": "012",
    "items": [
      "Preserve zero graphics/training capability claims until implementation and measurements exist.",
      "Review all four scoped files; do not modify campaign state from this worker branch.",
      "No direct main push, no worker push, no external asset acquisition or training follows from this report."
    ]
  },
  {
    "agent_id": "013",
    "items": [
      "Preserve four-file scope and consumed handoff/context hashes.",
      "Reexecute the sole Python block with the installed CPU environment and compare recorded fixture output.",
      "Do not treat cited paper outcomes or arithmetic counts as RePixel quality/latency evidence; do not promote implementation maturity.",
      "Coordinator records worker/integration/publication commits separately and independently accepts this report."
    ]
  },
  {
    "agent_id": "014",
    "items": [
      "Consume research/attention.md and research/references/attention.json; rerun embedded verifier; do not promote estimates into measured capabilities.",
      "Keep immutable prior context hashes and failed retrieval history. Integrate only four scoped files after independent review; coordinator records integration SHA.",
      "No push by worker; local commit is handed to root for authorized durable review-branch publication."
    ]
  },
  {
    "agent_id": "015",
    "items": [
      "Keep history UV and sample-offset jitter definitions unchanged or record an explicit migration.",
      "Never apply raw-frame jitter correction again to unjittered output history.",
      "Do not count test plans, source claims or arithmetic fixtures as temporal implementation or image-quality evidence.",
      "Coordinator owns independent acceptance, integration/publication and canonical state; worker makes no such mutations."
    ]
  },
  {
    "agent_id": "016",
    "items": [
      "Preserve raw versus output-history distinction, sample-offset jitter sign, normalized units and hard-invalid precedence.",
      "Preserve A015 reset on every size/viewport change; dynamic mapping fixture does not authorize retention.",
      "Never use method-selected confidence masks as benchmark scoring masks."
    ]
  },
  {
    "agent_id": "017",
    "items": [
      "Integrate only the four scoped files after distinct independent review; do not infer implementation maturity or runtime performance from arithmetic success.",
      "Preserve A015 same-surface previous-view axial meters and canonical L=I/E; no extra exposure rescaling on canonical history or jitter correction on accumulated unjittered history.",
      "Use committed-scope validator with exact base and worker commit; report Markdown must match renderer."
    ]
  },
  {
    "agent_id": "018",
    "items": [
      "Integrate A017 manifest matching 94ce91d1a7b07e6f7b189fe2a0e0e4cf89bdd7e5d81ce603e81832c4c16ee48b.",
      "Run embedded verifier in combined tree; keep research-only maturity and zero acquisitions."
    ]
  },
  {
    "agent_id": "019",
    "items": [
      "Use source hashes in matrix; source changes require a reviewed contract update.",
      "Do not import unimplemented sibling modules or require a Wave4 model for P0; inject test-only scalar phase model.",
      "Do not sum deferred ceilings, execute them automatically, reset campaign/clock, increase limits or authorize external assets/GPU/API.",
      "All source learning/graphics results remain unmeasured; report partial/incomplete runs and actual steps honestly."
    ]
  },
  {
    "agent_id": "020",
    "items": [
      "Research approval is source-bound; re-review any source change.",
      "Do not count this report as training, capability promotion or Wave2 transition approval."
    ]
  }
]
```

## Required Tests And Acceptance

```json
[
  {
    "agent_id": "011",
    "items": [
      "A019/A020 accept or explicitly revise mapping, color and border choices.",
      "Next implementation passes documented constant/impulse/alias/color/crop fixtures, RGB channel isolation and invalid inputs for 1x1, 1x7, 3x2 and 7x5 at both scales.",
      "Record versions, exact output sizes and tolerances for measured backend comparisons; report full-image and boundary errors separately."
    ]
  },
  {
    "agent_id": "012",
    "items": [
      "Independent reviewer confirms every operation/bias/shape and each parameter/MAC count.",
      "Current report renderer, formal schema, repository report validation and write-scope check pass.",
      "Research gate and shared conventions reviewed before source implementation; complete bounded experiments required before any quality preference."
    ]
  },
  {
    "agent_id": "013",
    "items": [
      "2x/4x one-hot and index mapping independently agrees with explicit formula; constant, bias, border, step and overlap fixtures reproduce.",
      "A019 reconciles scale/color/border conventions and declares fair comparison budget, data/license prerequisites and stopping criteria.",
      "Any future benchmark records actual hardware/version/seed/latency boundaries; incomplete runs remain partial."
    ]
  },
  {
    "agent_id": "014",
    "items": [
      "Independent verifier reproduces all integer estimates and padded FP32 memory thresholds.",
      "All future candidates meet complete 3-seed/2-scale fixed budgets, correctness, memory, latency and predeclared quality gates before any promotion.",
      "External artifact license review, original data manifest, precise reconstruction interfaces and remaining resource reservation exist before future execution."
    ]
  },
  {
    "agent_id": "015",
    "items": [
      "Independent rerun of 32 arithmetic assertions and mapping review.",
      "Strict report schema/runtime/Markdown parity and exact four-path scope validation.",
      "Review motion direction/units/spaces/jitter plus static, camera/object, cut, invalid-history, depth, exposure and resize tests.",
      "Reconcile pending color/depth details before any runtime implementation."
    ]
  },
  {
    "agent_id": "016",
    "items": [
      "Independent review confirms current-to-previous equations, occlusion/brightness failures, source rights and every named artifact protocol.",
      "Future implementation passes fixtures with explicit float tolerance and records actual failures/results without borrowing paper measurements."
    ]
  },
  {
    "agent_id": "017",
    "items": [
      "Independent derivation/verifier review covers all depth endpoints and invalids plus highlights, negative values and exposure changes.",
      "Strict report schema/runtime/parity/scope checks pass; A018 source rights and A019 convention reconciliation remain explicit.",
      "Future runtime acceptance separately tests coverage masks, frame units, buffer formats, float32 extremes, overflow, output tags and all table vectors."
    ]
  },
  {
    "agent_id": "018",
    "items": [
      "Independent reviewer verifies all 28 source mappings, seven hashes, bounded allowed-use decisions and original alternatives.",
      "Any proposed new artifact or changed input manifest requires a new rights record/review before incorporation."
    ]
  },
  {
    "agent_id": "019",
    "items": [
      "A020 accepts coherent priority contract and exact source/license bindings.",
      "All ten module owners receive exact signatures and schema; integrated clean-checkout P0 evidence includes true updates, resume equality, checkpoint integrity and lineage.",
      "Experiment dispatch requires accepted implementation, fixed manifests, separate resource reservation and remaining pinned time; no implied authorization."
    ]
  },
  {
    "agent_id": "020",
    "items": [
      "Coordinator reruns audit findings and validates scoped four-file commit.",
      "Final transition separately binds full archive, concise context and A021-A030 context hashes under unchanged limits."
    ]
  }
]
```
