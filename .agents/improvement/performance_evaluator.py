"""Bounded, read-only assessment of reported evidence; claims are not acceptance."""

import hashlib
import json
import math
import os
from pathlib import Path
import stat


MAX_BYTES = 1024 * 1024
MAX_REPORTS = 100


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def number(value):
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("Nonfinite numeric evidence")
        return result

    return json.loads(raw, object_pairs_hook=pairs, parse_float=number, parse_constant=number)


def confined(root, relative):
    root, relative = Path(root).resolve(), Path(relative)
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        raise ValueError("Expected a repository-relative path")
    path = root
    for part in relative.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Symlink refused: {relative}")
    return path


def read_bytes(root, relative, limit=MAX_BYTES):
    path = confined(root, relative)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError(f"Expected regular file: {relative}")
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f"Input exceeds {limit} bytes: {relative}")
    return raw


def finite_nonnegative(value):
    try:
        valid = type(value) in (int, float) and math.isfinite(value) and value >= 0
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError("Expected finite nonnegative numeric evidence")
    return value


def evaluate(root, report_dir=".agents/reports/agents", audits=()):
    """Report counts are reported observations, never verified agent executions."""
    directory = confined(root, report_dir)
    if not directory.is_dir():
        raise ValueError("Report directory is missing")
    paths = []
    for path in directory.glob("*.json"):
        paths.append(path)
        if len(paths) > MAX_REPORTS:
            raise ValueError("Report count exceeds 100")
    if len(audits) > 10:
        raise ValueError("Audit count exceeds 10")
    reports, observations, sources, identities = [], [], [], set()
    metrics = {key: [] for key in ("wall_seconds", "api_cost_usd", "tokens")}
    tests = {"structured_pass": 0, "structured_fail": 0, "unknown": 0}
    total = 0
    for path in sorted(paths):
        relative = path.relative_to(Path(root).resolve()).as_posix()
        raw = read_bytes(root, relative)
        total += len(raw)
        if total > 8 * MAX_BYTES:
            raise ValueError("Reports exceed aggregate byte limit")
        report = strict_json(raw)
        identity = report.get("agent_id") if isinstance(report, dict) else None
        if not isinstance(identity, str) or not identity or identity in identities:
            raise ValueError(f"Missing or duplicate report identity: {relative}")
        for field in ("commands_executed", "tests_executed", "test_results", "completion_evidence"):
            if field in report and not isinstance(report[field], list):
                raise ValueError(f"Expected list: {relative}#{field}")
        if not isinstance(report.get("execution_metrics", {}), dict):
            raise ValueError("Expected execution_metrics object")
        identities.add(identity)
        source = {"path": relative, "sha256": sha256(raw)}
        sources.append(source)
        for field in ("problems_encountered", "failed_approaches"):
            values = report.get(field, [])
            if not isinstance(values, list):
                raise ValueError(f"Expected list: {relative}#{field}")
            for index, value in enumerate(values):
                if isinstance(value, str) and value.strip():
                    observations.append(
                        {
                            "ref": f"{relative}#/{field}/{index}",
                            "sha256": source["sha256"],
                            "text": value,
                        }
                    )
        for value in report.get("test_results", []):
            outcome = "unknown"
            if isinstance(value, dict):
                if any(
                    type(value.get(key)) is int and value[key] > 0 for key in ("failures", "errors")
                ):
                    outcome = "structured_fail"
                elif type(value.get("exit_code")) is int:
                    outcome = "structured_pass" if value["exit_code"] == 0 else "structured_fail"
                elif (
                    all(
                        type(value.get(k)) is int and value[k] >= 0
                        for k in ("tests", "failures", "errors")
                    )
                    and value["tests"] > 0
                ):
                    outcome = (
                        "structured_fail"
                        if value["failures"] + value["errors"]
                        else "structured_pass"
                    )
            tests[outcome] += 1
        for key in metrics:
            value = report.get("execution_metrics", {}).get(key)
            if value is not None:
                metrics[key].append(finite_nonnegative(value))
        failures = report.get("failed_approaches")
        reports.append(
            {
                **source,
                "agent_id": identity,
                "reported_status": report.get("status"),
                "has_execution_evidence": bool(report.get("commands_executed"))
                and report.get("execution_kind") in ("independent_agent", "sequential_assignment"),
                "has_completion_evidence": bool(report.get("completion_evidence")),
                "failed_approach_observations": len(failures) if failures is not None else None,
            }
        )
    for relative in sorted(set(audits)):
        raw = read_bytes(root, relative)
        source = {"path": relative, "sha256": sha256(raw)}
        sources.append(source)
        for index, paragraph in enumerate(raw.decode("utf-8").split("\n\n")):
            observations.append(
                {
                    "ref": f"{relative}#paragraph-{index + 1}",
                    "sha256": source["sha256"],
                    "text": paragraph,
                }
            )
    return {
        "schema_version": 1,
        "reports": reports,
        "sources": sources,
        "report_count": len(reports),
        "observations": observations,
        "reported_execution_count": sum(r["has_execution_evidence"] for r in reports),
        "reported_completed_count": sum(r["reported_status"] == "completed" for r in reports),
        "reports_with_failed_approaches": sum(
            bool(r["failed_approach_observations"]) for r in reports
        ),
        "independently_verified_completion": None,
        "test_result_observations": tests,
        "execution_metrics": {
            key: {
                "known_reports": len(values),
                "unknown_reports": len(reports) - len(values),
                "reported_subtotal": finite_nonnegative(sum(values)) if values else None,
            }
            for key, values in metrics.items()
        },
    }
