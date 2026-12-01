# Known issues and capability gaps

This register records observations from recovered foundation `0de0b25`. Later assignments must close an item with a commit and verification evidence, or explicitly retain it. A future objective is not a hidden implemented feature.

| ID | Observed limitation | Consequence | Closure criterion |
| --- | --- | --- | --- |
| K001 | The CLI's `--max-attempts` default is 3 while the campaign policy specifies 2; CLI operations do not automatically load the shared resource policy | Default invocation can diverge from policy | One authoritative policy-loading path, bounded validated overrides, and public-interface tests proving retry/capacity limits persist across runs |
| K002 | BudgetManager reservations are in-process and separate from the persistent CLI | A snapshot alone does not enforce cumulative resource caps after restart or at real execution | Durable reservation/settlement integration with crash recovery and overrun tests; preserve actual usage on errors |
| K003 | No configured external LLM provider and no automatic recurring campaign service | `start`/`next --claim` do not execute agents; continued work needs a real coordinator and execution environment | A separately authorized provider/worker adapter with authenticated usage, resource bounds, interruption, and actual execution evidence |
| K004 | Review identities and execution reports are attestations | Structural audit cannot prove a person really reviewed code or a command really ran | State the trust model; bind accepted evidence to reviewed commits and use trusted runner artifacts where available; do not claim cryptographic identity verification |
| K005 | Pause/termination do not kill external workers | Campaign status and an externally running process can differ | Stop workers through their owning environment and preserve the outcome; any future adapter must test cancellation and recovery explicitly |
| K006 | The recovered baseline lacks a completed whole-foundation acceptance record | Unit-test success does not establish all quality gates, CI execution, or wave completion | Integrated tests, independent security/review reports, current docs, and an accepted wave handoff |
| K007 | Neural models, datasets, training recipes, temporal reconstruction, and Vulkan inference are unimplemented at the foundation baseline | No image-quality, temporal-quality, or real-time claim is supported | Implement and independently evaluate each subsystem against its own declared protocol |
| K008 | Initial workspace and unpublished commits were lost; incident cause is unestablished | Historical commit references may not be retrievable and old environment evidence is not current | Preserve the incident, map recovered source to new commits, rerun applicable checks, and maintain reviewed remote checkpoints |

K001 and K002 are assigned for integration follow-up. Until accepted fixes exist, pass explicit retry/capacity limits and do not present configuration files as end-to-end enforcement. See [Development](DEVELOPMENT.md) and [Architecture](ARCHITECTURE.md).

## Reporting a newly observed defect

Record the affected commit, exact reproduction, expected and observed result, command exit status, environment, impact, and whether the defect blocks promotion. Preserve a minimal failing fixture if permitted by data licensing. A speculative risk belongs in research or technical debt until evidence establishes a defect.

Do not rewrite a failed run as success after a later fix. Link the original observation, fix, and regression check. Hardware-dependent work that could not run must remain explicitly unavailable or blocked.
