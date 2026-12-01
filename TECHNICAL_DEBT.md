# Technical debt

This register separates deliberate foundation tradeoffs from future product features. Spatial and temporal reconstruction are planned work; their absence is not disguised as a minor cleanup task.

| Item | Current tradeoff and risk | Next concrete step | Done when |
| --- | --- | --- | --- |
| Policy integration acceptance | A009 pins normalized policy and restricts overrides; the earlier K001 defect must be closed against the combined head | Independently review actual policy/default/retry/concurrency behavior and migration limits | Combined public-interface checks pass and the accepting review names the source revision |
| Durable local execution acceptance | A009 adds canonical reservations, settlement, cancellation, and conservative orphan recovery | Independently verify restart/failure/recovery evidence; preserve charges and unknown fields | K002 closure names the tested combined head; external/manual usage remains explicitly unmeasured |
| External execution and isolation | Owned local elapsed time does not measure provider usage or isolate arbitrary commands | Define a separately authorized adapter and external containment before expanding use | Actual provider/worker usage and ownership controls have independent evidence; no inferred billing enforcement |
| Bounded handoff maintenance | Full evidence exceeds worker-context caps; a concise summary can become stale | Review ADR0002 and bind the concise handoff to full archive hash and state revision | Every material blocker survives review and the complete chosen file fits unchanged |
| Dependency artifact reproducibility | Exact pins and complete advisory rows do not establish hash-locked binary provenance or cover all transitive/bundled code | Define release artifacts, hashes, notices and reviewed audit scope before distribution | The actual release artifact set and its provenance are reproducible and independently checked |
| Duplicate validation logic | Report field lists and dependency checks exist in more than one module | Identify a shared standard-library contract or add compatibility checks during integration | Valid and invalid fixtures behave consistently without weakening report/review gates |
| Audit provenance | Stored evidence is structured but attested | Bind integration reviews to report digests and actual commit/test artifacts | A reviewer can trace each accepted claim to recoverable source and output |
| State evolution | The current envelope is schema version 1 without a demonstrated long-term migration path | Define migration and rollback requirements before changing persisted structure | A previous valid checkpoint is either migrated with tests or rejected with an actionable message |
| Documentation synchronization | Documentation can outlive the source it describes | Update affected procedures and status in the same accepted change; verify commands and links | Current commands match public interfaces and removed claims no longer appear in status/handoff |
| Recovery durability | A local-only worktree can disappear before remote checkpointing | Preserve reviewed integration commits on the authorized remote branch and record the revision | New sessions can recover the accepted source and evidence without inaccessible local objects |
| Native API naming | A target named runtime initially provides buffer validation only | Keep capability flags and documentation precise; version any future ABI expansion | A consumer cannot mistake an available buffer validator for available neural/GPU inference |

## Prioritization

Complete independent acceptance of the implemented local execution path before adding autonomous adapters or widening allowed spending. Conservative orphan recovery can exhaust the remaining budget; retain that evidence rather than resetting caps to continue. Keep the core usable with the Python standard library. A dependency or abstraction is justified by a demonstrated need, not by the size of the original directory plan.

Refactoring must preserve prior evidence, task identity, and event history. Do not erase failed attempts, silently reset budgets, or weaken gates to make an integration look complete. Architectural changes require rationale, independent review, and the applicable tests.

## Deferred decisions

The first trained architecture, dataset selection, image conventions, checkpoint format, operator-export coverage, Vulkan device strategy, and renderer integration are research decisions still to be supported by primary sources and experiments. Their open questions live in [Research](RESEARCH.md), with training and measurement contracts in [Training](TRAINING.md) and [Benchmarks](BENCHMARKS.md).
