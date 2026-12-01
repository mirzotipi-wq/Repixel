# Project status

## Evidence boundary

RePixel is an early research project with an implemented engineering foundation. It has no released trained upscaler, accepted image-quality result, demonstrated temporal reconstruction, or real-time Vulkan inference runtime. The Python package currently establishes the reusable-code namespace and package metadata.

This status baseline describes recovered foundation commit `0de0b25` and A007's documentation work. The coordinator must refresh this document and the session handoff after integrating subsequent assignments. A report marked completed by its author is not automatically accepted, and a remote review checkpoint is not a main-branch merge.

## Where actual progress is recorded

| Record | Meaning |
| --- | --- |
| `.agents/config/agent_registry.yaml` | Planned assignments, responsibilities, dependencies, scopes, and criteria; registration does not establish execution |
| `.agents/state/project_state.json` | Authoritative campaign state, attempts, report snapshots, reviews, and events once initialized |
| `.agents/reports/agents/NNN.json` and `.md` | Actual per-assignment evidence and limitations; inspect execution kind and review status |
| `.agents/reports/audits/` | Independent findings and reviews; check which commit/report was inspected |
| `.agents/reports/handoffs/` | Versioned wave/session continuation artifacts when generated and accepted |
| Git history and authorized remote branch | Recoverable code revisions; local and published revisions must be distinguished |

Use `python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state` for current registered, reported, and accepted counts. `reported_executions` counts submitted execution reports; it is not the number of planned identities or currently allocated tasks. Review the event and execution ledger before making a claim about independently spawned workers. Static documentation deliberately does not maintain a second live counter.

## Subsystem assessment at the recovered baseline

These conservative ratings apply to the stated scope, not to the eventual product. Raise a rating only with an accepted report naming the relevant source, tests, and remaining limits.

| Subsystem | Baseline assessment | Evidence and limits |
| --- | --- | --- |
| Durable campaign CLI and report/review lifecycle | Level 3 — functional prototype | Recovered implementation and focused tests exist; whole-foundation adversarial/security integration remains a separate gate |
| Dependency/scope scheduling and bounded local utilities | Level 3 for the local interfaces | [A002 report](.agents/reports/agents/002.md); no integrated durable provider execution or external billing enforcement |
| Budget integration across process restart | Level 0 for that integration | BudgetManager is implemented in-process; persistence and execution coupling still require reviewed implementation |
| Context assembly and handoff generation | Implemented helpers; assess acceptance from A003 | Source inspected at `d7b4db0`; bounded snippets and evidence handoffs do not execute workers |
| Improvement proposals | Assess after their accepting report | Separately assigned work; do not rate by required directory names |
| Python graphics namespace | Package foundation only | [Package source](src/repixel/__init__.py); no reconstruction implementation |
| Native buffer-validation contract | Assess after native integration | C/C++ buffer validation is a separate, narrow capability; it does not imply model execution |
| Spatial neural reconstruction and trained quality | Level 0 — not implemented | No trained checkpoint or held-out evaluation |
| Temporal reconstruction | Level 0 — not implemented | No accepted accumulation/reprojection implementation and sequence evidence |
| GPU inference, Vulkan renderer, game integration | Level 0 — not implemented | No available-hardware execution or rendered demonstration evidence |
| Full campaign autonomous service | Level 0 for unattended service | No configured external LLM provider or automatic recurring execution |

The foundation's individual tested functions do not automatically make the entire orchestration system level 4. Completing 100 assignments would likewise not imply production maturity.

## Maturity definitions

The user mandate names ten levels. The following evidence interpretation governs promotions:

| Level | Name | Minimum interpretation |
| --- | --- | --- |
| 0 | Not implemented | No accepted implementation for the stated subsystem |
| 1 | Research completed | Primary-source investigation and an independently accepted actionable specification |
| 2 | Experimental implementation | Executable experiment with explicit assumptions and limited evidence |
| 3 | Functional prototype | The stated workflow runs end to end within a documented scope |
| 4 | Tested prototype | Relevant positive, negative, recovery, and integration tests pass under the declared conditions |
| 5 | Pre-alpha | Repeatable installation and use, documented limits, and a maintained regression baseline |
| 6 | Alpha | External use within a defined support scope, defect tracking, and stable core workflows |
| 7 | Beta | Representative workloads and compatibility evidence with remaining release risks identified |
| 8 | Release candidate | Release criteria passed, no unresolved release blockers, and independently reviewed packaging/recovery |
| 9 | Production-ready | Sustained operational evidence, supported compatibility, security/maintenance process, and validated product claims |

These are evidence requirements for RePixel, not assertions that the current code satisfies them.

## Environment and recovery

The [pre-recovery host evidence](.agents/reports/benchmarks/environment-bootstrap.json) described Linux, Python 3.12.14, CPU-only PyTorch `2.15.0+cpu`, and no exposed GPU interfaces. The [recovered host](.agents/reports/benchmarks/environment-recovered.json) is a distinct environment and must be measured for new claims; Ubuntu 24.04 remains the required target. No GPU results were established by either a package declaration or the historical environment inventory.

The task repository and worktrees disappeared during a command-server failure. The cause remains unknown. Source was reconstructed and tests rerun; original lost commit references remain historical. See the [incident record](.agents/reports/audits/workspace_recovery.md). The durable recovery/review branch is `work/repixel-campaign`; do not claim `main` changed without checking the actual remote branch.

Read [Known issues](KNOWN_ISSUES.md) and [Next wave](NEXT_WAVE.md) before further work. The coordinator's final handoff must supply the integration commit, actual latest check outcomes, review decisions, campaign status, and unresolved blockers.
