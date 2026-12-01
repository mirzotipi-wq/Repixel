"""Offline security regressions for observed local and provenance contracts.

These checks do not execute an online advisory scan or authenticate reviewers.
All writable fixtures are owned temporary children of .agents/runs.
"""

import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".agents/orchestration"))
sys.path.insert(0, str(ROOT / "scripts"))
from dispatcher import run_command  # noqa: E402
from state_store import StateStore  # noqa: E402
from validate_repository import _workflow_policy_fields, check_workflows  # noqa: E402


def canonical_name(value):
    return re.sub(r"[-_.]+", "-", value).lower()


def declared_pins():
    pins = {}
    for path in sorted((ROOT / "requirements").glob("*.txt")):
        for original in path.read_text().splitlines():
            line = original.partition("#")[0].strip()
            if not line or line.startswith(("-r ", "--index-url ")):
                continue
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^\s]+)", line)
            if match is None:
                raise AssertionError(f"Unreviewed requirements syntax in {path.name}")
            key = canonical_name(match[1])
            if key in pins and pins[key] != match[2]:
                raise AssertionError(f"Conflicting exact versions for {key}")
            pins[key] = match[2]
    return pins


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux execution contract")
class LocalSecurityContracts(unittest.TestCase):
    def setUp(self):
        fixture_parent = ROOT / ".agents/runs/security-fixtures"
        fixture_parent.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix="a008-", dir=fixture_parent)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_command_log_is_owner_only_even_with_permissive_umask(self):
        previous = os.umask(0)
        try:
            result = run_command(
                [sys.executable, "-S", "-c", "print('public-fixture-output')"],
                self.root,
                3,
                128,
            )
        finally:
            os.umask(previous)
        path = Path(result["output_path"])
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(path.parent, self.root / ".agents/runs/logs")
        self.assertEqual(path.read_text(), result["output"])

    def test_unrelated_inheritable_descriptor_is_closed_in_child(self):
        source = self.root / "synthetic-private-input.txt"
        source.write_text("synthetic-canary-only")
        with source.open("rb") as stream:
            descriptor = fcntl.fcntl(stream.fileno(), fcntl.F_DUPFD, 64)
            try:
                os.set_inheritable(descriptor, True)
                program = (
                    "import errno, os\n"
                    "try:\n"
                    f"    os.fstat({descriptor})\n"
                    "except OSError as error:\n"
                    "    print('closed' if error.errno == errno.EBADF else 'unexpected-error')\n"
                    "else:\n"
                    "    print('inherited')\n"
                )
                result = run_command([sys.executable, "-S", "-c", program], self.root, 3, 64)
            finally:
                os.close(descriptor)
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["output"].strip(), "closed")

    def test_new_state_and_lock_files_are_owner_only(self):
        state = {
            "schema_version": 1,
            "campaign_id": "synthetic-a008-private-files",
            "status": "initialized",
            "revision": 0,
            "tasks": {"A001": {"id": "A001", "status": "pending", "attempts": []}},
            "events": [],
        }
        store = StateStore(self.root / "state")
        previous = os.umask(0)
        try:
            store.initialize(state)
        finally:
            os.umask(previous)
        for path in (store.path, store.lock_path):
            with self.subTest(file=path.name):
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(store.read()["campaign_id"], state["campaign_id"])


class DependencyEvidenceContracts(unittest.TestCase):
    def test_license_inventory_covers_exact_declared_versions(self):
        inventory = json.loads((ROOT / "third_party/licenses.json").read_text())
        packages = inventory["packages"]
        observed = {canonical_name(p["name"]): p["version"] for p in packages}
        self.assertEqual(len(observed), len(packages), "Duplicate package license entries")
        self.assertEqual(observed, declared_pins())
        for entry in packages:
            with self.subTest(package=entry["name"]):
                self.assertTrue(entry["license_expression"])
                self.assertTrue(entry["license_evidence"])
                self.assertRegex(entry["metadata"]["sha256"], r"^[0-9a-f]{64}$")
                self.assertTrue(entry["metadata"]["url"].startswith("https://pypi.org/pypi/"))

    def test_saved_advisory_result_covers_all_declared_versions(self):
        report = json.loads((ROOT / ".agents/reports/audits/dependency-audit.json").read_text())
        rows = report["dependencies"]
        observed = {canonical_name(row["name"]): row["version"] for row in rows}
        expected = declared_pins()
        # PyPI advisories describe the upstream release; the CPU build is separate.
        expected["torch"] = expected["torch"].removesuffix("+cpu")
        self.assertEqual(len(observed), len(rows), "Duplicate advisory results")
        self.assertEqual(observed, expected, "A successful tool exit can omit nested -r pins")
        for row in rows:
            with self.subTest(package=row["name"]):
                self.assertNotIn("skip_reason", row)
                self.assertIsInstance(row.get("vulns"), list)

    def test_workflows_keep_reviewed_read_permissions_and_full_action_pins(self):
        self.assertEqual(check_workflows(ROOT), [])
        for path in sorted((ROOT / ".github/workflows").glob("*.y*ml")):
            with self.subTest(workflow=path.name):
                content = path.read_text()
                jobs, _ = _workflow_policy_fields(content)
                self.assertTrue(all("permissions" not in fields for fields in jobs.values()))
                permission_block = re.search(r"(?m)^permissions:\n((?:[ ]+[^\n]*\n)+)", content)
                self.assertIsNotNone(permission_block)
                self.assertEqual(permission_block[1].strip(), "contents: read")
                references = re.findall(r"(?m)^\s*- uses:\s*(\S+)", content)
                self.assertTrue(references)
                for reference in references:
                    self.assertRegex(reference, r"^actions/[A-Za-z0-9_-]+@[0-9a-f]{40}$")
                checkout_count = sum(ref.startswith("actions/checkout@") for ref in references)
                private_checkout_count = len(
                    re.findall(r"(?m)^\s+persist-credentials:\s*false\s*$", content)
                )
                self.assertGreater(checkout_count, 0)
                self.assertEqual(private_checkout_count, checkout_count)


if __name__ == "__main__":
    unittest.main()
