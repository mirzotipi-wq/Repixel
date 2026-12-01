#!/usr/bin/env python3
"""Validate report pairs, the 100-task registry, required docs and Linux CI policy."""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from report_assignment import render, validate

REQUIRED_DOCS = (
    "README.md AGENTS.md ARCHITECTURE.md ROADMAP.md CHANGELOG.md PROJECT_STATUS.md "
    "DEVELOPMENT.md RESEARCH.md BENCHMARKS.md TRAINING.md KNOWN_ISSUES.md "
    "TECHNICAL_DEBT.md LESSONS_LEARNED.md NEXT_WAVE.md HANDOFF.md CONTRIBUTING.md SECURITY.md"
).split()


def check_reports(root):
    errors, seen = [], set()
    for path in sorted((root / ".agents/reports/agents").glob("*.json")):
        try:
            report = validate(json.loads(path.read_text()))
            identity = str(report["agent_id"]).removeprefix("A").zfill(3)
            if identity in seen or path.stem != identity:
                raise ValueError("Duplicate or filename-mismatched identity")
            if not re.fullmatch(r"\d{3}", identity) or not 1 <= int(identity) <= 100:
                raise ValueError("Identity outside campaign range")
            seen.add(identity)
            for key in (
                "commands_executed",
                "tests_executed",
                "test_results",
                "completion_evidence",
            ):
                if not isinstance(report[key], list):
                    raise ValueError(f"{key} must be a list")
            if path.with_suffix(".md").read_text().strip() != render(report).strip():
                raise ValueError("Markdown differs from JSON report")
        except (ValueError, OSError, TypeError, KeyError) as exc:
            errors.append(f"{path.relative_to(root)}: {exc}")
    try:
        data = json.loads((root / ".agents/config/agent_registry.yaml").read_text())
        tasks = data["tasks"]
        if len({item["id"] for item in tasks}) != 100 or len(tasks) != 100:
            errors.append("Registry must define 100 distinct assignments")
        if Counter(item["wave"] for item in tasks) != {n: 10 for n in range(1, 11)}:
            errors.append("Registry must define ten assignments in each of ten waves")
        if len({str(item["agent_id"]) for item in tasks}) != 100:
            errors.append("Registry task agent identities must be unique")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        errors.append(f"Registry: {exc}")
    return errors


def check_docs(root):
    return [
        f"Missing or empty required document: {name}"
        for name in REQUIRED_DOCS
        if not (root / name).is_file() or not (root / name).read_text().strip()
    ]


def check_workflows(root):
    errors = []
    paths = sorted((root / ".github/workflows").glob("*.y*ml"))
    if not paths:
        return ["No GitHub workflows configured"]
    for path in paths:
        content = path.read_text()
        labels = re.findall(r"^\s+runs-on:\s*(.*?)\s*$", content, re.MULTILINE)
        if not labels or any(label.strip("\"'") != "ubuntu-24.04" for label in labels):
            errors.append(f"{path.name}: every runner must be literal ubuntu-24.04")
        if not re.search(r"^\s*timeout-minutes:\s*\d+", content, re.MULTILINE):
            errors.append(f"{path.name}: missing bounded timeout")
        if not re.search(r"^concurrency:", content, re.MULTILINE):
            errors.append(f"{path.name}: missing concurrency control")
        if "cancel-in-progress: true" not in content:
            errors.append(f"{path.name}: superseded runs are not cancelled")
        if re.search(r"pull_request_target|workflow_run|repository_dispatch", content):
            errors.append(f"{path.name}: privileged/recursive trigger requires review")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "section", nargs="?", choices=["all", "reports", "docs", "workflows"], default="all"
    )
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    checks = {"reports": check_reports, "docs": check_docs, "workflows": check_workflows}
    chosen = checks.values() if args.section == "all" else [checks[args.section]]
    errors = [error for check in chosen for error in check(args.root)]
    print(json.dumps({"passed": not errors, "errors": errors}, indent=2))
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
