# Architectural decision records

The canonical accepted foundation decision is [ADR 0001](../../.agents/intelligence/architectural_decisions/0001-linux-reference-first.md): use Linux reference implementations, keep orchestration independent of optional ML dependencies, and require separate evidence for quality, temporal behavior, hardware compatibility, and latency. The restored canonical record was inspected after workspace recovery; keep one version rather than inventing a second conflicting decision.

Use this directory as the discoverable index for architectural decisions. Keep one canonical copy of each decision and link it here after integration. Engineering-process decisions may remain in `.agents/intelligence/architectural_decisions/`; graphics architecture decisions may use this directory when the responsible assignment creates them.

## New decision requirements

Record an identifier, title, date, status, context, considered alternatives, chosen behavior, consequences, affected interfaces, acceptance evidence, reviewer, and any superseded decision. Separate a proposal from an accepted or implemented decision. A decision is not implemented merely because its Markdown exists.

Consequential changes include persisted state schema, resource enforcement, model/data conventions, temporal input coordinates, checkpoint formats, native ABI, and GPU fallback behavior. Explain why the choice is needed now and which test or experiment could invalidate it. Preserve prior decisions so later sessions can understand and, when justified, reverse them.

Current source boundaries are described in [Architecture](../../ARCHITECTURE.md); remaining integration work is tracked in [Technical debt](../../TECHNICAL_DEBT.md).
