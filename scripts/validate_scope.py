#!/usr/bin/env python3
"""Compare a worker commit against its registered write scope before integration."""

import argparse
import fnmatch
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys


def safe_path(value):
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        raise ValueError("Scope and change paths must be nonempty POSIX paths")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Scope and change paths must remain inside the repository")
    return path.as_posix()


def permitted(path, scopes):
    path = safe_path(path)
    normalized = [safe_path(scope) for scope in scopes]
    return any(
        scope == "."
        or scope == "**"
        or path == scope
        or path.startswith(scope + "/")
        or fnmatch.fnmatchcase(path, scope)
        for scope in normalized
    )


def resolve_commit(root, ref):
    if not isinstance(ref, str) or not ref or ref.startswith("-"):
        raise ValueError("Expected a commit or branch ref")
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    return result.stdout.strip()


def inspect(root, agent_id, base, head, registry_path=None):
    root = Path(root).resolve(strict=True)
    registry_path = registry_path or root / ".agents/config/agent_registry.yaml"
    registry = json.loads(Path(registry_path).read_text())
    task = next((task for task in registry["tasks"] if task["id"] == agent_id), None)
    if task is None:
        raise ValueError(f"Unknown assignment: {agent_id}")
    base_sha, head_sha = resolve_commit(root, base), resolve_commit(root, head)
    result = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", base_sha, head_sha, "--"],
        cwd=root,
        capture_output=True,
        timeout=10,
        check=True,
    )
    paths = [path.decode("utf-8") for path in result.stdout.split(b"\0") if path]
    violations = [path for path in paths if not permitted(path, task["scope"])]
    return {
        "assignment": agent_id,
        "base": base_sha,
        "head": head_sha,
        "changed_files": paths,
        "scope_violations": violations,
        "passed": not violations,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent_id")
    parser.add_argument("base")
    parser.add_argument("head")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = inspect(args.root, args.agent_id, args.base, args.head)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"passed": False, "error": str(exc)}))
        return 1
    print(json.dumps(result, indent=2))
    return int(not result["passed"])


if __name__ == "__main__":
    sys.exit(main())
