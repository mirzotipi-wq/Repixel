#!/usr/bin/env python3
"""Validate reports, campaign progress, required docs and Linux CI policy."""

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
PROGRESS_DOCS = ("README.md", "PROJECT_STATUS.md", "HANDOFF.md", "NEXT_WAVE.md")
PROGRESS_HEADLINE = re.compile(
    r"^\*\*(0|[1-9][0-9]{0,2})/(0|[1-9][0-9]{0,2}) assignments accepted\.\*\*(?:[ \t].*)?$",
    re.MULTILINE,
)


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


def check_progress(root):
    """Bind current public counts to accepted canonical evidence, without writing state."""
    # Use the same standard-library rules as the campaign CLI, independent of
    # --root. A fixture/source directory must not supply validator code.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/orchestration"))
    try:
        from orchestrator import accepted, audit, registry_tasks
        from state_store import load_json, validate_state
    finally:
        sys.path.pop(0)

    try:
        registry = load_json(root / ".agents/config/agent_registry.yaml")
        definitions = registry_tasks(registry)
        state = load_json(root / ".agents/state/project_state.json")
        validate_state(state)
        if len(definitions) != 100 or set(state["tasks"]) != set(definitions):
            return ["Progress: canonical state must contain the registry's 100 assignments"]
        result = audit(state)
        if not result["ok"]:
            return [f"Progress evidence: {issue}" for issue in result["issues"]]
        count = sum(accepted(task) for task in state["tasks"].values())
    except (ValueError, OSError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        return [f"Progress state/registry: {exc}"]

    errors = []
    total = len(definitions)
    for name in PROGRESS_DOCS:
        try:
            content = (root / name).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"{name}: cannot read current progress headline: {exc}")
            continue
        matches = list(PROGRESS_HEADLINE.finditer(content))
        if len(matches) != 1:
            errors.append(
                f"{name}: requires exactly one line beginning '**N/100 assignments accepted.**'"
            )
        elif tuple(map(int, matches[0].groups())) != (count, total):
            errors.append(
                f"{name}: progress {matches[0][1]}/{matches[0][2]} differs from "
                f"canonical independently accepted {count}/{total}"
            )
    return errors


def _workflow_policy_fields(content):
    """Read the repository's deliberately narrow workflow policy subset.

    This is not a general YAML parser. Root keys, two-space job IDs and
    four-space job keys must be unquoted plain mapping keys. Jobs and root
    concurrency must be block mappings; duplicates, merges, aliases and flow
    maps at these policy levels, tabs in indentation and multiple documents
    fail closed here.
    Nested steps/data and literal/folded script bodies are not policy fields.
    Runner and timeout expressions/arrays are rejected by check_workflows.
    """
    roots, jobs, concurrency = {}, {}, {}
    section, current_job, block_indent = None, None, None
    key_pattern = re.compile(r"([A-Za-z_][A-Za-z0-9_-]*):(?:\s+(.*))?$")
    for number, raw in enumerate(content.splitlines(), 1):
        line = raw.lstrip(" ")
        indent = len(raw) - len(line)
        if not line or line.startswith("#"):
            continue
        if block_indent is not None and indent > block_indent:
            continue
        block_indent = None
        if line.startswith("\t"):
            raise ValueError(f"line {number}: tabs in YAML indentation are unsupported")
        # Only policy literals are interpreted; trailing comments are accepted.
        value_line = re.split(r"\s+#", line, maxsplit=1)[0].rstrip()
        if re.search(r":\s*[|>][1-9+-]*$", value_line):
            block_indent = indent
        if indent == 0:
            match = key_pattern.fullmatch(value_line)
            if not match or match[1] in roots:
                raise ValueError(f"line {number}: unsupported or duplicate root mapping key")
            section, value = match[1], match[2] or ""
            roots[section] = value
            current_job = None
            if section in {"jobs", "concurrency"} and value:
                raise ValueError(f"{section} must be a literal block mapping")
        elif section == "jobs":
            if indent == 2:
                match = key_pattern.fullmatch(value_line)
                if not match or match[2] or match[1] in jobs:
                    raise ValueError(f"line {number}: unsupported or duplicate job definition")
                current_job = match[1]
                jobs[current_job] = {}
            elif indent == 4 and current_job is not None:
                match = key_pattern.fullmatch(value_line)
                if not match or match[1] in jobs[current_job]:
                    raise ValueError(f"{current_job}: unsupported or duplicate job mapping key")
                jobs[current_job][match[1]] = match[2] or ""
            elif indent < 4 or current_job is None:
                raise ValueError(f"line {number}: unsupported job indentation")
        elif section == "concurrency":
            match = key_pattern.fullmatch(value_line)
            if indent != 2 or not match or match[1] in concurrency:
                raise ValueError(f"line {number}: unsupported or duplicate concurrency field")
            concurrency[match[1]] = match[2] or ""
    if not jobs:
        raise ValueError("jobs must contain at least one literal job mapping")
    return jobs, concurrency


def check_workflows(root):
    errors = []
    paths = sorted((root / ".github/workflows").glob("*.y*ml"))
    if not paths:
        return ["No GitHub workflows configured"]
    for path in paths:
        try:
            content = path.read_text()
            jobs, concurrency = _workflow_policy_fields(content)
        except (OSError, ValueError) as exc:
            errors.append(f"{path.name}: {exc}")
            continue
        for name, fields in jobs.items():
            if fields.get("runs-on") not in {
                "ubuntu-24.04",
                "'ubuntu-24.04'",
                '"ubuntu-24.04"',
            }:
                errors.append(f"{path.name}/{name}: runner must be literal ubuntu-24.04")
            timeout = fields.get("timeout-minutes", "")
            if not re.fullmatch(r"[1-9][0-9]*", timeout):
                errors.append(f"{path.name}/{name}: missing positive literal job timeout")
        group = concurrency.get("group", "")
        if not group or group.startswith(("*", "&", "|", ">", "{", "[")):
            errors.append(f"{path.name}: missing literal concurrency group")
        if concurrency.get("cancel-in-progress") != "true":
            errors.append(f"{path.name}: superseded runs are not cancelled")
        if re.search(r"pull_request_target|workflow_run|repository_dispatch", content):
            errors.append(f"{path.name}: privileged/recursive trigger requires review")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "section",
        nargs="?",
        choices=["all", "reports", "docs", "progress", "workflows"],
        default="all",
    )
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    checks = {
        "reports": check_reports,
        "docs": check_docs,
        "progress": check_progress,
        "workflows": check_workflows,
    }
    chosen = checks.values() if args.section == "all" else [checks[args.section]]
    errors = [error for check in chosen for error in check(args.root)]
    print(json.dumps({"passed": not errors, "errors": errors}, indent=2))
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
