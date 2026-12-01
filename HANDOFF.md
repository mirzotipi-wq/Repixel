# Session handoff

## Accepted Wave 1 milestone

The [Wave 1 closeout](.agents/reports/handoffs/wave_01_closeout.md) records successful independent foundation and actual handoff/context acceptance. It supersedes earlier pending-audit wording below. Use live state for subsequent assignments and remaining resource limits.

## Current foundation

Read [Project status](PROJECT_STATUS.md), [Architecture](ARCHITECTURE.md), [Development](DEVELOPMENT.md), and the latest accepted wave handoff before continuing. The foundation includes persistent campaign state, reviewed scheduling, explicit local command execution with durable accounting, context/handoff helpers, proposal-only improvement, native CPU buffer validation, and Linux CI configuration. It does not include a trained model, reconstruction-quality evidence, temporal reconstruction, Vulkan inference, or a renderer.

This documentation refresh uses base `2489308fd91aa8060bf668903b1b1b2c649721cd` and inspected A009 adapter commit `5ed21b3e57e6950def941f574ed260e6b8ba0bd5`. The coordinator integrates and independently validates the combined tree before recording final acceptance. Existing worker reports remain immutable evidence of their own revisions.

The authorized review branch is `work/repixel-campaign`; published recovery checkpoint `be3c03f8c3ad4ec494dc9358b949445694af3a7e` is not a main-branch merge. Automatic approval review blocked direct main publication, so main remains unchanged. Historical CI outcomes are recorded with their run/commit in the [integration observations](.agents/reports/audits/coordinator-foundation-integration.md), including the governance failure when SECURITY.md was absent. The final combined audit remains a separate gate.

## Inspect and resume

From the repository root, preserve existing user changes and inspect the actual revision and state:

```bash
git status --short
git rev-parse HEAD
python3 .agents/orchestration/orchestrator.py status --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py audit --state-dir .agents/state
python3 .agents/orchestration/orchestrator.py next --state-dir .agents/state
```

`next` requires a running campaign. Use `resume --state-dir .agents/state` only when status is paused. A terminated campaign remains terminal. Missing state requires recovery investigation; initialize only a genuinely new campaign. Never erase reservations, reset usage, or recreate an empty state file merely to make scheduling possible.

Run applicable combined checks before accepting work:

```bash
python3 -m unittest discover -s .agents/tests -p 'test_*.py' -v
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 scripts/validate_repository.py
```

Package, native, security, and lint commands are in Development and the relevant assignment evidence. Preserve exact commands, exits, source revisions, and unavailable checks; do not copy worker-branch totals into a new integration result.

## Explicit local execution

For a disposable demonstration, the following creates separate state and executes one harmless local command. It does not launch an engineering agent or accept an assignment:

```bash
repixel_demo_state="$(mktemp -d -t repixel-local-demo.XXXXXX)"
python3 .agents/orchestration/orchestrator.py init --campaign-id repixel-local-demo --state-dir "$repixel_demo_state"
python3 .agents/orchestration/orchestrator.py start --state-dir "$repixel_demo_state"
python3 .agents/orchestration/orchestrator.py run-local --state-dir "$repixel_demo_state" --task-id A001 --cwd . --timeout-seconds 5 --output-limit-bytes 4096 -- python3 -c 'print("Bounded local command observed")'
python3 .agents/orchestration/orchestrator.py status --state-dir "$repixel_demo_state"
python3 .agents/orchestration/orchestrator.py audit --state-dir "$repixel_demo_state"
python3 .agents/orchestration/orchestrator.py export-state --state-dir "$repixel_demo_state" --output-dir "$repixel_demo_state/views"
```

The policy is pinned in canonical state; overrides may reduce limits, not enlarge them. Reservations survive CLI restart. Normal settlement records owned-command elapsed time including cleanup, not CPU utilization or external-worker cost. Nonzero exits, interruption, timeouts, and overruns retain evidence. Successful local execution still needs a real assignment report and distinct review.

`pause`/`terminate` persist cancellation requests for owned local runners; inspect settlement rather than assuming a control command has already killed every process. External workers and descendants that deliberately escape the process group remain their owner's responsibility. For an orphan, stop surviving descendants first, then use `recover-local --task-id ... --confirm-stopped --reason ...` as documented in Development. Recovery checks ownership/lease evidence, never signals a saved PID, and conservatively charges at least the reservation and elapsed time until confirmation. Unknown exit/timing fields stay unknown.

The adapter executes trusted argv with ordinary account permissions. It is not an OS sandbox, network/GPU restriction, authenticated agent service, or provider-billing meter. Manual/external worker usage remains unmeasured.

## Closeout and next-wave context

Finish A010's independent combined audit and the applicable checks before declaring wave 1 complete. Retain the comprehensive generated wave archive. After independent review of [ADR0002](.agents/intelligence/architectural_decisions/0002-bounded-handoff-context.md), prepare and independently review a concise `wave_NN_context.json` containing every material blocker/instruction, the full archive path/hash, and source state revision. Pass that explicit file as `prior_handoff` to `build_context`; it must fit unchanged within the existing caps. Do not truncate evidence or raise limits automatically.

The coordinator's final closeout must append exact integrated and published commits, campaign state/revision, actual reported/accepted counts, independent audit decisions, combined test/build/CI outcomes, unresolved limits, full/concise handoff hashes, and the first dependency-ready next assignment. [Next wave](NEXT_WAVE.md) defines the research entry conditions.
