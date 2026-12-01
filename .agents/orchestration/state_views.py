"""Reproducible, nonauthoritative views of one canonical campaign revision.

No view estimates graphics capability, worker identity authenticity or maturity.
Each file carries the same canonical-JSON digest and revision. Individual files
are replaced atomically; consumers must reject bundles with mismatched sources.
The versioned, self-contained JSON schemas below document the export contract.
"""

import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile

from state_store import StateError, validate_state


_COMMON_PROPERTIES = {
    "schema_version": {"const": 1},
    "authoritative": {"const": False},
    "campaign_id": {"type": "string", "minLength": 1},
    "source_state_revision": {"type": "integer", "minimum": 0},
    "source_state_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
    "source_hash_encoding": {"const": "sorted compact UTF-8 JSON, ensure_ascii=false"},
}
_RECORDS = {
    "task_registry": ("tasks", ["id", "agent_id", "wave", "status", "attempts", "accepted"]),
    "agent_status": (
        "agents",
        ["agent_id", "task_ids", "attempts_allocated", "accepted_assignments"],
    ),
    "wave_status": (
        "waves",
        ["wave", "task_ids", "accepted_task_ids", "unaccepted_task_ids", "status"],
    ),
}
VIEW_SCHEMAS = {
    kind: {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "required": [*_COMMON_PROPERTIES, "view_kind", field],
        "properties": {
            **_COMMON_PROPERTIES,
            "view_kind": {"const": kind},
            field: {"type": "array", "items": {"type": "object", "required": required}},
        },
        "additionalProperties": False,
    }
    for kind, (field, required) in _RECORDS.items()
}


def derive_state(state):
    from orchestrator import accepted, digest

    validate_state(state)
    common = {
        "schema_version": 1,
        "authoritative": False,
        "campaign_id": state["campaign_id"],
        "source_state_revision": state["revision"],
        "source_state_sha256": digest(state),
        "source_hash_encoding": "sorted compact UTF-8 JSON, ensure_ascii=false",
    }
    tasks = sorted(state["tasks"].values(), key=lambda task: task["id"])
    task_records = [{**copy.deepcopy(task), "accepted": accepted(task)} for task in tasks]
    agents = []
    for agent_id in sorted({task["agent_id"] for task in tasks}):
        assignments = [task for task in tasks if task["agent_id"] == agent_id]
        attempts = [attempt for task in assignments for attempt in task["attempts"]]
        agents.append(
            {
                "agent_id": agent_id,
                "task_ids": [task["id"] for task in assignments],
                "task_statuses": {task["id"]: task["status"] for task in assignments},
                "attempts_allocated": len(attempts),
                "observed_local_commands": sum(
                    bool(item.get("local_process_started")) for item in attempts
                ),
                "execution_reports_submitted": sum(bool(item.get("reports")) for item in attempts),
                "independent_execution_reports": sum(
                    bool(item.get("reports")) and item.get("execution_kind") == "independent_agent"
                    for item in attempts
                ),
                "accepted_assignments": sum(accepted(task) for task in assignments),
                "identity_basis": "registry identity and human attestations; not authenticated",
            }
        )
    waves = []
    for wave in sorted({task["wave"] for task in tasks}):
        assignments = [task for task in tasks if task["wave"] == wave]
        completed = [task["id"] for task in assignments if accepted(task)]
        unaccepted = [task["id"] for task in assignments if not accepted(task)]
        status = (
            "accepted"
            if not unaccepted
            else ("in_progress" if any(task["attempts"] for task in assignments) else "pending")
        )
        waves.append(
            {
                "wave": wave,
                "task_ids": [task["id"] for task in assignments],
                "accepted_task_ids": completed,
                "unaccepted_task_ids": unaccepted,
                "status": status,
            }
        )
    return {
        kind + ".json": {**common, "view_kind": kind, field: records}
        for kind, field, records in [
            ("task_registry", "tasks", task_records),
            ("agent_status", "agents", agents),
            ("wave_status", "waves", waves),
        ]
    }


def export_state(state, output_dir):
    views = derive_state(state)
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir():
        raise StateError("Export destination must be a directory")
    paths, hashes = {}, {}
    for name, document in views.items():
        content = (
            json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
            + "\n"
        ).encode()
        descriptor, temporary = tempfile.mkstemp(prefix=f".{name}.", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(descriptor, "wb") as target:
                target.write(content)
                target.flush()
                os.fsync(target.fileno())
            destination = directory / name
            os.replace(temporary, destination)
            paths[name] = str(destination.resolve())
            hashes[name] = hashlib.sha256(content).hexdigest()
        finally:
            Path(temporary).unlink(missing_ok=True)
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    common = views["task_registry.json"]
    return {
        "files": paths,
        "file_sha256": hashes,
        "source_state_revision": common["source_state_revision"],
        "source_state_sha256": common["source_state_sha256"],
        "authoritative": False,
    }
