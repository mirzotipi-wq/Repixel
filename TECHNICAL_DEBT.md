# Technical debt

This register separates deliberate foundation tradeoffs from future product features. Selected spatial models and bounded training/resume now execute; useful-quality evidence, temporal reconstruction and accelerated runtime work remain separate objectives.

| Item | Current tradeoff and risk | Next concrete step | Done when |
| --- | --- | --- | --- |
| Policy regression maintenance | A009/A010 closed the original K001 defect for the accepted local scope | Preserve reviewed policy migrations and rerun relevant integration checks for future changes | Every policy change retains independent source-bound approval and prior history |
| Durable local execution boundary | A009/A010 accepted reservations, settlement, cancellation and conservative recovery for owned commands | Maintain restart/failure coverage and explicit external/manual unknowns | Future changes preserve the accepted local guarantees without implying external usage metering |
| External execution and isolation | Owned local elapsed time does not measure provider usage or isolate arbitrary commands | Define a separately authorized adapter and external containment before expanding use | Actual provider/worker usage and ownership controls have independent evidence; no inferred billing enforcement |
| Bounded handoff maintenance | Full evidence exceeds worker-context caps; a concise summary can become stale | Review ADR0002 and bind the concise handoff to full archive hash and state revision | Every material blocker survives review and the complete chosen file fits unchanged |
| Dependency artifact reproducibility | Exact pins and complete advisory rows do not establish hash-locked binary provenance or cover all transitive/bundled code | Define release artifacts, hashes, notices and reviewed audit scope before distribution | The actual release artifact set and its provenance are reproducible and independently checked |
| Duplicate validation logic | Report field lists and dependency checks exist in more than one module | Identify a shared standard-library contract or add compatibility checks during integration | Valid and invalid fixtures behave consistently without weakening report/review gates |
| Audit provenance | Stored evidence is structured but attested | Bind integration reviews to report digests and actual commit/test artifacts | A reviewer can trace each accepted claim to recoverable source and output |
| State evolution | The current envelope is schema version 1 without a demonstrated long-term migration path | Define migration and rollback requirements before changing persisted structure | A previous valid checkpoint is either migrated with tests or rejected with an actionable message |
| Documentation synchronization | Documentation can outlive the source it describes | Update affected procedures and status in the same accepted change; verify commands and links | Current commands match public interfaces and removed claims no longer appear in status/handoff |
| Recovery durability | A local-only worktree can disappear before remote checkpointing | Preserve reviewed integration commits on origin/main and record the revision | New sessions can recover the accepted source and evidence without inaccessible local objects |
| Native API naming | A target named runtime initially provides buffer validation only | Keep capability flags and documentation precise; version any future ABI expansion | A consumer cannot mistake an available buffer validator for available neural/GPU inference |

## Prioritization

The local execution path has independent acceptance; new autonomous adapters or spending changes still require their own reviewed scope and evidence. Conservative orphan recovery can exhaust the remaining budget; retain that evidence rather than resetting caps to continue. Keep the core usable with the Python standard library. A dependency or abstraction is justified by a demonstrated need, not by the size of the original directory plan.

Refactoring must preserve prior evidence, task identity, and event history. Do not erase failed attempts, silently reset budgets, or weaken gates to make an integration look complete. Architectural changes require rationale, independent review, and the applicable tests.

## Deferred decisions

Two fixed spatial architectures, original-data conventions and a bounded pickle-free checkpoint format are implemented. Useful-quality training/data selection, operator-export coverage, Vulkan execution and renderer integration still need their own implementation and measured evidence. Their open questions live in [Research](RESEARCH.md), with training and measurement contracts in [Training](TRAINING.md) and [Benchmarks](BENCHMARKS.md).
