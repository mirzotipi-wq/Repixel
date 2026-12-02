# RePixel engineering contract

Read PROJECT_STATUS.md, HANDOFF.md, and the latest .agents/reports/handoffs/ document before work when available. User mission: build a Linux-only vendor-independent neural graphics upscaling research engine with a persistent auditable engineering system, 100 assignments in ten sequential waves, ten independent workers per wave as capacity permits.

## Rules

- Target Ubuntu 24.04 exclusively in CI. Never Windows/macOS runners or automatic GPU jobs.
- No invented executions, tests, benchmarks, training quality or completion. Registration is not execution. Report unavailable features honestly.
- Main is the only repository branch, as explicitly directed by the user on 2026-12-01. Commit reviewed and tested work to main; do not create or publish other branches unless the user changes this instruction. Use detached worktrees for parallel scoped assignments, then integrate their reviewed commits into main.
- The current main-only instruction supersedes branch instructions in historical prompts, reports and handoffs. Publication authorization does not reset campaign budgets or start pending assignments.
- Own only assigned file scopes; coordinate overlapping critical files. Never weaken gates for apparent success.
- Record exact commands, outcomes, limitations and evidence. CPU smoke training proves plumbing, not visual quality.
- Data and pretrained weights require source/license manifests before acquisition. No API spending or long GPU training without authorization.
- All execution must be bounded, resumable and human-stoppable. No recursive CI or autonomous commit loops.
- Policy changes require version control, independent review and passing tests before activation. Optimizers propose; they cannot silently activate policy or modify model weights.
- Each assignment writes .agents/reports/agents/NNN.json and .md. Use scripts/report_assignment.py to render JSON. Actual fields below are authoritative.
- Keep changes checkpointed in GitHub after review/tests. The initial local workspace disappeared during this session; do not rely on unpushed commits for durability.

## Report fields

Required: agent_id, specialization, objective, initial_repository_state, context_received, problems_investigated, research_conducted, decisions, alternatives_considered, tools_used, files_created, files_modified, implementation_details, reasoning, commands_executed, tests_executed, test_results, benchmark_methodology, benchmark_results, problems_encountered, failed_approaches, limitations, technical_debt, next_tasks, handoff_instructions, next_acceptance_criteria, commit_references, completion_evidence, status, execution_kind.

Every field declared as an array in .agents/schemas/report.schema.json must be a list, including benchmark_methodology and benchmark_results; use [] for none. Validate the complete report against that schema before submission. status is completed, partial or blocked. execution_kind is independent_agent only for a genuinely spawned worker, otherwise sequential_assignment. Include base commit in commit_references; the coordinator records final integration SHA separately to avoid self-reference. A completed assignment needs supporting evidence and independent acceptance.

## Implementation

Python 3.12+; reusable code in src/repixel; NumPy/Pillow for lightweight references and optional PyTorch for training. Orchestration must run with the standard library alone; JSON-compatible .yaml config avoids a mandatory YAML dependency. Tests use unittest and may run with pytest. C++17/CMake for native code. Expose actual GPU capability/fallback status.

Workers commit scoped changes locally and send SHA, tests, limitations and report path. The coordinator owns campaign-state integration. An executed campaign is not a production maturity claim. Protect only task-owned temporary directories; inspect cleanup paths before destructive operations.
