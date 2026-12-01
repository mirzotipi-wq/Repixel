# Known issues and capability gaps

This register records observations from recovered foundation `0de0b25`. Later assignments must close an item with a commit and verification evidence, or explicitly retain it. A future objective is not a hidden implemented feature.

| ID | Observed limitation | Consequence | Closure criterion |
| --- | --- | --- | --- |
| K001 | Baseline CLI defaults/configuration diverged; A009 implements pinned policy loading and bounded overrides | Implemented and locally verified for manual allocation and owned local commands; independent acceptance pending | Accept A009 after rerunning policy/default/retry/concurrency integration tests on the combined commit |
| K002 | Baseline budgets were in-process; A009 adds canonical locked local reservations, settlement and conservative recovery | Implemented and locally verified for owned local elapsed-time accounting; external/manual usage remains unmeasured | Accept A009 after real-process restart, timeout, overrun and recovery tests on the combined commit |
| K003 | No configured external LLM provider and no automatic recurring campaign service | `start`/`next --claim` do not execute agents; continued work needs a real coordinator and execution environment | A separately authorized provider/worker adapter with authenticated usage, resource bounds, interruption, and actual execution evidence |
| K004 | Review identities and execution reports are attestations | Structural audit cannot prove a person really reviewed code or a command really ran | State the trust model; bind accepted evidence to reviewed commits and use trusted runner artifacts where available; do not claim cryptographic identity verification |
| K005 | A009 adds tested cancellation for its owned local runners; external workers and escaped descendants remain outside ownership | Pause/termination request bounded local cleanup, but cannot claim every external process stopped | Keep external owners responsible; verify local cancellation/settlement and explicit recovery at integration |
| K006 | The recovered baseline lacks a completed whole-foundation acceptance record | Unit-test success does not establish all quality gates, CI execution, or wave completion | Integrated tests, independent security/review reports, current docs, and an accepted wave handoff |
| K007 | Neural models, datasets, training recipes, temporal reconstruction, and Vulkan inference are unimplemented at the foundation baseline | No image-quality, temporal-quality, or real-time claim is supported | Implement and independently evaluate each subsystem against its own declared protocol |
| K008 | Initial workspace and unpublished commits were lost; incident cause is unestablished | Historical commit references may not be retrievable and old environment evidence is not current | Preserve the incident, map recovered source to new commits, rerun applicable checks, and maintain reviewed remote checkpoints |

K001/K002 have A009 implementation and local regression evidence, pending independent integration acceptance. Local runs enforce pinned limits; manual worker/API/GPU usage is outside local metering. There is no hosted provider adapter or unattended campaign service. See the [A009 audit](.agents/reports/audits/foundation_integration.md) for exact test evidence and remaining limits. See [Development](DEVELOPMENT.md) and [Architecture](ARCHITECTURE.md).

## Reporting a newly observed defect

Record the affected commit, exact reproduction, expected and observed result, command exit status, environment, impact, and whether the defect blocks promotion. Preserve a minimal failing fixture if permitted by data licensing. A speculative risk belongs in research or technical debt until evidence establishes a defect.

Do not rewrite a failed run as success after a later fix. Link the original observation, fix, and regression check. Hardware-dependent work that could not run must remain explicitly unavailable or blocked.
