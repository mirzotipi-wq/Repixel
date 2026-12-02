#!/usr/bin/env python3
"""Validate a worker report and render its readable counterpart without inventing evidence."""

import argparse
import json
from pathlib import Path

FIELDS = (
    "agent_id specialization objective initial_repository_state context_received "
    "problems_investigated research_conducted decisions alternatives_considered tools_used "
    "files_created files_modified implementation_details reasoning commands_executed "
    "tests_executed test_results benchmark_methodology benchmark_results problems_encountered "
    "failed_approaches limitations technical_debt next_tasks handoff_instructions "
    "next_acceptance_criteria commit_references completion_evidence status execution_kind"
).split()
ARRAY_FIELDS = set(FIELDS) - {
    "agent_id",
    "specialization",
    "objective",
    "initial_repository_state",
    "reasoning",
    "status",
    "execution_kind",
}


def validate(report):
    missing = [field for field in FIELDS if field not in report]
    if missing:
        raise ValueError(f"Missing report fields: {', '.join(missing)}")
    for field in sorted(ARRAY_FIELDS):
        if not isinstance(report[field], list):
            raise ValueError(f"{field} must be a list")
    if report["status"] not in {"completed", "partial", "blocked"}:
        raise ValueError("Invalid completion status")
    if report["execution_kind"] not in {"independent_agent", "sequential_assignment"}:
        raise ValueError("Invalid execution kind")
    if report["status"] == "completed" and not report["completion_evidence"]:
        raise ValueError("Completed assignments require supporting evidence")
    return report


def render(report):
    validate(report)
    lines = [f"# Assignment {report['agent_id']}: {report['specialization']}", ""]
    for field in FIELDS:
        value = report[field]
        lines.extend([f"## {field.replace('_', ' ').title()}", ""])
        if isinstance(value, list):
            lines.extend([f"- {item}" for item in value] or ["None recorded."])
        elif isinstance(value, dict):
            lines.extend(["```json", json.dumps(value, indent=2, ensure_ascii=False), "```"])
        else:
            lines.append(str(value))
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    args.report.with_suffix(".md").write_text(render(json.loads(args.report.read_text())))


if __name__ == "__main__":
    main()
