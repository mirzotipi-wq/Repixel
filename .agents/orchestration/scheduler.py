"""Pure, deterministic, review-gated task selection.

This function does not claim assignments, mutate state, spawn agents, or execute
commands. A state-store caller must hold its transaction lock while selecting
and claiming tasks to prevent two callers from taking the same assignment.
"""

import re

try:
    from .conflict_resolver import scopes_conflict
    from .dependency_graph import validate_dependencies
except ImportError:  # Also usable from the repository's script-style CLI.
    from conflict_resolver import scopes_conflict
    from dependency_graph import validate_dependencies


STATUSES = {"pending", "running", "awaiting_review", "completed", "partial", "failed", "blocked"}
ACTIVE_STATUSES = {"running", "awaiting_review"}


def _identity(value):
    value = str(value).strip().upper()
    return str(int(value.removeprefix("A"))) if re.fullmatch(r"A?\d+", value) else value


def independently_approved(task):
    """Return whether a completed task carries an explicit independent review.

    The scheduler verifies the recorded structure, not the truth of review
    evidence or identity. Authentication and report validation belong to the
    state-store/review adapter.
    """
    review = task.get("review", {})
    if task.get("status") != "completed" or not isinstance(review, dict):
        return False
    reviewer = review.get("reviewer")
    evidence = review.get("evidence")
    return bool(
        review.get("status") == "approved"
        and isinstance(reviewer, str)
        and reviewer.strip()
        and _identity(reviewer)
        not in {_identity(task.get("id", "")), _identity(task.get("agent_id", ""))}
        and isinstance(evidence, list)
        and evidence
        and all(isinstance(item, str) and item.strip() for item in evidence)
    )


def ready_tasks(tasks, max_parallel=3, active_scopes=(), current_wave=None):
    """Select pending task dicts without crossing review or wave barriers.

    ``max_parallel`` is total capacity, including tasks currently running or
    awaiting review. ``active_scopes`` adds external file locks only, because
    paths cannot reveal how many external workers hold them. When external
    workers are absent from ``tasks``, the caller must subtract their count
    from ``max_parallel``. No retries or state transitions occur here.

    Missing scopes reserve the entire repository; an explicit empty list
    declares a task without file writes. Candidates are ordered by wave and ID.
    The first unfinished wave is selected unless ``current_wave`` is supplied;
    every registered task in every prior wave must have independent approval.
    """
    if isinstance(max_parallel, bool) or not isinstance(max_parallel, int) or max_parallel < 0:
        raise ValueError("max_parallel must be a nonnegative integer")
    if current_wave is not None and (
        isinstance(current_wave, bool) or not isinstance(current_wave, int) or current_wave < 1
    ):
        raise ValueError("current_wave must be a positive integer")
    task_map = validate_dependencies(tasks)
    scopes_conflict(active_scopes, [])  # Validate external declarations eagerly.
    for task in task_map.values():
        wave = task.get("wave", 1)
        if isinstance(wave, bool) or not isinstance(wave, int) or wave < 1:
            raise ValueError(f"task {task['id']} has an invalid wave")
        if task.get("status", "pending") not in STATUSES:
            raise ValueError(f"task {task['id']} has an invalid status")
        task.setdefault("status", "pending")
        task.setdefault("wave", 1)
        task.setdefault("scope", ["**"])
        scopes_conflict(task["scope"], [])

    unfinished_waves = [
        task["wave"] for task in task_map.values() if not independently_approved(task)
    ]
    if not unfinished_waves:
        return []
    wave = current_wave if current_wave is not None else min(unfinished_waves)
    if any(task["wave"] < wave and not independently_approved(task) for task in task_map.values()):
        return []

    active = [task for task in task_map.values() if task["status"] in ACTIVE_STATUSES]
    slots = max(0, max_parallel - len(active))
    selected = []
    locks = [active_scopes] + [task["scope"] for task in active]
    for task in sorted(task_map.values(), key=lambda item: (item["wave"], item["id"])):
        if len(selected) == slots:
            break
        if task["wave"] != wave or task["status"] != "pending":
            continue
        if not all(
            independently_approved(task_map[dependency]) for dependency in task["dependencies"]
        ):
            continue
        if any(scopes_conflict(task["scope"], scope) for scope in locks):
            continue
        selected.append(task)
        locks.append(task["scope"])
    return selected
