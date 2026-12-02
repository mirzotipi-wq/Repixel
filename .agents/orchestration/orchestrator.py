#!/usr/bin/env python3
"""Inspect and operate an evidence-based engineering campaign without agent APIs.

Examples (global options may precede or follow a subcommand)::

    python .agents/orchestration/orchestrator.py init --campaign-id campaign-001
    python .agents/orchestration/orchestrator.py start
    python .agents/orchestration/orchestrator.py next --claim
    python .agents/orchestration/orchestrator.py record-report --task-id A001 \
        --report .agents/reports/agents/001.json --review-file review.json

``next --claim`` reserves assignments; it does not execute or count agents.
External workers explicitly attest execution with ``start --task-id ...
--execution-kind ...`` or supply their actual report. Historical reports use
``record-report --import``; unknown execution times stay unknown. Approval
requires a distinct reviewer, evidence, and testing or an explicit documented
verification alternative. Only the explicit ``run-local`` command launches a
bounded local argument vector. It never launches agents or approves an assignment.
"""

from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from state_store import StateError, StateStore, TASK_STATUSES, load_json, validate_state
from budget_manager import BudgetExceeded, PersistentBudget, bounded_override, campaign_policy


REPORT_FIELDS = (
    "agent_id specialization objective initial_repository_state context_received "
    "problems_investigated research_conducted decisions alternatives_considered tools_used "
    "files_created files_modified implementation_details reasoning commands_executed "
    "tests_executed test_results benchmark_methodology benchmark_results problems_encountered "
    "failed_approaches limitations technical_debt next_tasks handoff_instructions "
    "next_acceptance_criteria commit_references completion_evidence status execution_kind"
).split()
REPORT_ARRAY_FIELDS = set(REPORT_FIELDS) - {
    "agent_id",
    "specialization",
    "objective",
    "initial_repository_state",
    "reasoning",
    "status",
    "execution_kind",
}
EXECUTION_KINDS = {"independent_agent", "sequential_assignment"}
RETRYABLE = {"pending", "partial", "failed", "blocked"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def identity(value) -> str:
    value = str(value).strip().upper()
    return str(int(value.removeprefix("A"))) if re.fullmatch(r"A?\d+", value) else value


def nonempty(value) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return bool(value) and all(nonempty(item) for item in value)
    if isinstance(value, dict):
        return bool(value)
    return False


def digest(document: dict) -> str:
    return hashlib.sha256(
        json.dumps(
            document,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def validate_dependencies(tasks: dict) -> None:
    """Bootstrap graph checks remain available before optional helpers are integrated."""
    visited, active = set(), set()

    def visit(task_id):
        if task_id in active:
            raise StateError(f"Dependency cycle at {task_id}")
        if task_id in visited:
            return
        active.add(task_id)
        dependencies = tasks[task_id].get("dependencies")
        if not isinstance(dependencies, list) or any(not isinstance(d, str) for d in dependencies):
            raise StateError(f"Dependencies must be a list of task IDs: {task_id}")
        if len(set(dependencies)) != len(dependencies):
            raise StateError(f"Duplicate dependency: {task_id}")
        for dependency in dependencies:
            if dependency not in tasks:
                raise StateError(f"Unknown dependency {dependency} for {task_id}")
            if tasks[dependency]["wave"] > tasks[task_id]["wave"]:
                raise StateError(f"Task depends on a later wave: {task_id}")
            visit(dependency)
        active.remove(task_id)
        visited.add(task_id)

    for task_id in tasks:
        visit(task_id)


def registry_tasks(registry: dict) -> dict:
    if not isinstance(registry, dict):
        raise StateError("Registry must be an object")
    if not isinstance(registry.get("agents"), list) or not registry["agents"]:
        raise StateError("Registry requires a nonempty agents list")
    agents = set()
    for agent in registry["agents"]:
        if not isinstance(agent, dict):
            raise StateError("Each registry agent must be an object")
        agent_id = agent.get("id", agent.get("agent_id"))
        if not isinstance(agent_id, str) or not agent_id.strip() or agent_id in agents:
            raise StateError("Agent IDs must be nonempty unique strings")
        agents.add(agent_id)
    records = registry.get("tasks")
    if not isinstance(records, list) or not records:
        raise StateError("Registry requires a nonempty tasks list")
    tasks = {}
    for raw in records:
        if not isinstance(raw, dict):
            raise StateError("Each registry task must be an object")
        task = copy.deepcopy(raw)
        task_id = task.get("id")
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", task_id):
            raise StateError("Task IDs must be nonempty safe identifiers")
        if task_id in tasks:
            raise StateError(f"Duplicate task ID: {task_id}")
        if task.get("agent_id") not in agents:
            raise StateError(f"Unknown task agent: {task_id}")
        if type(task.get("wave")) is not int or task["wave"] < 1:
            raise StateError(f"Task wave must be a positive integer: {task_id}")
        for field in ("title", "scope", "acceptance_criteria"):
            if not nonempty(task.get(field)):
                raise StateError(f"Task requires nonempty {field}: {task_id}")
        if not isinstance(task["title"], str):
            raise StateError(f"Task title must be a string: {task_id}")
        for field in ("scope", "acceptance_criteria"):
            if not isinstance(task[field], list) or not all(
                isinstance(x, str) for x in task[field]
            ):
                raise StateError(f"Task {field} must be a string list: {task_id}")
        if task.get("status", "pending") != "pending" or task.get("attempts", 0) not in (0, []):
            raise StateError("Initial registry cannot claim prior task execution; import reports")
        task.update(status="pending", attempts=[], reports=[], review=None, report=None)
        tasks[task_id] = task
    validate_dependencies(tasks)
    return tasks


def validate_report(report: dict, task: dict) -> None:
    if not isinstance(report, dict):
        raise StateError("Report must be an object")
    missing = sorted(set(REPORT_FIELDS) - report.keys())
    if missing:
        raise StateError(f"Missing report fields: {', '.join(missing)}")
    if identity(report["agent_id"]) != identity(task["agent_id"]):
        raise StateError("Report agent_id does not match assigned agent")
    if report["status"] not in {"completed", "partial", "blocked"}:
        raise StateError("Report status must be completed, partial, or blocked")
    if report["execution_kind"] not in EXECUTION_KINDS:
        raise StateError("Report must identify actual independent or sequential execution")
    for field in ("specialization", "objective", "initial_repository_state"):
        if not nonempty(report[field]):
            raise StateError(f"Report requires {field}")
    for field in sorted(REPORT_ARRAY_FIELDS):
        if not isinstance(report[field], list):
            raise StateError(f"Report {field} must be a list")
    if report["status"] == "completed" and not nonempty(report["completion_evidence"]):
        raise StateError("Completed reports require completion_evidence")


def validate_review(review: dict, task: dict, report: dict) -> None:
    if not isinstance(review, dict) or review.get("status") not in {"approved", "rejected"}:
        raise StateError("Review status must be approved or rejected")
    if not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip():
        raise StateError("Review requires a named independent reviewer")
    if identity(review["reviewer"]) in {identity(task["agent_id"]), identity(task["id"])}:
        raise StateError("Assignment authors cannot approve or independently review themselves")
    if (
        not isinstance(review.get("evidence"), list)
        or not nonempty(review["evidence"])
        or not all(isinstance(item, str) for item in review["evidence"])
    ):
        raise StateError("Review requires nonempty evidence")
    if review.get("report_sha256", digest(report)) != digest(report):
        raise StateError("Review evidence belongs to a different report snapshot")
    if review["status"] != "approved":
        return
    if report["status"] != "completed" or not nonempty(report["completion_evidence"]):
        raise StateError("Only evidenced completed reports can be approved")
    if review.get("tests_passed") is False:
        raise StateError("Failing tests block approval")
    if nonempty(report["tests_executed"]) and nonempty(report["test_results"]):
        for result in report["test_results"]:
            if isinstance(result, dict):
                if result.get("exit_code", 0) != 0 or result.get("status") in {"failed", "error"}:
                    raise StateError("Reported failing tests block approval")
    elif not (
        nonempty(review.get("tests_not_applicable"))
        and nonempty(review.get("verification_evidence"))
    ):
        raise StateError("Approval requires test evidence or explicit alternative verification")


def accepted(task: dict) -> bool:
    report, review = task.get("report"), task.get("review")
    if task.get("status") != "completed" or not report or not review:
        return False
    try:
        validate_report(report, task)
        validate_review(review, task, report)
    except (StateError, KeyError, TypeError):
        return False
    return review["status"] == "approved"


def promotion_blockers(state: dict, task: dict) -> list[str]:
    required = set(task["dependencies"])
    required.update(t["id"] for t in state["tasks"].values() if t["wave"] < task["wave"])
    return sorted(task_id for task_id in required if not accepted(state["tasks"][task_id]))


def event(state: dict, action: str, **details) -> None:
    timestamp = now()
    state["updated_at"] = timestamp
    state["events"].append(
        {
            "sequence": len(state["events"]) + 1,
            "timestamp": timestamp,
            "action": action,
            **details,
        }
    )
    unfinished = [task["wave"] for task in state["tasks"].values() if not accepted(task)]
    state["current_wave"] = min(unfinished) if unfinished else None
    if not unfinished and state["status"] == "running":
        state["status"] = "completed"


def check_campaign(state: dict, campaign_id: str | None) -> None:
    if campaign_id is not None and campaign_id != state["campaign_id"]:
        raise StateError("--campaign-id does not match stored campaign")


def get_task(state: dict, task_id: str | None) -> dict:
    if not task_id or task_id not in state["tasks"]:
        raise StateError(f"Unknown or missing task ID: {task_id}")
    return state["tasks"][task_id]


def ready(state: dict, max_parallel: int) -> list[dict]:
    if max_parallel < 1 or max_parallel > 100:
        raise StateError("max_parallel must be between 1 and 100")
    invalid = [
        task["id"]
        for task in state["tasks"].values()
        if task["status"] == "completed" and not accepted(task)
    ]
    if invalid:
        raise StateError("Completed tasks lack valid accepted evidence: " + ", ".join(invalid))
    try:
        from scheduler import ready_tasks
    except ImportError as exc:
        raise StateError("Scheduler unavailable; install the reviewed scheduling module") from exc
    return ready_tasks(
        state["tasks"], max_parallel=max_parallel, current_wave=state.get("current_wave")
    )


def begin_attempt(task: dict, *, execution_kind=None, imported=False) -> dict:
    attempt = {
        "number": len(task["attempts"]) + 1,
        "allocated_at": None if imported else now(),
        "started_at": None,
        "execution_started": False,
        "execution_kind": execution_kind,
        "status": "imported" if imported else "allocated",
        "reports": [],
        "reviews": [],
    }
    if imported:
        attempt["imported_at"] = now()
    task["attempts"].append(attempt)
    task["status"] = "running"
    task["review"] = None
    task["report"] = None
    return attempt


def claim(state: dict, task: dict, *, max_parallel: int, max_attempts: int) -> dict:
    if state["status"] != "running":
        raise StateError("Assignments can only be claimed in a running campaign")
    policy = campaign_policy(state, persist=True)
    max_parallel = bounded_override(max_parallel, policy, "max_concurrent_agents")
    max_attempts = bounded_override(max_attempts, policy, "max_attempts_per_task")
    budget = PersistentBudget(state, policy)
    budget.start_clock()
    budget.check_task_allocation(task)
    if len(task["attempts"]) >= max_attempts:
        raise StateError(f"Attempt limit reached for {task['id']}")
    if task["status"] not in RETRYABLE:
        raise StateError(f"Task cannot be claimed from {task['status']}")
    # Scheduler may select only pending tasks; retries become pending in a private copy.
    candidate = copy.deepcopy(state)
    candidate["tasks"][task["id"]]["status"] = "pending"
    for other in candidate["tasks"].values():
        if other["id"] != task["id"] and other["status"] == "pending":
            other["status"] = "blocked"
    choices = ready(candidate, max_parallel)
    if task["id"] not in {choice["id"] for choice in choices}:
        raise StateError("Task is blocked by dependencies, wave, capacity, or write scopes")
    if promotion_blockers(state, task):
        raise StateError("Task dependencies or previous wave are not independently accepted")
    attempt = begin_attempt(task)
    event(
        state,
        "assignment_allocated",
        task_id=task["id"],
        attempt=attempt["number"],
        execution_started=False,
    )
    return attempt


def record_report(state: dict, args, report: dict | None, review: dict | None) -> dict:
    if state["status"] == "terminated":
        raise StateError("Terminated campaigns cannot ingest or promote new work")
    task = get_task(state, args.task_id)
    if task["attempts"] and task["attempts"][-1].get("local_execution_active"):
        raise StateError(
            "Local execution or its orphan reservation is unresolved; finish or recover it first"
        )
    if task["status"] == "completed":
        raise StateError("Accepted tasks are immutable; create a new assignment for changes")
    if report is None:
        report = task.get("report")
        if report is None or review is None:
            raise StateError("Provide --report or a review of an existing report")
    validate_report(report, task)
    if review is not None:
        validate_review(review, task, report)
        if review["status"] == "approved":
            blockers = promotion_blockers(state, task)
            if blockers:
                raise StateError(f"Promotion blocked by unaccepted tasks: {', '.join(blockers)}")
    report_digest = digest(report)
    current = task.get("report")
    is_new = current is None or digest(current) != report_digest
    if is_new:
        local_attempt = (
            task["attempts"]
            and task["attempts"][-1].get("command_result")
            and not task["attempts"][-1]["reports"]
        )
        if task["status"] != "running" and not local_attempt:
            if not args.import_report:
                raise StateError("Report requires an allocated task, or explicit --import")
            attempt = begin_attempt(task, execution_kind=report["execution_kind"], imported=True)
        else:
            attempt = task["attempts"][-1]
        if attempt["execution_kind"] not in (None, report["execution_kind"]):
            raise StateError("Report execution kind conflicts with the attempt attestation")
        timestamp = now()
        snapshot = {
            "received_at": timestamp,
            "sha256": report_digest,
            "attempt": attempt["number"],
            "report": copy.deepcopy(report),
        }
        task["reports"].append(snapshot)
        attempt["reports"].append(report_digest)
        attempt.update(
            execution_kind=report["execution_kind"],
            execution_started=True,
            execution_evidence="human_report",
            finished_at=timestamp,
            status="reported",
        )
        # Local process timing/outcome remains in command_result even when the
        # engineering report describes a different overall assignment outcome.
        task["report"] = copy.deepcopy(report)
        task["review"] = None
        task["status"] = "awaiting_review" if report["status"] == "completed" else report["status"]
        event(
            state,
            "report_recorded",
            task_id=task["id"],
            sha256=report_digest,
            report_status=report["status"],
            imported=args.import_report,
        )
    if review is not None:
        persisted_review = copy.deepcopy(review)
        persisted_review.update(recorded_at=now(), report_sha256=report_digest)
        task["review"] = persisted_review
        task["attempts"][-1]["reviews"].append(copy.deepcopy(persisted_review))
        task["status"] = "completed" if review["status"] == "approved" else "failed"
        task["attempts"][-1]["status"] = (
            "accepted" if review["status"] == "approved" else "rejected"
        )
        event(
            state,
            "review_recorded",
            task_id=task["id"],
            reviewer=review["reviewer"],
            review_status=review["status"],
        )
    return {"task_id": task["id"], "status": task["status"], "report_sha256": report_digest}


def summary(state: dict, *, include_budget=True) -> dict:
    counts = {status: 0 for status in sorted(TASK_STATUSES)}
    for task in state["tasks"].values():
        counts[task["status"]] += 1
    reported = [
        attempt
        for task in state["tasks"].values()
        for attempt in task["attempts"]
        if attempt.get("reports") and attempt.get("execution_evidence") == "human_report"
    ]
    result = {
        "campaign_id": state["campaign_id"],
        "status": state["status"],
        "revision": state["revision"],
        "current_wave": state.get("current_wave"),
        "task_counts": counts,
        "registered_assignments": len(state["tasks"]),
        "reported_executions": len(reported),
        "reported_independent_agent_executions": sum(
            a["execution_kind"] == "independent_agent" for a in reported
        ),
        "accepted_assignments": sum(accepted(t) for t in state["tasks"].values()),
        "execution_count_basis": "Submitted human reports; allocations are not executions",
        "observed_local_commands": sum(
            bool(a.get("local_process_started"))
            for task in state["tasks"].values()
            for a in task["attempts"]
        ),
        "resource_policy": state.get("resource_policy"),
        "resource_policy_sha256": state.get("resource_policy_sha256"),
        "resource_accounting_coverage": state.get("resource_accounting_coverage", "not_adopted"),
    }
    if include_budget and "local_execution_budget" in state:
        result["local_execution_budget"] = PersistentBudget(
            state, campaign_policy(state)
        ).snapshot()
    return result


def audit(state: dict) -> dict:
    issues = []
    try:
        validate_state(state)
        validate_dependencies(state["tasks"])
    except (StateError, KeyError, TypeError) as exc:
        issues.append(str(exc))
    try:
        if "resource_policy" in state:
            policy = campaign_policy(state)
            if "local_execution_budget" in state:
                PersistentBudget(state, policy).validate()
    except (StateError, ValueError, KeyError, TypeError) as exc:
        issues.append(str(exc))
    for task in state["tasks"].values():
        task_id = task["id"]
        if task["status"] == "completed":
            if not accepted(task):
                issues.append(f"{task_id}: completed without independently verified evidence")
            elif promotion_blockers(state, task):
                issues.append(f"{task_id}: accepted before dependencies or previous wave")
        report = task.get("report")
        if report is not None:
            try:
                validate_report(report, task)
            except StateError as exc:
                issues.append(f"{task_id}: {exc}")
            snapshots = task.get("reports", [])
            if not any(s.get("sha256") == digest(report) for s in snapshots):
                issues.append(f"{task_id}: latest report lacks preserved snapshot")
            for snapshot in snapshots:
                if (
                    not isinstance(snapshot, dict)
                    or not isinstance(snapshot.get("report"), dict)
                    or snapshot.get("sha256") != digest(snapshot["report"])
                ):
                    issues.append(f"{task_id}: preserved report snapshot checksum mismatch")
        for index, attempt in enumerate(task["attempts"], 1):
            if not isinstance(attempt, dict) or attempt.get("number") != index:
                issues.append(f"{task_id}: invalid attempt sequence")
        if task["status"] == "running" and not task["attempts"]:
            issues.append(f"{task_id}: running assignment without allocation record")
    for index, item in enumerate(state["events"], 1):
        if not isinstance(item, dict) or item.get("sequence") != index:
            issues.append("Invalid event sequence")
            break
    return {
        "ok": not issues,
        "issues": issues,
        "summary": summary(state, include_budget=False),
        "limitations": [
            "Human execution and review attestations are not cryptographically verified",
            "Audit checks stored evidence, not unrerun commands or working tree content",
        ],
    }


def parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--state-dir", default=argparse.SUPPRESS)
    common.add_argument("--registry", default=argparse.SUPPRESS)
    common.add_argument("--campaign-id", default=argparse.SUPPRESS)
    common.add_argument("--resource-limits", type=Path, default=argparse.SUPPRESS)
    result = argparse.ArgumentParser(
        description=__doc__, parents=[common], formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = result.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "init", parents=[common], help="Initialize a new campaign from a JSON registry"
    )
    status = commands.add_parser("status", parents=[common], help="Inspect durable campaign status")
    status.add_argument("--full", action="store_true", help="Include full canonical state")
    start = commands.add_parser(
        "start", parents=[common], help="Start campaign or attest external execution"
    )
    start.add_argument("--task-id")
    start.add_argument("--execution-kind", choices=sorted(EXECUTION_KINDS))
    start.add_argument("--max-parallel", type=int)
    start.add_argument("--max-attempts", type=int)
    for action in ("pause", "resume", "terminate"):
        control = commands.add_parser(action, parents=[common])
        control.add_argument("--reason", default="Human requested campaign control")
    following = commands.add_parser(
        "next", parents=[common], help="List or reserve ready assignments"
    )
    following.add_argument("--claim", action="store_true")
    following.add_argument("--task-id")
    following.add_argument("--max-parallel", type=int)
    following.add_argument("--max-attempts", type=int)
    recording = commands.add_parser("record-report", parents=[common])
    recording.add_argument("--task-id", required=True)
    recording.add_argument("--report", type=Path)
    recording.add_argument("--review-file", type=Path)
    recording.add_argument("--import", dest="import_report", action="store_true")
    commands.add_parser("audit", parents=[common], help="Validate campaign evidence and invariants")
    local = commands.add_parser("run-local", parents=[common], help="Run one bounded local command")
    local.add_argument("--task-id", required=True)
    local.add_argument("--cwd", type=Path, default=Path.cwd())
    local.add_argument("--timeout-seconds", type=float)
    local.add_argument("--output-limit-bytes", type=int)
    local.add_argument("--max-parallel", type=int)
    local.add_argument("--max-attempts", type=int)
    local.add_argument("argv", nargs=argparse.REMAINDER, help="Argument vector after --")
    recovery = commands.add_parser(
        "recover-local", parents=[common], help="Recover an orphan reservation"
    )
    recovery.add_argument("--task-id", required=True)
    recovery.add_argument("--confirm-stopped", action="store_true")
    recovery.add_argument("--reason", required=True)
    exporting = commands.add_parser(
        "export-state", parents=[common], help="Write derived state views"
    )
    exporting.add_argument("--output-dir", type=Path, required=True)
    return result


def execute(args) -> tuple[dict, int]:
    for name, default in (
        ("state_dir", ".agents/state"),
        ("registry", ".agents/config/agent_registry.yaml"),
        ("campaign_id", None),
        ("resource_limits", None),
    ):
        if not hasattr(args, name):
            setattr(args, name, default)
    store = StateStore(args.state_dir)
    if args.command == "init":
        registry = load_json(args.registry)
        tasks = registry_tasks(registry)
        campaign_id = args.campaign_id or "repixel-campaign-001"
        if not campaign_id.strip():
            raise StateError("campaign_id must be nonempty")
        timestamp = now()
        state = {
            "schema_version": 1,
            "campaign_id": campaign_id,
            "status": "initialized",
            "created_at": timestamp,
            "updated_at": timestamp,
            "tasks": tasks,
            "registry_sha256": digest(registry),
            "current_wave": min(t["wave"] for t in tasks.values()),
            "events": [],
        }
        policy = campaign_policy(state, args.resource_limits, persist=True)
        PersistentBudget(state, policy)
        event(state, "campaign_initialized", registered_assignments=len(tasks), executed_agents=0)
        return summary(store.initialize(state)), 0
    if args.command == "run-local":
        from execution_adapter import run_local

        return run_local(
            store,
            args.task_id,
            args.argv[1:] if args.argv[:1] == ["--"] else args.argv,
            args.cwd,
            config_path=args.resource_limits,
            campaign_id=args.campaign_id,
            timeout_seconds=args.timeout_seconds,
            output_limit_bytes=args.output_limit_bytes,
            max_parallel=args.max_parallel,
            max_attempts=args.max_attempts,
        )
    if args.command == "recover-local":
        from execution_adapter import recover_local

        return recover_local(
            store,
            args.task_id,
            confirm_stopped=args.confirm_stopped,
            reason=args.reason,
            campaign_id=args.campaign_id,
        ), 0
    if args.command in {"status", "audit", "export-state"} or (
        args.command == "next" and not args.claim
    ):
        state = store.read()
        check_campaign(state, args.campaign_id)
        if args.command == "audit":
            result = audit(state)
            return result, 0 if result["ok"] else 1
        if args.command == "status":
            return state if args.full else summary(state), 0
        if args.command == "export-state":
            from state_views import export_state

            return export_state(state, args.output_dir), 0
        if state["status"] != "running":
            raise StateError("Campaign must be running to schedule assignments")
        policy = campaign_policy(state, args.resource_limits)
        parallel = bounded_override(args.max_parallel, policy, "max_concurrent_agents")
        bounded_override(args.max_attempts, policy, "max_attempts_per_task")
        PersistentBudget(state, policy).check()
        choices = ready(state, parallel)
        if args.task_id:
            get_task(state, args.task_id)
            choices = [task for task in choices if task["id"] == args.task_id]
        return {"assignments": choices, "claimed": False, "executed_agents": 0}, 0
    report = load_json(args.report) if args.command == "record-report" and args.report else None
    review = (
        load_json(args.review_file)
        if args.command == "record-report" and args.review_file
        else None
    )

    def mutate(state):
        check_campaign(state, args.campaign_id)
        policy = campaign_policy(state, args.resource_limits, persist=True)
        budget = PersistentBudget(state, policy)
        if state["status"] == "running":
            budget.start_clock()
        if args.command in {"start", "next"}:
            args.max_parallel = bounded_override(args.max_parallel, policy, "max_concurrent_agents")
            args.max_attempts = bounded_override(args.max_attempts, policy, "max_attempts_per_task")
        if args.command == "record-report":
            return record_report(state, args, report, review)
        if args.command == "start":
            if args.task_id:
                if state["status"] != "running":
                    raise StateError("Start the campaign before starting an assignment")
                if args.execution_kind is None:
                    raise StateError("Task start requires explicit --execution-kind attestation")
                task = get_task(state, args.task_id)
                budget.check()
                if task["status"] == "running":
                    attempt = task["attempts"][-1]
                    if attempt.get("local_run_id"):
                        raise StateError(
                            "Local execution cannot be replaced by a start attestation"
                        )
                    active = sum(
                        t["status"] in {"running", "awaiting_review"}
                        for t in state["tasks"].values()
                    )
                    if attempt["number"] > args.max_attempts or active > args.max_parallel:
                        raise StateError(
                            "Allocated attempt exceeds requested retry or concurrency cap"
                        )
                    if promotion_blockers(state, task):
                        raise StateError("Task dependencies or previous wave are not accepted")
                else:
                    attempt = claim(
                        state, task, max_parallel=args.max_parallel, max_attempts=args.max_attempts
                    )
                if attempt["execution_started"]:
                    raise StateError("Attempt has already started; record its report or terminate")
                attempt.update(
                    started_at=now(),
                    execution_started=True,
                    execution_kind=args.execution_kind,
                    status="running",
                    execution_evidence="human_start_attestation",
                )
                event(
                    state,
                    "execution_attested",
                    task_id=task["id"],
                    execution_kind=args.execution_kind,
                )
                return {"task_id": task["id"], "attempt": attempt}
            if args.execution_kind is not None:
                raise StateError("--execution-kind requires --task-id")
            if state["status"] != "initialized":
                raise StateError(
                    "Only initialized campaigns can start; paused campaigns use resume"
                )
            state["status"] = "running"
            budget.start_clock()
            event(state, "campaign_started")
        elif args.command == "pause":
            if state["status"] != "running":
                raise StateError("Only running campaigns can pause")
            state["status"] = "paused"
            from execution_adapter import request_local_cancellation

            cancelled = request_local_cancellation(state, "campaign_paused: " + args.reason)
            event(
                state,
                "campaign_paused",
                reason=args.reason,
                local_cancellation_requests=cancelled,
                note="Owned local runners poll cancellation; external workers require their owner",
            )
        elif args.command == "resume":
            if state["status"] != "paused":
                raise StateError("Only paused campaigns can resume")
            state["status"] = "running"
            event(state, "campaign_resumed", reason=args.reason)
        elif args.command == "terminate":
            if state["status"] in {"terminated", "completed"}:
                raise StateError("Campaign is already terminal")
            from execution_adapter import request_local_cancellation

            cancelled = request_local_cancellation(state, "campaign_terminated: " + args.reason)
            for task in state["tasks"].values():
                if task["status"] == "running":
                    task["status"] = "blocked"
                    task["attempts"][-1].update(
                        status="interrupted", finished_at=now(), interruption_reason=args.reason
                    )
            state["status"] = "terminated"
            event(
                state,
                "campaign_terminated",
                reason=args.reason,
                local_cancellation_requests=cancelled,
                note="Owned local runners poll cancellation; external processes require their owner",
            )
        elif args.command == "next":
            if state["status"] != "running":
                raise StateError("Campaign must be running to allocate assignments")
            choices = (
                [get_task(state, args.task_id)] if args.task_id else ready(state, args.max_parallel)
            )
            selected = []
            for choice in choices:
                task = get_task(state, choice["id"])
                attempt = claim(
                    state, task, max_parallel=args.max_parallel, max_attempts=args.max_attempts
                )
                selected.append(
                    {
                        "task_id": task["id"],
                        "agent_id": task["agent_id"],
                        "attempt": attempt["number"],
                        "scope": task["scope"],
                        "execution_started": False,
                    }
                )
            return {"assignments": selected, "claimed": True, "executed_agents": 0}
        else:
            raise StateError("Unsupported command")
        return None

    state, result = store.transaction(mutate)
    return result if result is not None else summary(state), 0


def main(argv=None) -> int:
    try:
        result, code = execute(parser().parse_args(argv))
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
        return code
    except (StateError, BudgetExceeded, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print(
            json.dumps(
                {"error": "Interrupted; inspect durable state and unresolved local reservations"}
            ),
            file=sys.stderr,
        )
        return 130


if __name__ == "__main__":
    sys.exit(main())
