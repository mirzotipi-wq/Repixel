"""Durable, Linux-only storage for one authoritative campaign snapshot.

All readers and writers cooperate on a separate flock file. A mutation sees a
private copy and is committed only after validation and JSON serialization.
Replacement is atomic; file and directory fsync make completed writes durable.
The lock file is intentionally retained so its inode cannot change under waiters.
"""

from __future__ import annotations

import copy
import fcntl
import json
import math
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
from contextlib import contextmanager
from typing import Callable, TypeVar


class StateError(ValueError):
    """Invalid state, unsuccessful mutation, or unavailable campaign storage."""


T = TypeVar("T")
MAX_JSON_BYTES = 32 * 1024 * 1024
CAMPAIGN_STATUSES = {"initialized", "running", "paused", "terminated", "completed"}
TASK_STATUSES = {
    "pending",
    "running",
    "awaiting_review",
    "completed",
    "partial",
    "failed",
    "blocked",
}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise StateError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise StateError(f"Nonfinite JSON number: {value}")


def _finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise StateError("Nonfinite JSON number")
    return result


def load_json(path: str | Path, *, max_bytes: int = MAX_JSON_BYTES):
    """Read bounded strict JSON from a regular file, rejecting a final symlink.

    Nonblocking open is necessary before the descriptor type check: opening a
    FIFO with ordinary ``open`` could otherwise wait forever for a writer.
    The descriptor check, rather than a path precheck, also closes the swap race.
    """
    if type(max_bytes) is not int or max_bytes <= 0:
        raise StateError("max_bytes must be a positive integer")
    path = Path(path)
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise StateError(f"JSON source must be a regular file: {path}")
            chunks, remaining = [], max_bytes + 1
            while remaining:
                chunk = os.read(descriptor, min(65536, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            raw = b"".join(chunks)
        finally:
            os.close(descriptor)
        if len(raw) > max_bytes:
            raise StateError(f"JSON input exceeds {max_bytes} bytes: {path}")
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_float=_finite_float,
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise StateError(f"Cannot read JSON from {path}: {exc}") from exc


def validate_state(state: dict) -> None:
    """Validate the durable envelope, independent of optional orchestration code."""
    if not isinstance(state, dict) or type(state.get("schema_version")) is not int:
        raise StateError("State must be an object with integer schema_version")
    if state["schema_version"] != 1:
        raise StateError("Unsupported state schema_version")
    if not isinstance(state.get("campaign_id"), str) or not state["campaign_id"].strip():
        raise StateError("State requires a nonempty campaign_id")
    if state.get("status") not in CAMPAIGN_STATUSES:
        raise StateError("Invalid campaign status")
    revision = state.get("revision", 0)
    if type(revision) is not int or revision < 0:
        raise StateError("State revision must be a nonnegative integer")
    tasks = state.get("tasks")
    if not isinstance(tasks, dict) or not tasks:
        raise StateError("State requires a nonempty tasks mapping")
    for task_id, task in tasks.items():
        if not isinstance(task, dict) or task.get("id") != task_id:
            raise StateError(f"Task key/id mismatch: {task_id}")
        if task.get("status") not in TASK_STATUSES:
            raise StateError(f"Invalid task status: {task_id}")
        if not isinstance(task.get("attempts"), list):
            raise StateError(f"Task attempts must be an append-only list: {task_id}")
    if not isinstance(state.get("events"), list):
        raise StateError("State events must be a list")


class StateStore:
    """Serialize campaign mutations using a bounded advisory Linux lock."""

    def __init__(
        self,
        state_dir: str | Path,
        *,
        lock_timeout: float = 5.0,
        validator: Callable[[dict], None] = validate_state,
    ):
        if not sys.platform.startswith("linux"):
            raise StateError("Campaign storage supports Linux only")
        if not math.isfinite(lock_timeout) or lock_timeout < 0:
            raise StateError("lock_timeout must be a finite nonnegative number")
        self.directory = Path(state_dir)
        self.path = self.directory / "project_state.json"
        self.lock_path = self.directory / ".project_state.lock"
        self.lock_timeout = lock_timeout
        self.validator = validator

    @contextmanager
    def _locked(self, *, create: bool = False):
        if create:
            self.directory.mkdir(parents=True, exist_ok=True)
        if not self.directory.is_dir():
            raise StateError(f"State directory does not exist: {self.directory}")
        descriptor = os.open(
            self.lock_path, os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600
        )
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise StateError("Campaign lock must be a regular file")
            deadline = time.monotonic() + self.lock_timeout
            while True:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError as exc:
                    if time.monotonic() >= deadline:
                        raise StateError("Timed out waiting for campaign lock") from exc
                    time.sleep(min(0.02, max(0, deadline - time.monotonic())))
            yield
        finally:
            os.close(descriptor)

    def _read_unlocked(self) -> dict:
        if self.path.is_symlink():
            raise StateError("Authoritative state must not be a symbolic link")
        state = load_json(self.path)
        self.validator(state)
        return state

    def _write_unlocked(self, state: dict) -> None:
        self.validator(state)
        try:
            payload = (
                json.dumps(state, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
                + "\n"
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise StateError(f"State is not strict JSON: {exc}") from exc
        if len(payload) > MAX_JSON_BYTES:
            raise StateError("State exceeds the maximum snapshot size")
        if self.path.is_symlink():
            raise StateError("Authoritative state must not be a symbolic link")
        descriptor, temporary = tempfile.mkstemp(
            prefix=".project_state.", suffix=".tmp", dir=self.directory
        )
        try:
            with os.fdopen(descriptor, "wb") as target:
                target.write(payload)
                target.flush()
                os.fsync(target.fileno())
            os.replace(temporary, self.path)
            directory_fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def initialize(self, state: dict) -> dict:
        """Create a new campaign without ever overwriting an existing snapshot."""
        candidate = copy.deepcopy(state)
        candidate["revision"] = 0
        self.validator(candidate)
        with self._locked(create=True):
            if self.path.exists() or self.path.is_symlink():
                raise StateError("Campaign already exists; use resume or a new state directory")
            self._write_unlocked(candidate)
        return copy.deepcopy(candidate)

    def read(self) -> dict:
        with self._locked():
            return self._read_unlocked()

    def transaction(self, operation: Callable[[dict], T]) -> tuple[dict, T]:
        """Apply a callback atomically; a raised error leaves the snapshot untouched."""
        with self._locked():
            previous = self._read_unlocked()
            candidate = copy.deepcopy(previous)
            result = operation(candidate)
            if candidate.get("campaign_id") != previous["campaign_id"]:
                raise StateError("A transaction cannot replace the campaign identity")
            candidate["revision"] = previous.get("revision", 0) + 1
            self._write_unlocked(candidate)
            return copy.deepcopy(candidate), copy.deepcopy(result)
