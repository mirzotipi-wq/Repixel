# Technical debt

This register separates deliberate foundation tradeoffs from future product features. Spatial and temporal reconstruction are planned work; their absence is not disguised as a minor cleanup task.

| Item | Current tradeoff and risk | Next concrete step | Done when |
| --- | --- | --- | --- |
| Policy wiring | CLI defaults and separately loaded configuration can diverge; see K001 | Unify policy loading and bounded overrides in the public operation path | Retry, concurrency, and resource-policy tests exercise the same values used by real execution |
| Durable execution accounting | BudgetManager supports local accounting but its snapshot is not a cross-process transaction | Persist reservations and reconcile interrupted commands without losing consumed resources | Restart, concurrent allocation, cancellation, and overrun tests pass against canonical state |
| Duplicate validation logic | Report field lists and dependency checks exist in more than one module | Identify a shared standard-library contract or add compatibility checks during integration | Valid and invalid fixtures behave consistently without weakening report/review gates |
| Audit provenance | Stored evidence is structured but attested | Bind integration reviews to report digests and actual commit/test artifacts | A reviewer can trace each accepted claim to recoverable source and output |
| State evolution | The current envelope is schema version 1 without a demonstrated long-term migration path | Define migration and rollback requirements before changing persisted structure | A previous valid checkpoint is either migrated with tests or rejected with an actionable message |
| Documentation synchronization | Documentation can outlive the source it describes | Update affected procedures and status in the same accepted change; verify commands and links | Current commands match public interfaces and removed claims no longer appear in status/handoff |
| Recovery durability | A local-only worktree can disappear before remote checkpointing | Preserve reviewed integration commits on the authorized remote branch and record the revision | New sessions can recover the accepted source and evidence without inaccessible local objects |
| Native API naming | A target named runtime initially provides buffer validation only | Keep capability flags and documentation precise; version any future ABI expansion | A consumer cannot mistake an available buffer validator for available neural/GPU inference |

## Prioritization

Resolve execution-policy and recovery-accounting gaps before adding autonomous adapters or widening allowed spending. Keep the core usable with the Python standard library. A dependency or abstraction is justified by a demonstrated need, not by the size of the original directory plan.

Refactoring must preserve prior evidence, task identity, and event history. Do not erase failed attempts, silently reset budgets, or weaken gates to make an integration look complete. Architectural changes require rationale, independent review, and the applicable tests.

## Deferred decisions

The first trained architecture, dataset selection, image conventions, checkpoint format, operator-export coverage, Vulkan device strategy, and renderer integration are research decisions still to be supported by primary sources and experiments. Their open questions live in [Research](RESEARCH.md), with training and measurement contracts in [Training](TRAINING.md) and [Benchmarks](BENCHMARKS.md).
