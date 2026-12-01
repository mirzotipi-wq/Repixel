# Wave {{wave}} handoff

Use wave_manager.build_handoff or write_handoff to derive the initial package
from authoritative state and real reports. Neither executes agents nor changes
campaign completion. Resolve blocking items before approval.

Record completed, partial and unsuccessful work; architecture and structure;
build/test evidence; subsystem maturity; new requirements; unresolved defects;
performance limitations; dependencies; risks/debt; lessons and architectural
recommendations.

Reconcile the next ten definitions with these findings. Provide priorities,
scoped instructions, prerequisite evidence, tests and acceptance criteria.
Review the revised plan; do not repeat obsolete tasks when evidence changes it.

Preserve source report identities and hashes. The next wave's bounded context
must contain this complete JSON handoff and SHA256. Missing, blocked, oversized
or incorrectly numbered prior handoffs must stop dispatch until an accurate,
usable handoff exists. A handoff cannot transform pending work into completed
execution without state, report and independent review evidence.
