#!/usr/bin/env python3
"""One reviewed metadata correction; ordinary accepted-task immutability is unchanged.

The original nonconforming report, acceptance review and attempt remain in their
immutable archival entries. Only the current report projection is replaced by an
exact single-field list wrapping, with a new snapshot/review appended. This does
not rerun or count an assignment, change evidence values, or renew any allowance.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".agents/orchestration"))
from orchestrator import audit, digest, event, now, validate_report, validate_review  # noqa: E402
from state_store import StateError, StateStore  # noqa: E402

EXPECTED_REVISION = 69
ORIGINAL_STATE_SHA256 = "905f0475c8734ec0398150fbc0cd0b73f8b87ba1b45f97da70d81933959443c4"
ORIGINAL_REPORT_SHA256 = "5c8bc06a1565e2437f7a7ab93efed112f43d22d06d38085899c23ce3e224f8e7"
VALIDATION_SOURCES = (
    ".agents/orchestration/orchestrator.py",
    "scripts/report_assignment.py",
    "scripts/validate_repository.py",
)


def correct(state, report, review, migration_review, *, implementation_sha256, source_hashes):
    """Validate the exact lease and review before making any mutation."""
    if state["revision"] != EXPECTED_REVISION or digest(state) != ORIGINAL_STATE_SHA256:
        raise StateError("This one-time correction requires the exact original revision69 state")
    task = state["tasks"]["A029"]
    original = task["report"]
    if task["status"] != "completed" or digest(original) != ORIGINAL_REPORT_SHA256:
        raise StateError("Original accepted A029 report identity differs")
    expected = copy.deepcopy(original)
    if not isinstance(expected["benchmark_results"], dict):
        raise StateError("Original benchmark evidence must be the known mapping")
    expected["benchmark_results"] = [expected["benchmark_results"]]
    if report != expected:
        raise StateError("Only exact benchmark_results list wrapping is permitted")
    validate_report(report, task)
    validate_review(review, task, report)
    if review["status"] != "approved" or review.get("tests_passed") is not True:
        raise StateError("Corrected report requires an approved passing independent review")
    if (
        migration_review.get("status") != "approved"
        or migration_review.get("tests_passed") is not True
        or migration_review.get("reviewer") in {None, "", "root-coordinator", "029", "A029"}
        or not migration_review.get("evidence")
        or migration_review.get("implementation_sha256") != implementation_sha256
        or migration_review.get("validation_source_sha256") != source_hashes
        or migration_review.get("corrected_report_sha256") != digest(report)
        or migration_review.get("original_state_sha256") != ORIGINAL_STATE_SHA256
    ):
        raise StateError("An independent source-bound passing migration review is required")
    timestamp = now()
    report_hash = digest(report)
    new_review = {**copy.deepcopy(review), "report_sha256": report_hash, "recorded_at": timestamp}
    attempt = task["attempts"][-1]
    task["reports"].append(
        {
            "received_at": timestamp,
            "sha256": report_hash,
            "attempt": attempt["number"],
            "report": copy.deepcopy(report),
            "metadata_correction_of": ORIGINAL_REPORT_SHA256,
        }
    )
    attempt["reports"].append(report_hash)
    attempt["reviews"].append(copy.deepcopy(new_review))
    task["report"] = copy.deepcopy(report)
    task["review"] = new_review
    event(
        state,
        "accepted_report_format_corrected",
        task_id="A029",
        original_report_sha256=ORIGINAL_REPORT_SHA256,
        corrected_report_sha256=report_hash,
        original_state_sha256=ORIGINAL_STATE_SHA256,
        original_state_archive=".agents/reports/audits/a029-format-original-state.json",
        original_history_preserved=True,
        original_schema_violation="benchmark_results was an object rather than an array",
        additional_executions=0,
        implementation_sha256=implementation_sha256,
        migration_review_sha256=digest(migration_review),
    )
    return {"task_id": "A029", "corrected_report_sha256": report_hash, "additional_executions": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=ROOT / ".agents/state")
    parser.add_argument("--report", type=Path, default=ROOT / ".agents/reports/agents/029.json")
    parser.add_argument("--report-review", type=Path, required=True)
    parser.add_argument("--migration-review", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Apply after exact independent review")
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    review = json.loads(args.report_review.read_text())
    migration_review = json.loads(args.migration_review.read_text())
    implementation_sha256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    source_hashes = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in VALIDATION_SOURCES
    }

    def operation(state):
        result = correct(
            state,
            report,
            review,
            migration_review,
            implementation_sha256=implementation_sha256,
            source_hashes=source_hashes,
        )
        checked = audit(state)
        if not checked["ok"]:
            raise StateError(str(checked["issues"]))
        return result

    store = StateStore(args.state_dir)
    if args.apply:
        state, result = store.transaction(operation)
    else:
        state = store.read()
        result = operation(state)
    print(json.dumps({"applied": args.apply, "revision": state["revision"], **result}, indent=2))


if __name__ == "__main__":
    main()
