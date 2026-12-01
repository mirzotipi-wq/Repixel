# Lessons learned

Record observations with evidence and distinguish them from explanations. These lessons come from the inspected foundation source, actual assignment records, and the documented recovery incident. They do not establish conclusions about model quality.

## Registration, execution, and acceptance need separate records

The registry can contain 100 identities before any worker runs. A task claim also does not execute a worker. [The campaign CLI](.agents/orchestration/orchestrator.py) explicitly separates allocation, execution attestation, submitted reports, and independent acceptance. Preserve those distinctions in status displays, handoffs, and future adapters. Never infer executed-agent counts from a registry length or report filename alone.

## Local code utilities are not an integrated autonomous service

The scheduler, subprocess dispatcher, and BudgetManager have useful focused contracts. Their presence does not automatically persist budgets, connect a provider, run a campaign, or enforce remote billing. Document each interface and test the path actually used by the coordinator. Future integration must prove the joins, including restart and cancellation.

## A recoverable checkpoint must exist outside a disposable worktree

The task repository and initial worktrees disappeared during a command-server failure. The cause remains unknown. The [incident record](.agents/reports/audits/workspace_recovery.md) records recovery from retained source inputs and new verification. Preserve reviewed commits on the authorized remote branch promptly; local hashes alone are insufficient recovery evidence. Keep historical failed or lost references clearly labeled rather than pretending they are still retrievable.

## Process-timeout tests need observable synchronization

The incident record describes a pre-recovery test that expected SIGKILL after a 50 ms timeout but observed SIGTERM. Interpreter startup could consume the window before the child installed its signal handler. A test of shutdown escalation should establish that the child reached the intended state, then exercise the timeout. This observation does not establish the cause of workspace loss.

## Capability, correctness, quality, and performance are different claims

A package import proves an import under the tested environment. A C buffer check proves its tested contract. CPU smoke training would prove only limited training plumbing. None establishes a trained upscaler, temporal stability, vendor compatibility, or real-time performance. Promote each claim using its own source, protocol, hardware/data evidence, and review.

## Documentation should carry decisions and continuation instructions

A useful handoff explains the actual architecture, accepted commit, failed attempts, unresolved blockers, and next executable check. It should not merely repeat the original 100-task plan. Status must come from the state/report ledger, while stable docs explain how to interpret it. Each subsequent assignment should update the relevant lesson when new evidence changes it.
