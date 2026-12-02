"""A continuation may extend reviewed limits, never erase earlier work."""

import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "continuation_policy", ROOT / "scripts/migrate_continuation_policy.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ContinuationPolicyTests(unittest.TestCase):
    def setUp(self):
        self.state = json.loads((ROOT / ".agents/reports/handoffs/wave_02_state.json").read_text())
        self.state["status"] = "paused"
        old = MODULE.campaign_policy(self.state)
        self.proposal = {
            "migration_id": "test",
            "campaign_id": self.state["campaign_id"],
            "expected_revision": self.state["revision"],
            "author": "coordinator",
            "owner_authorization": "Continue remaining eighty assignments",
            "previous_policy_sha256": MODULE.policy_digest(old),
            "policy": {
                **old,
                "max_campaign_wall_seconds": 43200,
                "max_campaign_compute_seconds": 14400,
            },
        }
        self.review = {
            "reviewer": "independent",
            "status": "approved",
            "tests_passed": True,
            "evidence": ["review"],
            "proposal_sha256": "proposal",
            "implementation_sha256": "implementation",
        }

    def run_migration(self):
        return MODULE.migrate(
            self.state,
            self.proposal,
            self.review,
            proposal_sha256="proposal",
            implementation_sha256="implementation",
        )

    def assert_rejected_unchanged(self):
        before = copy.deepcopy(self.state)
        with self.assertRaises(MODULE.StateError):
            self.run_migration()
        self.assertEqual(self.state, before)

    def use_renewed_request(self):
        # Preserve an actual first migration in the in-memory fixture history.
        self.run_migration()
        self.proposal.update(
            migration_id="renewed-test",
            proposal_type=MODULE.RENEWED_PROPOSAL_TYPE,
            renewed_owner_request_id=MODULE.RENEWED_REQUEST_ID,
            proposal_status="proposed",
            previous_policy_sha256=MODULE.policy_digest(MODULE.campaign_policy(self.state)),
            policy={
                **MODULE.campaign_policy(self.state),
                "max_campaign_wall_seconds": 86400,
                "max_campaign_compute_seconds": 28800,
            },
        )

    def test_preserves_accepted_history_clock_and_usage(self):
        before = copy.deepcopy(self.state)
        self.run_migration()
        for key in ("tasks", "local_execution_budget", "campaign_id", "created_at"):
            self.assertEqual(before[key], self.state[key])
        self.assertEqual(before["events"], self.state["events"][:-1])
        self.assertEqual(
            before["resource_policy"], self.state["policy_migrations"][0]["previous_policy"]
        )

    def test_stale_or_different_policy_is_rejected(self):
        for field, value in (
            ("expected_revision", -1),
            ("previous_policy_sha256", "wrong"),
            ("campaign_id", "different"),
        ):
            with self.subTest(field=field):
                old = self.proposal[field]
                self.proposal[field] = value
                self.assert_rejected_unchanged()
                self.proposal[field] = old

    def test_exact_independent_approved_passing_review_required(self):
        for field, value in (
            ("reviewer", "coordinator"),
            ("status", "rejected"),
            ("tests_passed", False),
            ("proposal_sha256", "wrong"),
            ("implementation_sha256", "wrong"),
            ("evidence", []),
        ):
            with self.subTest(field=field):
                old = self.review[field]
                self.review[field] = value
                self.assert_rejected_unchanged()
                self.review[field] = old

    def test_cannot_change_spending_retry_or_gate_limits(self):
        for key in (
            "max_campaign_api_cost_usd",
            "max_campaign_gpu_cost_usd",
            "max_campaign_gpu_seconds",
            "max_campaign_tasks",
            "max_attempts_per_task",
            "max_concurrent_agents",
            "max_campaign_tokens",
        ):
            with self.subTest(key=key):
                self.proposal["policy"][key] += 1
                self.assert_rejected_unchanged()
                self.proposal["policy"][key] -= 1

    def test_replay_and_active_state_rejected(self):
        self.run_migration()
        self.assert_rejected_unchanged()
        self.state["status"] = "running"
        self.assert_rejected_unchanged()

    def test_old_proposals_do_not_gain_renewed_ceiling(self):
        for key, value in (
            ("max_campaign_wall_seconds", 43201),
            ("max_campaign_compute_seconds", 14401),
        ):
            with self.subTest(key=key):
                old = self.proposal["policy"][key]
                self.proposal["policy"][key] = value
                self.assert_rejected_unchanged()
                self.proposal["policy"][key] = old

    def test_renewal_preserves_all_prior_state_except_append_only_policy_event(self):
        self.use_renewed_request()
        self.state["local_execution_budget"]["spent"]["compute_seconds"] = 17.25
        self.state["local_execution_budget"]["spent"]["tokens"] = 19
        before = copy.deepcopy(self.state)
        record = self.run_migration()
        for key in set(before) - {
            "resource_policy",
            "resource_policy_sha256",
            "policy_migrations",
            "events",
            "updated_at",
        }:
            self.assertEqual(self.state[key], before[key], key)
        self.assertEqual(self.state["events"][:-1], before["events"])
        self.assertEqual(self.state["updated_at"], self.state["events"][-1]["timestamp"])
        self.assertEqual(self.state["policy_migrations"][:-1], before["policy_migrations"])
        self.assertEqual(record["previous_policy"], before["resource_policy"])
        self.assertEqual(record["renewed_owner_request_id"], MODULE.RENEWED_REQUEST_ID)
        self.assertEqual(record["proposal_type"], MODULE.RENEWED_PROPOSAL_TYPE)
        self.assertEqual(
            record["allowance_ceiling"],
            {"total_wall_seconds": 86400, "owned_local_command_seconds": 28800},
        )
        expected_policy = {
            **before["resource_policy"],
            "max_campaign_wall_seconds": 86400,
            "max_campaign_compute_seconds": 28800,
        }
        self.assertEqual(self.state["resource_policy"], expected_policy)

    def test_renewal_requires_pinned_version_request_marker_and_proposed_status(self):
        self.use_renewed_request()
        for field, value in (
            ("proposal_type", None),
            ("proposal_type", "automatic-renewal"),
            ("renewed_owner_request_id", None),
            ("renewed_owner_request_id", "different-request"),
            ("proposal_status", "draft"),
            ("proposal_status", None),
        ):
            with self.subTest(field=field, value=value):
                old = self.proposal[field]
                self.proposal[field] = value
                self.assert_rejected_unchanged()
                self.proposal[field] = old

    def test_renewal_bounds_do_not_expand_or_reduce_existing_allowance(self):
        self.use_renewed_request()
        for key, value in (
            ("max_campaign_wall_seconds", 86401),
            ("max_campaign_compute_seconds", 28801),
            ("max_campaign_wall_seconds", 43199),
            ("max_campaign_compute_seconds", 14399),
        ):
            with self.subTest(key=key, value=value):
                old = self.proposal["policy"][key]
                self.proposal["policy"][key] = value
                self.assert_rejected_unchanged()
                self.proposal["policy"][key] = old

    def test_renewal_retains_exact_review_identity_and_revision_gates(self):
        self.use_renewed_request()
        for field, value in (
            ("expected_revision", -1),
            ("expected_revision", None),
            ("previous_policy_sha256", "wrong"),
            ("campaign_id", "different"),
            ("owner_authorization", "  "),
            ("owner_authorization", {"not": "an authorization string"}),
            ("author", ""),
        ):
            with self.subTest(proposal_field=field):
                old = self.proposal[field]
                self.proposal[field] = value
                self.assert_rejected_unchanged()
                self.proposal[field] = old
        for field, value in (
            ("reviewer", " COORDINATOR "),
            ("reviewer", " "),
            ("reviewer", None),
            ("status", "rejected"),
            ("tests_passed", False),
            ("evidence", []),
            ("proposal_sha256", "wrong"),
            ("implementation_sha256", "wrong"),
        ):
            with self.subTest(review_field=field):
                old = self.review[field]
                self.review[field] = value
                self.assert_rejected_unchanged()
                self.review[field] = old
        self.proposal["author"] = "A049"
        self.review["reviewer"] = "49"
        self.assert_rejected_unchanged()

    def test_renewal_cannot_change_other_gates(self):
        self.use_renewed_request()
        for key in set(self.proposal["policy"]) - {
            "schema_version",
            "max_campaign_wall_seconds",
            "max_campaign_compute_seconds",
        }:
            with self.subTest(key=key):
                old = self.proposal["policy"][key]
                self.proposal["policy"][key] = old + 1
                self.assert_rejected_unchanged()
                self.proposal["policy"][key] = old

    def test_renewal_rejects_active_assignments_and_local_reservations(self):
        self.use_renewed_request()
        task = self.state["tasks"]["A049"]
        for status in ("running", "awaiting_review"):
            with self.subTest(status=status):
                old = task["status"]
                task["status"] = status
                self.assert_rejected_unchanged()
                task["status"] = old
        self.state["local_execution_budget"]["reservations"] = {"active-test": {}}
        self.assert_rejected_unchanged()

    def test_renewal_cannot_reuse_migration_identity_for_second_increase(self):
        self.use_renewed_request()
        self.proposal["policy"]["max_campaign_wall_seconds"] = 64800
        self.run_migration()
        self.proposal["previous_policy_sha256"] = MODULE.policy_digest(
            MODULE.campaign_policy(self.state)
        )
        self.proposal["policy"]["max_campaign_wall_seconds"] = 86400
        self.assert_rejected_unchanged()

    def test_draft_template_cannot_activate_even_after_revision_is_filled(self):
        self.use_renewed_request()
        self.proposal = json.loads(
            (ROOT / ".agents/config/session_d483_continuation_template.json").read_text()
        )
        self.assertIsNone(self.proposal["expected_revision"])
        self.assertEqual(self.proposal["proposal_status"], "draft")
        self.assert_rejected_unchanged()
        self.proposal["expected_revision"] = self.state["revision"]
        self.assert_rejected_unchanged()


if __name__ == "__main__":
    unittest.main()
