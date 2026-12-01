"""Inspect evidence and save deterministic proposals; no activation or execution API."""

import argparse
import fcntl
import os
from pathlib import Path
import re
import sys
import tempfile

from performance_evaluator import canonical, confined, evaluate, read_bytes, sha256, strict_json
from prompt_refiner import refine


PROTECTED = (
    ".agents/config/quality_gates.yaml",
    ".agents/config/resource_limits.yaml",
    ".agents/config/system.yaml",
    ".agents/prompts/agent_template.md",
)
HISTORY = ".agents/improvement/improvement_history.jsonl"
MAX_HISTORY = 100


def propose(root, base_commit, report_dir=".agents/reports/agents", audits=()):
    if not re.fullmatch(r"[0-9a-f]{40}", base_commit):
        raise ValueError("A full base Git commit is required for rollback provenance")
    assessment = evaluate(root, report_dir, audits)
    rules = {
        "workspace_recovery": lambda s: (
            any(w in s for w in ("workspace", "repository", "worktree", "filesystem"))
            and any(w in s for w in ("lost", "loss", "disappeared", "unavailable", "replacement"))
        ),
        "timeout_startup": lambda s: (
            any(w in s for w in ("timeout", "deadline"))
            and any(w in s for w in ("startup", "handler", "sigterm", "sigkill", "50ms"))
        ),
        "cli_option_order": lambda s: (
            "argparse" in s and any(w in s for w in ("fail", "overwrit", "default"))
        ),
    }
    findings = [
        {"pattern": pattern, "evidence": evidence}
        for pattern, match in sorted(rules.items())
        if (evidence := [o for o in assessment["observations"] if match(o["text"].lower())])
    ]
    protected = {}
    for relative in PROTECTED:
        raw = read_bytes(root, relative)
        protected[relative] = {"sha256": sha256(raw), "original_content": raw.decode("utf-8")}
    proposal = {
        "schema_version": 1,
        "strategy_version": 1,
        "status": "proposed",
        "base_commit": base_commit,
        "assessment": assessment,
        "findings": findings,
        "protected_files": protected,
        "quality_gates_sha256": protected[PROTECTED[0]]["sha256"],
        "prompt_refinement": refine(protected[PROTECTED[-1]]["original_content"], findings),
        "activation_supported": False,
        "manual_review_requirements": [
            "Distinct independent reviewer and cited evidence",
            "Passing applicable tests on the exact proposed change",
            "Version-controlled reviewed activation commit",
            "Preserved previous policy and unchanged protected quality gates and resource limits",
        ],
        "rollback_instructions": [
            "Saving this proposal changes no active policy or original template.",
            "If separately adopted, revert only the reviewed activation commit; retain this proposal and history.",
            "Restore the recorded original template and verify protected file hashes; preserve unrelated changes.",
        ],
        "limitations": [
            "Report claims and keyword matches require independent semantic review.",
            "Unknown durations/costs and unknown workspace-loss cause must not be inferred.",
            "No policy activation, model-weight edits, spawning, network calls or hosted API assumptions.",
        ],
    }
    proposal["proposal_id"] = sha256(canonical(proposal).encode())
    return proposal


def atomic_write(path, raw):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def save_proposal(root, proposal):
    body = {key: value for key, value in proposal.items() if key != "proposal_id"}
    identifier = sha256(canonical(body).encode())
    if (
        proposal.get("proposal_id") != identifier
        or proposal.get("status") != "proposed"
        or proposal.get("activation_supported") is not False
    ):
        raise ValueError("Only unchanged, proposal-only documents may be saved")
    if set(proposal["protected_files"]) != set(PROTECTED):
        raise ValueError("Protected artifact set changed")
    if proposal["quality_gates_sha256"] != proposal["protected_files"][PROTECTED[0]]["sha256"]:
        raise ValueError("Quality-gate fingerprint mismatch")
    for relative, snapshot in proposal["protected_files"].items():
        raw = read_bytes(root, relative)
        if sha256(raw) != snapshot["sha256"] or raw.decode("utf-8") != snapshot["original_content"]:
            raise ValueError(f"Protected artifact changed: {relative}")
    for source in proposal["assessment"]["sources"]:
        if sha256(read_bytes(root, source["path"])) != source["sha256"]:
            raise ValueError(f"Source evidence changed: {source['path']}")
    payload = canonical(proposal).encode()
    if len(payload) > 1024 * 1024:
        raise ValueError("Proposal exceeds byte limit")
    output = f".agents/improvement/proposals/v1-{identifier}.json"
    path, history = confined(root, output), confined(root, HISTORY)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = confined(root, ".agents/improvement/.proposal.lock")
    with os.fdopen(os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+") as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = (
            [strict_json(line) for line in read_bytes(root, HISTORY, 4 * 1024 * 1024).splitlines()]
            if history.exists()
            else []
        )
        if (
            len(rows) > MAX_HISTORY
            or len({row["proposal_id"] for row in rows}) != len(rows)
            or any(row["status"] != "proposed" for row in rows)
        ):
            raise ValueError("Invalid proposal history")
        entry = {
            "proposal_id": identifier,
            "path": output,
            "sha256": sha256(payload),
            "status": "proposed",
        }
        existing = next((row for row in rows if row["proposal_id"] == identifier), None)
        if existing is not None and existing != entry:
            raise ValueError("History entry mismatch")
        if existing is None and len(rows) >= MAX_HISTORY:
            raise ValueError("History limit reached; explicit archival review required")
        if path.exists() and read_bytes(root, output) != payload:
            raise ValueError("Existing proposal content mismatch")
        if not path.exists():
            atomic_write(path, payload)
        if existing is None:
            rows.append(entry)
            # One JSON object per line; replacement is atomic, and retries repair a missing entry.
            encoded = "".join(canonical(row).replace("\n", "") + "\n" for row in rows).encode()
            atomic_write(history, encoded)
    return {"path": output, "new_history_entry": existing is None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inspect", "propose"))
    parser.add_argument("--root", default=".")
    parser.add_argument("--reports", default=".agents/reports/agents")
    parser.add_argument("--audit", action="append", default=[])
    parser.add_argument("--base-commit", default="")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "inspect":
            if args.save:
                raise ValueError("inspect is read-only")
            result = evaluate(args.root, args.reports, args.audit)
        else:
            result = propose(args.root, args.base_commit, args.reports, args.audit)
            if args.save:
                saved = save_proposal(args.root, result)
                result = {"proposal_id": result["proposal_id"], "status": "proposed", **saved}
        print(canonical(result), end="")
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(canonical({"error": str(error)}), file=sys.stderr, end="")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
