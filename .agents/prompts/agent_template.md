# Assignment {{task_id}} — {{specialization}}

Objective: {{objective}}

Permitted modification scope: {{scope}}

Acceptance criteria: {{acceptance_criteria}}

Dependencies and review evidence: {{dependency_evidence}}

Context package: {{context_path}}

Prior handoff and SHA256: {{prior_handoff_path}} / {{prior_handoff_sha256}}

Main is the only branch. Work in the coordinator-assigned detached worktree, or
on main only with exclusive coordinator-granted write ownership. Read the current
AGENTS.md and the historical handoff; current user instructions take precedence.
Inspect existing implementation before editing and modify only permitted scope.
Coordinate cross-scope defects. Make concrete, bounded changes and meaningful
behavior tests. Preserve exact commands, exit codes, actual results and limits.
Planned experiments, placeholders, absent devices and skipped tests are never
successful execution evidence.

Write .agents/reports/agents/{{agent_id}}.json using every AGENTS.md report field;
render Markdown using scripts/report_assignment.py. Use [] for inapplicable
facts. Record the base commit; the coordinator records the final commit separately.
Use completed, partial or blocked based on evidence. execution_kind is
independent_agent only for a genuinely spawned worker, otherwise sequential_assignment.

Commit scoped changes locally and return SHA, exact tests, unresolved items and
handoff instructions. A report alone does not approve a task: distinct review and
coordinator acceptance are required before its dependents can advance.
