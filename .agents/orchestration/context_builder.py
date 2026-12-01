"""Bounded assignment context with repository-confined, provenance-bearing sources.

Tokens are ceil(compact JSON UTF-8 bytes / 4), an estimate rather than billing.
A complete prior-wave JSON handoff must fit; it is never silently truncated.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat


class ContextError(ValueError):
    """Unsafe source, missing required context or exhausted context budget."""


def _relative_path(value):
    raw = str(value)
    path = PurePosixPath(raw)
    if (
        not raw
        or raw in {".", "/"}
        or "\x00" in raw
        or "\\" in raw
        or path.is_absolute()
        or ".." in path.parts
    ):
        raise ContextError(f"Unsafe repository-relative path: {raw!r}")
    return path.as_posix()


def _read_bounded_file(root, relative, limit):
    """Confine reads with canonical paths, directory descriptors and O_NOFOLLOW."""
    name = _relative_path(relative)
    try:
        parts = (root / name).resolve(strict=True).relative_to(root).parts
    except (OSError, RuntimeError, ValueError) as exc:
        raise ContextError(f"Context path missing or escapes repository: {name}") from exc
    if not parts:
        raise ContextError(f"Not a regular file: {name}")
    descriptors = []
    try:
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        descriptors.append(directory)
        for component in parts[:-1]:
            directory = os.open(
                component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory
            )
            descriptors.append(directory)
        source = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        descriptors.append(source)
        if not stat.S_ISREG(os.fstat(source).st_mode):
            raise ContextError(f"Not a regular file: {name}")
        chunks, remaining = [], limit + 1
        while remaining:
            chunk = os.read(source, min(65536, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        value = b"".join(chunks)
        return value[:limit], len(value) > limit
    except OSError as exc:
        raise ContextError(f"Cannot safely read source: {name}") from exc
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def _decode(raw, truncated, name):
    if b"\x00" in raw:
        raise ContextError(f"Binary source rejected: {name}")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        if truncated and exc.reason == "unexpected end of data" and exc.end == len(raw):
            return raw[: exc.start].decode("utf-8")
        raise ContextError(f"Non-UTF-8 source: {name}") from exc


def _refresh_usage(package):
    budget = package["budget"]
    sources = package["files"] + ([package["prior_handoff"]] if package["prior_handoff"] else [])
    budget["content_bytes"] = sum(len(source["content"].encode("utf-8")) for source in sources)
    for _ in range(16):
        size = len(
            json.dumps(package, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode(
                "utf-8"
            )
        )
        estimate = math.ceil(size / 4)
        if budget["serialized_bytes"] == size and budget["estimated_tokens"] == estimate:
            return size
        budget.update(serialized_bytes=size, estimated_tokens=estimate)
    raise ContextError("Budget accounting did not converge")


def build_context(
    root,
    task,
    files=None,
    max_bytes=32768,
    max_tokens=8000,
    prior_handoff=None,
    max_file_bytes=8192,
    max_handoff_bytes=1048576,
):
    """Assemble selected snippets; this neither executes nor completes tasks.

    Explicit source paths must exist. When files is None, existing regular files
    in task scope are selected; directory and glob scopes are not expanded.
    """
    for name, value in [
        ("max_bytes", max_bytes),
        ("max_tokens", max_tokens),
        ("max_file_bytes", max_file_bytes),
        ("max_handoff_bytes", max_handoff_bytes),
    ]:
        if type(value) is not int or value <= 0:
            raise ContextError(f"{name} must be a positive integer")
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ContextError("Root must be a directory")
    if not isinstance(task, dict) or not isinstance(task.get("id"), str):
        raise ContextError("Task requires a string id")
    wave = task.get("wave", 1)
    if type(wave) is not int or wave < 1:
        raise ContextError("Task wave must be a positive integer")
    assignment = {
        key: task[key]
        for key in (
            "id",
            "agent_id",
            "wave",
            "title",
            "objective",
            "scope",
            "acceptance_criteria",
            "dependencies",
        )
        if key in task
    }
    package = {
        "schema_version": 1,
        "task": assignment,
        "prior_handoff": None,
        "files": [],
        "budget": {
            "max_bytes": max_bytes,
            "max_estimated_tokens": max_tokens,
            "serialized_bytes": 0,
            "content_bytes": 0,
            "estimated_tokens": 0,
            "estimate_method": "ceil(compact_json_utf8_bytes / 4)",
        },
        "omitted_file_count": 0,
    }
    cap = min(max_bytes, max_tokens * 4)
    if _refresh_usage(package) > cap:
        raise ContextError("Assignment metadata exceeds context budget")
    if prior_handoff is None and wave > 1:
        prior_handoff = f".agents/reports/handoffs/wave_{wave - 1:02d}.json"
    if prior_handoff is not None:
        name = _relative_path(prior_handoff)
        raw, oversized = _read_bounded_file(root, name, max_handoff_bytes)
        if oversized:
            raise ContextError("Prior handoff exceeds maximum source size")
        content = _decode(raw, False, name)
        try:
            handoff = json.loads(content)
        except ValueError as exc:
            raise ContextError("Prior handoff must be valid JSON") from exc
        if not isinstance(handoff, dict) or handoff.get("wave") != wave - 1:
            raise ContextError("Handoff must identify the immediately preceding wave")
        if (
            handoff.get("ready_for_completion") is not True
            or handoff.get("status") != "ready_for_review"
            or handoff.get("blockers") != []
        ):
            raise ContextError("Prior handoff contains incomplete or unresolved work")
        package["prior_handoff"] = {
            "path": name,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "content": content,
            "included_bytes": len(raw),
            "truncated": False,
        }
        if _refresh_usage(package) > cap:
            raise ContextError("Complete prior handoff and assignment exceed context budget")
    selected = []
    if files is None:
        for item in task.get("scope", []):
            name = _relative_path(item)
            if any(character in name for character in "*?["):
                continue
            candidate = root / name
            if candidate.exists() or candidate.is_symlink():
                try:
                    resolved = candidate.resolve(strict=True)
                    resolved.relative_to(root)
                except (OSError, RuntimeError, ValueError) as exc:
                    raise ContextError(f"Scope source escapes repository: {name}") from exc
                if resolved.is_file():
                    selected.append(name)
    else:
        selected = [_relative_path(item) for item in files]
    for name in dict.fromkeys(selected):
        raw, source_truncated = _read_bounded_file(root, name, max_file_bytes)
        content = _decode(raw, source_truncated, name)
        entry = {
            "path": name,
            "content": "",
            "included_bytes": 0,
            "sha256": "",
            "source_sha256": None if source_truncated else hashlib.sha256(raw).hexdigest(),
            "truncated": True,
        }
        package["files"].append(entry)
        low, high, chosen = 0, len(content), None
        while low <= high:
            count = (low + high) // 2
            encoded = content[:count].encode("utf-8")
            entry.update(
                content=content[:count],
                included_bytes=len(encoded),
                sha256=hashlib.sha256(encoded).hexdigest(),
                truncated=source_truncated or count < len(content),
            )
            if _refresh_usage(package) <= cap:
                chosen, low = count, count + 1
            else:
                high = count - 1
        if chosen is None or (chosen == 0 and content):
            package["files"].pop()
            package["omitted_file_count"] += 1
        else:
            encoded = content[:chosen].encode("utf-8")
            entry.update(
                content=content[:chosen],
                included_bytes=len(encoded),
                sha256=hashlib.sha256(encoded).hexdigest(),
                truncated=source_truncated or chosen < len(content),
            )
        if _refresh_usage(package) > cap:
            raise ContextError("Context metadata exceeds budget after omission accounting")
    _refresh_usage(package)
    return package
