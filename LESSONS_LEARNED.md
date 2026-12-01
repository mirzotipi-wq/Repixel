# Lessons learned

Record observations with evidence and distinguish them from explanations. These lessons come from the inspected foundation source, actual assignment records, and the documented recovery incident. They do not establish conclusions about model quality.

## Registration, execution, and acceptance need separate records

The registry can contain 100 identities before any worker runs. A task claim also does not execute a worker. [The campaign CLI](.agents/orchestration/orchestrator.py) explicitly separates allocation, execution attestation, submitted reports, and independent acceptance. Preserve those distinctions in status displays, handoffs, and future adapters. Never infer executed-agent counts from a registry length or report filename alone.

## Verify the complete execution path and preserve its limits

The original separate scheduler, dispatcher, and in-process budget utilities did not enforce durable campaign-wide execution. A009 adds an explicit local adapter with pinned policy, persisted reservations, actual command results, cancellation, and conservative recovery. Its combined acceptance must test those joins. Owned local command accounting still does not meter external workers, authenticate identities, enforce provider billing, or sandbox arbitrary programs. Keep those limits visible when describing the new implementation.

## A recoverable checkpoint must exist outside a disposable worktree

The task repository and initial worktrees disappeared during a command-server failure. The cause remains unknown. The [incident record](.agents/reports/audits/workspace_recovery.md) records recovery from retained source inputs and new verification. Preserve reviewed commits on the authorized remote branch promptly; local hashes alone are insufficient recovery evidence. Keep historical failed or lost references clearly labeled rather than pretending they are still retrievable.

## Process-timeout tests need observable synchronization

The incident record describes a pre-recovery test that expected SIGKILL after a 50 ms timeout but observed SIGTERM. Interpreter startup could consume the window before the child installed its signal handler. A test of shutdown escalation should establish that the child reached the intended state, then exercise the timeout. This observation does not establish the cause of workspace loss.

## Capability, correctness, quality, and performance are different claims

A package import proves an import under the tested environment. A C buffer check proves its tested contract. CPU smoke training would prove only limited training plumbing. None establishes a trained upscaler, temporal stability, vendor compatibility, or real-time performance. Promote each claim using its own source, protocol, hardware/data evidence, and review.

## Documentation should carry decisions and continuation instructions

A useful handoff explains the actual architecture, accepted commit, failed attempts, unresolved blockers, and next executable check. It should not merely repeat the original 100-task plan. Status must come from the state/report ledger, while stable docs explain how to interpret it. Each subsequent assignment should update the relevant lesson when new evidence changes it.

## Successful audit exit does not prove complete coverage

[A008's retained findings and A006's correction](.agents/reports/audits/A006-dependency-audit-followup.md) show an advisory run that exited successfully while omitting nested requirements. The guard now checks exact expected names and versions and rejects skipped, missing, unexpected, malformed, or vulnerable rows. Preserve both the original incomplete result and the complete observed result; a complete dated scan is not a permanent security certification.

## Keep complete evidence without overflowing worker context

The comprehensive wave archive exceeded the existing context allowance. [ADR0002](.agents/intelligence/architectural_decisions/0002-bounded-handoff-context.md) proposes a separately reviewed concise handoff linked by archive hash and state revision. The selected context must fit in full under unchanged caps. If it is stale or omits a material blocker, revise it through review rather than silently truncating evidence or enlarging limits.

## Attribute checks to the revision that ran

Worker-branch suites, earlier hosted jobs, and final combined validation answer different questions. A historical native or Python pass does not certify later adapter/security changes. Preserve exact run and commit bindings, report unavailable checks explicitly, and keep canonical acceptance separate from an author's completed report.

## Review numeric examples as well as executable fixtures

[A013 independent review](.agents/reports/audits/A013-integration-corrections.json) found that all original operator checks passed while one far-edge prose example contradicted the correct half-pixel equation. The correction preserved the authored report and added exact tail-coordinate checks at both scales. Review every displayed example and comparison denominator; passing a nearby test does not validate untested prose.

## Acceptance controls successor allocation

The [execution ledger](.agents/reports/execution_log.jsonl) records a capacity rejection after completed runtime workers still occupied canonical slots while awaiting review. Successor workers paused; the coordinator independently accepted the finished reports, then started the successors through the unchanged gate. Future dispatch should check both runtime availability and canonical readiness before spawning. This is a recorded operational lesson; no scheduling limits or protected policy were changed.
