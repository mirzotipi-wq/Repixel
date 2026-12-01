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
                with self.assertRaises(MODULE.StateError):
                    self.run_migration()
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
                with self.assertRaises(MODULE.StateError):
                    self.run_migration()
                self.review[field] = old

    def test_cannot_change_spending_retry_or_gate_limits(self):
        for key in (
            "max_campaign_api_cost_usd",
            "max_campaign_gpu_seconds",
            "max_attempts_per_task",
            "max_concurrent_agents",
            "max_campaign_tokens",
        ):
            with self.subTest(key=key):
                self.proposal["policy"][key] += 1
                with self.assertRaises(MODULE.StateError):
                    self.run_migration()
                self.proposal["policy"][key] -= 1

    def test_replay_and_active_state_rejected(self):
        self.run_migration()
        with self.assertRaises(MODULE.StateError):
            self.run_migration()
        self.state["status"] = "running"
        with self.assertRaises(MODULE.StateError):
            self.run_migration()


if __name__ == "__main__":
    unittest.main()
