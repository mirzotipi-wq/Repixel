"""Evidence-based wave handoffs: inspect and record, never fabricate execution."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import uuid

from context_builder import ContextError, _read_bounded_file
from state_store import MAX_JSON_BYTES


REPORT_FIELDS = (
    "agent_id specialization objective initial_repository_state context_received "
    "problems_investigated research_conducted decisions alternatives_considered tools_used "
    "files_created files_modified implementation_details reasoning commands_executed "
    "tests_executed test_results benchmark_methodology benchmark_results problems_encountered "
    "failed_approaches limitations technical_debt next_tasks handoff_instructions "
    "next_acceptance_criteria commit_references completion_evidence status execution_kind"
).split()


def _report_digest(report):
    return hashlib.sha256(
        json.dumps(report, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def _identity(value):
    value = value.strip().upper() if isinstance(value, str) else ""
    return str(int(value.removeprefix("A"))) if re.fullmatch(r"A?\d+", value) else value


class WaveBlocked(ValueError):
    """A wave has incomplete or unresolved evidence."""


def _load(root, name, limit=4194304):
    raw, truncated = _read_bounded_file(root, name, limit)
    if truncated:
        raise ValueError(f"JSON source exceeds read limit: {name}")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError(f"JSON source must contain an object: {name}")
    return value, hashlib.sha256(raw).hexdigest()


def _evidence(value):
    return (
        isinstance(value, list)
        and bool(value)
        and all(
            (isinstance(item, str) and bool(item.strip()))
            or (isinstance(item, dict) and bool(item))
            for item in value
        )
    )


def _active_items(value):
    if value is None or value == "" or value == []:
        return []
    items = value if isinstance(value, list) else [value]
    return [
        item
        for item in items
        if not isinstance(item, dict) or item.get("status") not in {"resolved", "closed"}
    ]


def build_handoff(root, wave, state=None, registry=None):
    """Read actual state/reports. Readiness never changes task or wave status.

    Embedded report snapshots take precedence over disk reports. Historical
    problems are not necessarily unresolved: active issues use unresolved_items,
    unresolved_defects or blockers. Limitations/debt are always carried forward.
    """
    if type(wave) is not int or not 1 <= wave <= 10:
        raise ValueError("Wave must be an integer between 1 and 10")
    root = Path(root).resolve(strict=True)
    if registry is None:
        registry, _ = _load(root, ".agents/config/agent_registry.yaml")
    if not isinstance(registry, dict) or not isinstance(registry.get("tasks"), list):
        raise ValueError("Registry requires a tasks list")
    definitions = registry["tasks"]
    if any(
        not isinstance(task, dict) or not isinstance(task.get("id"), str) for task in definitions
    ):
        raise ValueError("Every task definition needs a string id")
    identifiers = [task["id"] for task in definitions]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Duplicate task ids")
    assignments = [task for task in definitions if task.get("wave") == wave]
    if not assignments:
        raise ValueError(f"Wave {wave} has no assignments")
    blockers = []
    if state is None:
        try:
            # Campaign snapshots contain all 100 reports, unlike one context
            # source. Accept the same bounded snapshot size as its writer.
            state, _ = _load(root, ".agents/state/project_state.json", limit=MAX_JSON_BYTES)
        except ContextError as exc:
            state = {}
            blockers.append({"task_id": None, "kind": "state_missing", "detail": str(exc)})
    if not isinstance(state, dict) or not isinstance(state.get("tasks", {}), dict):
        raise ValueError("State requires a tasks object")
    fields = (
        "implementation_details",
        "tests_executed",
        "test_results",
        "failed_approaches",
        "limitations",
        "technical_debt",
        "next_tasks",
        "handoff_instructions",
        "next_acceptance_criteria",
        "lessons_learned",
        "recommended_architectural_changes",
    )
    entries = []
    for definition in sorted(assignments, key=lambda item: item["id"]):
        task_id, agent_id = definition["id"], str(definition.get("agent_id", ""))
        if not re.fullmatch(r"\d{3}", agent_id):
            raise ValueError(f"Invalid agent identity for {task_id}")
        current = state.get("tasks", {}).get(task_id, {})
        if not isinstance(current, dict):
            raise ValueError(f"State task must be an object: {task_id}")
        report = current.get("report")
        source, source_hash = f"state.tasks.{task_id}.report", None
        if not isinstance(report, dict) or not report:
            source = f".agents/reports/agents/{agent_id}.json"
            try:
                report, source_hash = _load(root, source)
            except (ContextError, ValueError) as exc:
                report = {}
                blockers.append(
                    {"task_id": task_id, "kind": "report_missing_or_invalid", "detail": str(exc)}
                )
        else:
            source_hash = _report_digest(report)
        missing = sorted(set(REPORT_FIELDS) - report.keys())
        if missing:
            blockers.append(
                {
                    "task_id": task_id,
                    "kind": "report_contract",
                    "detail": "Missing report fields: " + ", ".join(missing),
                }
            )
        status = current.get("status", "pending")
        if status != "completed":
            blockers.append(
                {
                    "task_id": task_id,
                    "kind": "task_incomplete",
                    "detail": f"Authoritative status is {status!r}.",
                }
            )
        if _identity(report.get("agent_id")) != _identity(agent_id):
            blockers.append(
                {
                    "task_id": task_id,
                    "kind": "report_identity",
                    "detail": "Report identity does not match assignment.",
                }
            )
        if report.get("status") != "completed" or not _evidence(report.get("completion_evidence")):
            blockers.append(
                {
                    "task_id": task_id,
                    "kind": "report_evidence",
                    "detail": "Completed report with nonempty evidence required.",
                }
            )
        if report.get("execution_kind") not in {"independent_agent", "sequential_assignment"}:
            blockers.append(
                {
                    "task_id": task_id,
                    "kind": "execution_kind",
                    "detail": "Report must identify actual execution kind.",
                }
            )
        review = current.get("review", {})
        review = review if isinstance(review, dict) else {}
        reviewer = _identity(review.get("reviewer", ""))
        independent = bool(reviewer) and reviewer not in {_identity(agent_id), _identity(task_id)}
        review_evidence = review.get("evidence")
        valid_review_evidence = _evidence(review_evidence) and all(
            isinstance(item, str) for item in review_evidence
        )
        if review.get("status") != "approved" or not independent or not valid_review_evidence:
            blockers.append(
                {
                    "task_id": task_id,
                    "kind": "independent_review",
                    "detail": "Distinct reviewer approval with evidence required.",
                }
            )
        if review.get("report_sha256", _report_digest(report)) != _report_digest(report):
            blockers.append(
                {
                    "task_id": task_id,
                    "kind": "review_snapshot",
                    "detail": "Review evidence belongs to a different report snapshot.",
                }
            )
        results = report.get("test_results", [])
        inspected_results = results if isinstance(results, list) else []
        failing = review.get("tests_passed") is False or any(
            isinstance(result, dict)
            and (result.get("exit_code", 0) != 0 or result.get("status") in {"failed", "error"})
            for result in inspected_results
        )
        tested = _evidence(report.get("tests_executed")) and _evidence(results)
        alternative = (
            isinstance(review.get("tests_not_applicable"), str)
            and bool(review["tests_not_applicable"].strip())
            and _evidence(review.get("verification_evidence"))
        )
        if failing or not (tested or alternative):
            blockers.append(
                {
                    "task_id": task_id,
                    "kind": "test_evidence",
                    "detail": "Passing tests or explicit independent alternative verification required.",
                }
            )
        for field in ("unresolved_items", "unresolved_defects", "blockers"):
            for item in _active_items(current.get(field)) + _active_items(report.get(field)):
                blockers.append({"task_id": task_id, "kind": field, "detail": item})
        entries.append(
            {
                "id": task_id,
                "agent_id": agent_id,
                "title": definition.get("title", task_id),
                "state_status": status,
                "report_status": report.get("status", "missing"),
                "report_source": source,
                "report_sha256": source_hash,
                "execution_kind": report.get("execution_kind", "unreported"),
                "completion_evidence": report.get("completion_evidence", []),
                "review": review,
                **{field: report.get(field, []) for field in fields},
            }
        )
    for field in ("unresolved_items", "unresolved_defects", "blockers"):
        for item in _active_items(state.get(field)):
            if isinstance(item, dict) and item.get("wave") not in (None, wave):
                continue
            blockers.append({"task_id": None, "kind": field, "detail": item})
    maturity = state.get("capability_matrix", {})
    if not maturity and (root / ".agents/state/capability_matrix.json").exists():
        maturity, _ = _load(root, ".agents/state/capability_matrix.json")
    architecture = {"status": "not_recorded", "source": None, "content": ""}
    if (root / "ARCHITECTURE.md").exists():
        raw, truncated = _read_bounded_file(root, "ARCHITECTURE.md", 16384)
        architecture = {
            "status": "snapshot",
            "source": "ARCHITECTURE.md",
            "content": raw.decode("utf-8", errors="replace"),
            "truncated": truncated,
            "included_sha256": hashlib.sha256(raw).hexdigest(),
        }
    next_tasks = [
        {
            key: task[key]
            for key in (
                "id",
                "agent_id",
                "title",
                "objective",
                "scope",
                "dependencies",
                "acceptance_criteria",
            )
            if key in task
        }
        for task in sorted(definitions, key=lambda item: item["id"])
        if task.get("wave") == wave + 1
    ]

    def collect(field):
        return [
            {"agent_id": entry["agent_id"], "items": entry[field]}
            for entry in entries
            if entry[field]
        ]

    top_level = sorted(root.iterdir(), key=lambda item: item.name)
    return {
        "schema_version": 1,
        "wave": wave,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "campaign_id": state.get("campaign_id"),
        "source_state_revision": state.get("revision"),
        "status": "blocked" if blockers else "ready_for_review",
        "ready_for_completion": not blockers,
        "completion_semantics": "Readiness only; this does not change task or wave state.",
        "blockers": blockers,
        "tasks": entries,
        "completed": [item["id"] for item in entries if item["state_status"] == "completed"],
        "partially_completed": [
            item["id"]
            for item in entries
            if item["state_status"] in {"partial", "awaiting_review", "running"}
        ],
        "attempted_unsuccessfully": collect("failed_approaches"),
        "current_architecture": architecture,
        "repository_structure": [
            item.name + ("/" if item.is_dir() else "") for item in top_level[:100]
        ],
        "repository_structure_truncated": len(top_level) > 100,
        "build_and_test_status": [
            {
                "agent_id": item["agent_id"],
                "tests_executed": item["tests_executed"],
                "test_results": item["test_results"],
            }
            for item in entries
        ],
        "project_maturity": maturity or {"status": "not_assessed"},
        "new_engineering_requirements": collect("next_tasks"),
        "unresolved_defects": blockers,
        "performance_limitations": collect("limitations"),
        "dependency_relationships": {
            item["id"]: item.get("dependencies", []) for item in assignments
        },
        "risks_and_technical_debt": collect("technical_debt"),
        "lessons_learned": collect("lessons_learned"),
        "recommended_architectural_changes": collect("recommended_architectural_changes"),
        "next_wave_plan_requires_review": True,
        "next_wave_plan_basis": "Reconcile pending definitions with carry-forward findings before dispatch.",
        "prioritized_next_assignments": next_tasks,
        "carry_forward_instructions": collect("handoff_instructions"),
        "required_tests_and_acceptance": collect("next_acceptance_criteria"),
    }


def require_wave_complete(*args, **kwargs):
    """Return readiness evidence or raise. Never mark a wave complete."""
    result = build_handoff(*args, **kwargs)
    if not result["ready_for_completion"]:
        raise WaveBlocked(f"Wave {result['wave']} has {len(result['blockers'])} unresolved gates")
    return result


def render_handoff(handoff):
    lines = [
        f"# Wave {handoff['wave']:02d} handoff",
        "",
        f"Status: **{handoff['status']}**. {handoff['completion_semantics']}",
        "",
    ]
    for key, value in handoff.items():
        if key in {"schema_version", "wave", "status", "completion_semantics"}:
            continue
        lines.extend([f"## {key.replace('_', ' ').title()}", ""])
        if isinstance(value, (dict, list)):
            lines.extend(["```json", json.dumps(value, indent=2, ensure_ascii=False), "```"])
        else:
            lines.append(str(value))
        lines.append("")
    return "\n".join(lines)


def write_handoff(root, wave, state=None, registry=None):
    """Write each representation atomically through repository-confined dirfds."""
    root = Path(root).resolve(strict=True)
    handoff = build_handoff(root, wave, state=state, registry=registry)
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    descriptors = [directory]
    try:
        for component in (".agents", "reports", "handoffs"):
            try:
                os.mkdir(component, mode=0o755, dir_fd=directory)
            except FileExistsError:
                pass
            directory = os.open(
                component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory
            )
            descriptors.append(directory)
        for suffix, content in [
            ("json", json.dumps(handoff, indent=2, ensure_ascii=False) + "\n"),
            ("md", render_handoff(handoff)),
        ]:
            name = f"wave_{wave:02d}.{suffix}"
            temporary = f".{name}.{uuid.uuid4().hex}.tmp"
            descriptor = os.open(
                temporary,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600,
                dir_fd=directory,
            )
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                    output.write(content)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(temporary, name, src_dir_fd=directory, dst_dir_fd=directory)
                os.fsync(directory)
            finally:
                try:
                    os.unlink(temporary, dir_fd=directory)
                except FileNotFoundError:
                    pass
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)
    return {
        "json_path": f".agents/reports/handoffs/wave_{wave:02d}.json",
        "markdown_path": f".agents/reports/handoffs/wave_{wave:02d}.md",
        "handoff": handoff,
    }
