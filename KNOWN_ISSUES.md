# Known issues and capability gaps

The original observations below came from recovered foundation `0de0b25`; current dispositions preserve that history and link later independent evidence. A future objective is not an implemented capability.

| ID | Observed limitation | Consequence | Closure criterion |
| --- | --- | --- | --- |
| K001 | Historical CLI defaults/configuration divergence | Closed for the tested manual/local-command scope by accepted A009 and independent A010 integration | Preserve [A009 review](.agents/reports/audits/review-A009.json) and [A010 review](.agents/reports/audits/review-A010.json); maintain regression coverage |
| K002 | Historical in-process-only budgets | Accepted A009/A010 verify durable owned-local reservations, settlement and recovery; external/manual usage remains unmeasured | Preserve the source-bound accepted reviews and test future accounting changes without resetting history |
| K003 | No configured external LLM provider and no automatic recurring campaign service | `start`/`next --claim` do not execute agents; continued work needs a real coordinator and execution environment | A separately authorized provider/worker adapter with authenticated usage, resource bounds, interruption, and actual execution evidence |
| K004 | Review identities and execution reports are attestations | Structural audit cannot prove a person really reviewed code or a command really ran | State the trust model; bind accepted evidence to reviewed commits and use trusted runner artifacts where available; do not claim cryptographic identity verification |
| K005 | A009 adds tested cancellation for its owned local runners; external workers and escaped descendants remain outside ownership | Pause/termination request bounded local cleanup, but cannot claim every external process stopped | Keep external owners responsible; verify local cancellation/settlement and explicit recovery at integration |
| K006 | Historical lack of whole-foundation acceptance | Closed by accepted A010 and independently reviewed Wave 1 transition | Retain [Wave 1 audit](.agents/reports/waves/01_audit.json) and subsequent source-bound CI/checkpoint records |
| K007 | Foundation baseline had no data/model/runtime implementation | Original-data tooling, two spatial architectures and bounded training/resume are now accepted; useful-quality results, temporal reconstruction and Vulkan inference remain unestablished here | Continue registered implementation/evaluation; use current [project status](PROJECT_STATUS.md) and source-bound reports for exact scope |
| K008 | Initial workspace and unpublished commits were lost; incident cause is unestablished | Historical commit references may not be retrievable and old environment evidence is not current | Preserve the incident, map recovered source to new commits, rerun applicable checks, and maintain reviewed remote checkpoints |

K001/K002 retain their original observations but now have independent A009/A010 acceptance. Their accepted combined checks include 173 tests and 221 subtests plus 145 standard-library tests; these are historical foundation-source results, not a claim about later runtime code. Local runs enforce pinned limits; manual worker/API/GPU usage is outside local metering. There is no hosted provider adapter or unattended campaign service. See the [A009 audit](.agents/reports/audits/foundation_integration.md) for exact test evidence and remaining limits. See [Development](DEVELOPMENT.md) and [Architecture](ARCHITECTURE.md).

## Reporting a newly observed defect

Record the affected commit, exact reproduction, expected and observed result, command exit status, environment, impact, and whether the defect blocks promotion. Preserve a minimal failing fixture if permitted by data licensing. A speculative risk belongs in research or technical debt until evidence establishes a defect.

Do not rewrite a failed run as success after a later fix. Link the original observation, fix, and regression check. Hardware-dependent work that could not run must remain explicitly unavailable or blocked.
