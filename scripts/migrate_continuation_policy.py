#!/usr/bin/env python3
"""Apply one reviewed, owner-authorized continuation without resetting history.

This explicit maintenance command is separate from normal start/resume. The
review binds the exact proposal and implementation source; the state revision
lease prevents activating it against an unseen campaign revision.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".agents/orchestration"))
from budget_manager import campaign_policy, normalize_policy, policy_digest  # noqa: E402
from orchestrator import event, identity  # noqa: E402
from state_store import StateError, StateStore, load_json  # noqa: E402


RENEWED_PROPOSAL_TYPE = "renewed-owner-continuation-v2"
RENEWED_REQUEST_ID = "repixel-d483-80-agent-continuation"


def allowance_ceiling(proposal):
    """Select an explicit reviewed renewal; old proposals retain their old cap."""
    proposal_type = proposal.get("proposal_type")
    if proposal_type is None:
        if "renewed_owner_request_id" in proposal:
            raise StateError("Renewed request marker requires the versioned proposal type")
        return 43200, 14400
    if (
        proposal_type != RENEWED_PROPOSAL_TYPE
        or proposal.get("renewed_owner_request_id") != RENEWED_REQUEST_ID
        or proposal.get("proposal_status") != "proposed"
    ):
        raise StateError("Unknown, unpinned or draft renewed continuation proposal")
    # Total allowances on the original clock, never time added to activation.
    return 86400, 28800


def file_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def migrate(state, proposal, review, *, proposal_sha256, implementation_sha256):
    """Validate everything before changing the candidate transaction snapshot."""
    if state["status"] != "paused":
        raise StateError("Policy migration requires a paused campaign")
    if state["campaign_id"] != proposal.get("campaign_id"):
        raise StateError("Campaign identity mismatch")
    if state["revision"] != proposal.get("expected_revision"):
        raise StateError("Campaign revision changed; independently review a new proposal")
    author, reviewer = proposal.get("author"), review.get("reviewer")
    authorization = proposal.get("owner_authorization")
    if (
        not isinstance(authorization, str)
        or not authorization.strip()
        or not isinstance(author, str)
        or not author.strip()
        or not isinstance(reviewer, str)
        or not reviewer.strip()
        or identity(author) == identity(reviewer)
    ):
        raise StateError("Owner authorization and an independent reviewer are required")
    if (
        review.get("status") != "approved"
        or review.get("tests_passed") is not True
        or not review.get("reviewer")
        or not review.get("evidence")
        or review.get("proposal_sha256") != proposal_sha256
        or review.get("implementation_sha256") != implementation_sha256
    ):
        raise StateError("Exact proposal and implementation need passing independent review")
    old = campaign_policy(state)
    if proposal.get("previous_policy_sha256") != policy_digest(old):
        raise StateError("Prior policy identity mismatch")
    new = normalize_policy(proposal["policy"])
    changed = {key for key in new if new[key] != old[key]}
    if not changed or not changed <= {"max_campaign_wall_seconds", "max_campaign_compute_seconds"}:
        raise StateError("This migration only extends wall and owned CPU command allowances")
    if any(new[key] < old[key] for key in changed):
        raise StateError("Continuation allowances must preserve previous allowance")
    wall_ceiling, compute_ceiling = allowance_ceiling(proposal)
    if (
        new["max_campaign_wall_seconds"] > wall_ceiling
        or new["max_campaign_compute_seconds"] > compute_ceiling
    ):
        raise StateError("Continuation exceeds the selected reviewed allowance bounds")
    ledger = state.get("local_execution_budget", {})
    if ledger.get("reservations") or any(
        task["status"] in {"running", "awaiting_review"} for task in state["tasks"].values()
    ):
        raise StateError("Finish all active assignments and reservations before migration")
    migration_id = proposal.get("migration_id")
    if not migration_id or any(
        item["migration_id"] == migration_id for item in state.get("policy_migrations", [])
    ):
        raise StateError("Migration requires an unused identity")
    record = {
        "migration_id": migration_id,
        "proposal_sha256": proposal_sha256,
        "implementation_sha256": implementation_sha256,
        "previous_policy": copy.deepcopy(old),
        "previous_policy_sha256": policy_digest(old),
        "new_policy": copy.deepcopy(new),
        "new_policy_sha256": policy_digest(new),
        "owner_authorization": proposal["owner_authorization"],
        "review": copy.deepcopy(review),
        "source_revision": state["revision"],
        "clock_and_accounting_preserved": True,
    }
    if proposal.get("proposal_type") == RENEWED_PROPOSAL_TYPE:
        record.update(
            proposal_type=RENEWED_PROPOSAL_TYPE,
            renewed_owner_request_id=RENEWED_REQUEST_ID,
            allowance_ceiling={
                "total_wall_seconds": wall_ceiling,
                "owned_local_command_seconds": compute_ceiling,
            },
        )
    state.setdefault("policy_migrations", []).append(record)
    state["resource_policy"] = new
    state["resource_policy_sha256"] = policy_digest(new)
    event(
        state,
        "continuation_policy_migrated",
        migration_id=migration_id,
        previous_policy_sha256=policy_digest(old),
        new_policy_sha256=policy_digest(new),
    )
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=ROOT / ".agents/state")
    parser.add_argument("--proposal", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    args = parser.parse_args()
    # Both documents and the reviewed implementation must already be committed.
    for path in (args.proposal, args.review, Path(__file__)):
        relative = str(path.resolve().relative_to(ROOT))
        tracked = subprocess.run(
            ["git", "ls-files", "--error-unmatch", relative], cwd=ROOT, capture_output=True
        )
        clean = subprocess.run(
            ["git", "diff", "HEAD", "--exit-code", "--", relative], cwd=ROOT, capture_output=True
        )
        if tracked.returncode or clean.returncode:
            raise StateError(f"Commit the exact reviewed migration files first: {relative}")
    proposal, review = load_json(args.proposal), load_json(args.review)
    state, record = StateStore(args.state_dir).transaction(
        lambda candidate: migrate(
            candidate,
            proposal,
            review,
            proposal_sha256=file_digest(args.proposal),
            implementation_sha256=file_digest(__file__),
        )
    )
    print(json.dumps({"revision": state["revision"], "migration": record}, indent=2))


if __name__ == "__main__":
    main()
