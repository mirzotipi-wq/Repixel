"""Validate task dependency DAGs using only the Python standard library.

Validation describes declared assignments; it is never evidence of execution.
The returned mapping preserves input order and contains independent shallow task
copies, with ``id`` supplied from a mapping key when necessary.
"""

from collections import deque
from collections.abc import Mapping


def validate_dependencies(tasks):
    """Return an ID-to-task mapping; reject malformed, missing or cyclic edges.

    ``tasks`` is either a mapping of IDs to mappings or a list/tuple of task
    mappings. Dependencies must be an explicit list/tuple of unique task IDs.
    An omitted dependencies field means no dependencies. Validation does not
    infer ordering from IDs, agent identity, or completion status.
    """
    if isinstance(tasks, Mapping):
        entries = tasks.items()
    elif isinstance(tasks, (list, tuple)):
        entries = ((None, task) for task in tasks)
    else:
        raise ValueError("tasks must be a mapping or a list of task mappings")

    normalized = {}
    for key, task in entries:
        if not isinstance(task, Mapping):
            raise ValueError("each task must be a mapping")
        task_id = task.get("id", key)
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("each task must have a nonempty string id")
        if key is not None and key != task_id:
            raise ValueError(f"task mapping key {key!r} does not match id {task_id!r}")
        if task_id in normalized:
            raise ValueError(f"duplicate task id: {task_id}")
        dependencies = task.get("dependencies", [])
        if not isinstance(dependencies, (list, tuple)):
            raise ValueError(f"dependencies for {task_id} must be a list")
        if any(not isinstance(dep, str) or not dep for dep in dependencies):
            raise ValueError(f"dependencies for {task_id} must contain task IDs")
        if len(set(dependencies)) != len(dependencies):
            raise ValueError(f"duplicate dependency for {task_id}")
        normalized[task_id] = dict(task, id=task_id, dependencies=list(dependencies))

    followers = {task_id: [] for task_id in normalized}
    indegree = {}
    for task_id, task in normalized.items():
        indegree[task_id] = len(task["dependencies"])
        for dependency in task["dependencies"]:
            if dependency not in normalized:
                raise ValueError(f"task {task_id} has missing dependency {dependency}")
            followers[dependency].append(task_id)

    ready = deque(task_id for task_id, count in indegree.items() if count == 0)
    visited = 0
    while ready:
        task_id = ready.popleft()
        visited += 1
        for follower in followers[task_id]:
            indegree[follower] -= 1
            if indegree[follower] == 0:
                ready.append(follower)
    if visited != len(normalized):
        unresolved = sorted(task_id for task_id, count in indegree.items() if count)
        raise ValueError("dependency cycle prevents ordering: " + ", ".join(unresolved))
    return normalized
