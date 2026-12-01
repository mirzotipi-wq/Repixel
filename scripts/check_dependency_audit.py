#!/usr/bin/env python3
"""Reject incomplete or unsuccessful pip-audit JSON for exact repository pins."""

import argparse
import json
from pathlib import Path
import re
import sys

PIN = re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]*)==([A-Za-z0-9][A-Za-z0-9_.+!-]*)")
CPU_INDEX = "--index-url https://download.pytorch.org/whl/cpu"


def canonical_name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name):
        raise ValueError(f"Invalid package name: {name!r}")
    return re.sub(r"[-_.]+", "-", name).lower()


def read_pins(paths):
    """Read the supported exact-pin/include subset, including nested -r files.

    These are trusted repository files, not a general pip requirements parser.
    Unrecognized options, markers, ranges, URLs and conflicting pins fail closed.
    Only Torch's documented +cpu build suffix maps to a public advisory version.
    """
    pins, visited, active = {}, set(), set()

    def visit(path):
        path = Path(path).resolve(strict=True)
        if path in active:
            raise ValueError(f"Requirement include cycle: {path}")
        if path in visited:
            return
        active.add(path)
        for number, raw in enumerate(path.read_text().splitlines(), start=1):
            line = raw.split("#", 1)[0].strip()
            if not line or line == CPU_INDEX:
                continue
            include = re.fullmatch(r"(?:-r|--requirement)\s+(\S+)", line)
            if include:
                visit(path.parent / include.group(1))
                continue
            match = PIN.fullmatch(line)
            if match is None:
                raise ValueError(f"{path}:{number}: unsupported exact-pin syntax: {line}")
            name, version = canonical_name(match.group(1)), match.group(2)
            if name == "torch" and re.fullmatch(r"[0-9.]+\+cpu", version):
                version = version.removesuffix("+cpu")
            if name in pins and pins[name] != version:
                raise ValueError(f"Conflicting pins for {name}: {pins[name]} and {version}")
            pins[name] = version
        active.remove(path)
        visited.add(path)

    for path in paths:
        visit(path)
    if not pins:
        raise ValueError("No exact dependency pins were found")
    return pins


def check_result(report, expected):
    """Require one exact, audited, vulnerability-free row for each explicit pin."""
    if not isinstance(report, dict) or not isinstance(report.get("dependencies"), list):
        raise ValueError("Expected a pip-audit object with a dependencies array")
    errors, seen, matched = [], set(), set()
    failure_fields = {"skip_reason", "skipped", "error", "errors"}
    if failure_fields.intersection(report):
        errors.append("Audit report contains a top-level skip/error field")
    for index, row in enumerate(report["dependencies"]):
        if not isinstance(row, dict):
            errors.append(f"Dependency row {index} is not an object")
            continue
        try:
            name = canonical_name(row.get("name"))
        except ValueError as exc:
            errors.append(f"Dependency row {index}: {exc}")
            continue
        if name in seen:
            errors.append(f"Duplicate dependency row: {name}")
        seen.add(name)
        if name not in expected:
            errors.append(f"Unexpected dependency row: {name}")
            continue
        if failure_fields.intersection(row):
            errors.append(f"Skipped or errored dependency: {name}")
            continue
        if row.get("version") != expected[name]:
            errors.append(
                f"Wrong version for {name}: expected {expected[name]}, got {row.get('version')!r}"
            )
            continue
        if not isinstance(row.get("vulns"), list):
            errors.append(f"Missing or invalid vulnerability result: {name}")
            continue
        matched.add(name)
        if row["vulns"]:
            errors.append(f"Known vulnerabilities reported: {name}")
    missing = [f"{name}=={expected[name]}" for name in sorted(expected.keys() - matched)]
    return {
        "passed": not errors and not missing,
        "expected_count": len(expected),
        "reported_count": len(report["dependencies"]),
        "matched_count": len(matched),
        "missing": missing,
        "errors": errors,
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Non-finite JSON value: {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("-r", "--requirement", action="append", required=True, type=Path)
    args = parser.parse_args()
    try:
        expected = read_pins(args.requirement)
        report = json.loads(
            args.report.read_text(), object_pairs_hook=unique_object, parse_constant=reject_constant
        )
        result = check_result(report, expected)
    except (ValueError, OSError, RecursionError) as exc:
        result = {"passed": False, "errors": [str(exc)]}
    print(json.dumps(result, indent=2))
    return int(not result["passed"])


if __name__ == "__main__":
    sys.exit(main())
